"""Media player entity for the Ultimate II+ / Ultimate 64.

The C64 has no way to report what it is doing, so the entity is state-driven by
what Home Assistant asked for last: a SID that is played stays "playing" until
its HVSC song length has elapsed (or until it is stopped), a PRG / CRT / disk
image leaves the entity "on" because the machine is running something.
"""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import timedelta
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import unquote

from homeassistant.components.media_player import (
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
    RepeatMode,
)
from homeassistant.components.media_source import (
    MediaSourceItem,
    is_media_source_id,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

from .api import (
    UltimateApiError,
    UltimateAuthError,
    UltimateConnectionError,
)
from .const import (
    CONF_DEVICE_TYPE,
    DISK_EXTENSIONS,
    DOMAIN,
    MANUFACTURER,
    SID_EXTENSIONS,
    SONG_SEPARATOR,
)
from .device_type import DEVICE_TYPE_LABELS, TYPE_SID_PLAYER, resolve_device_type
from .runtime_data import UltimateControlConfigEntry, UltimateControlRuntimeData
from .songlengths import ssl_payload_for
from .websocket_api import REMOTE_STALE_SECONDS, notify_queue, send_remote_command

_LOGGER = logging.getLogger(__name__)

PARALLEL_UPDATES = 1


def _strip_device_prefix(hass: HomeAssistant, identifier: str) -> str:
    """Remove the "<entry_id>/" prefix the media source adds for several devices.

    With more than one Ultimate configured, the media browser prefixes every
    identifier with the config entry it belongs to. The player only needs the
    device path.
    """
    prefix, separator, rest = identifier.lstrip("/").partition("/")
    if separator and prefix in {
        entry.entry_id
        for entry in hass.config_entries.async_loaded_entries(DOMAIN)
        if entry.data.get("device_type") != "sid_player"
    }:
        return rest
    return identifier


def _split_media_id(media_id: str) -> tuple[str, int | None]:
    """Split "path#2" into ("path", 2). Song numbers are 1-based."""
    if SONG_SEPARATOR not in media_id:
        return media_id, None
    path, _, song = media_id.rpartition(SONG_SEPARATOR)
    try:
        return path, int(song)
    except ValueError:
        return media_id, None


def _suffix(path: str) -> str:
    """Return the lower-case file extension of a device path or URI."""
    return PurePosixPath(path).suffix.lower()


async def async_setup_entry(
    hass: HomeAssistant,
    entry: UltimateControlConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the media player."""
    if entry.data.get(CONF_DEVICE_TYPE) == TYPE_SID_PLAYER:
        async_add_entities([SidPlayerEntity(entry.runtime_data, entry)])
        return
    async_add_entities([UltimateMediaPlayer(entry.runtime_data, entry)])


class UltimateMediaPlayer(MediaPlayerEntity):
    """The C64 behind an Ultimate cartridge."""

    _attr_has_entity_name = False
    _attr_should_poll = False
    _attr_supported_features = (
        MediaPlayerEntityFeature.PLAY_MEDIA
        | MediaPlayerEntityFeature.BROWSE_MEDIA
        | MediaPlayerEntityFeature.SELECT_SOURCE
        | MediaPlayerEntityFeature.PLAY
        | MediaPlayerEntityFeature.STOP
        | MediaPlayerEntityFeature.PAUSE
        | MediaPlayerEntityFeature.TURN_ON
        | MediaPlayerEntityFeature.TURN_OFF
        | MediaPlayerEntityFeature.NEXT_TRACK
        | MediaPlayerEntityFeature.PREVIOUS_TRACK
    )
    _attr_source_list = ["SID", "Program", "Disk image"]
    _attr_media_content_type = None

    def __init__(
        self, runtime: UltimateControlRuntimeData, entry: UltimateControlConfigEntry
    ) -> None:
        """Initialise the entity."""
        self._runtime = runtime
        self._entry = entry
        self._attr_name = entry.title
        self._attr_unique_id = f"{entry.entry_id}_media_player"
        self._attr_state = MediaPlayerState.IDLE
        self._attr_source = "SID"
        self._current_path: str | None = None
        self._current_song: int | None = None
        self._stop_task: asyncio.Task | None = None
        self._lock = asyncio.Lock()

    async def async_added_to_hass(self) -> None:
        """Follow the coordinator and clean up timers on removal."""
        self.async_on_remove(
            self._runtime.coordinator.async_add_listener(self._handle_coordinator)
        )
        self.async_on_remove(self._cancel_stop_timer)
        # The folder queue moves on by itself: follow it so the entity shows
        # the tune that is playing.
        self._runtime.queue_listeners.append(self._queue_moved)
        self.async_on_remove(
            lambda: self._runtime.queue_listeners.remove(self._queue_moved)
            if self._queue_moved in self._runtime.queue_listeners
            else None
        )
        self._handle_coordinator()

    @callback
    def _queue_moved(self) -> None:
        """Take over state and title when the queue plays or advances."""
        queue = getattr(self._runtime, "queue", None)
        item = queue.current if queue is not None else None
        if item is not None and queue.state.playing:
            self._cancel_stop_timer()
            self._current_path = item.path
            self._current_song = item.song
            self._attr_media_content_type = MediaType.MUSIC
            self._attr_media_duration = int(item.length) if item.length else None
            self._attr_state = MediaPlayerState.PLAYING
            self._attr_media_position = 0
            self._attr_media_position_updated_at = dt_util.utcnow()
        elif queue is not None and not queue.state.playing and self._attr_state == MediaPlayerState.PLAYING and queue.state.items:
            self._attr_state = MediaPlayerState.PAUSED
        if self.hass is not None:
            self.async_write_ha_state()

    @callback
    def _handle_coordinator(self) -> None:
        """Mark the entity unavailable when the C64 cannot be reached."""
        self._attr_available = self._runtime.coordinator.last_update_success
        self.async_write_ha_state()

    @property
    def device_info(self) -> DeviceInfo:
        """Return device information for the device registry."""
        info = self._runtime.info
        host = self._entry.data["host"]
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name=self._entry.title,
            manufacturer=MANUFACTURER,
            model=info.get("product")
            or DEVICE_TYPE_LABELS[
                resolve_device_type(self._entry.data.get(CONF_DEVICE_TYPE), info)
            ],
            sw_version=info.get("firmware_version"),
            hw_version=info.get("fpga_version"),
            configuration_url=self._runtime.api.base_url,
            serial_number=info.get("unique_id"),
        )

    # ------------------------------------------------------------------
    # state
    # ------------------------------------------------------------------
    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return extra attributes about the device and the current media."""
        info = self._runtime.info
        attributes: dict[str, Any] = {
            "host": self._entry.data["host"],
            "current_media": self._current_path,
            "song_number": self._current_song,
        }
        queue = getattr(self._runtime, "queue", None)
        if queue is not None and queue.state.items:
            attributes["queue_position"] = queue.state.index + 1
            attributes["queue_length"] = len(queue.state.items)
            attributes["queue_title"] = queue.state.title
        if info.get("hostname"):
            attributes["device_hostname"] = info["hostname"]
        if info.get("core_version"):
            attributes["core_version"] = info["core_version"]
        return attributes

    @property
    def media_title(self) -> str | None:
        """Return the title of the current media."""
        if not self._current_path:
            return None
        return PurePosixPath(self._current_path).name

    @property
    def media_playlist(self) -> str | None:
        """Return the folder the queue came from."""
        queue = getattr(self._runtime, "queue", None)
        return (queue.state.title or None) if queue is not None else None

    # ------------------------------------------------------------------
    # commands
    # ------------------------------------------------------------------
    async def async_turn_on(self) -> None:
        """Nothing to power on remotely; reset the machine."""
        await self._async_call(self._runtime.api.async_reset())

    async def async_turn_off(self) -> None:
        """Stop playback and remove any mounted disk."""
        await self.async_media_stop()

    async def async_select_source(self, source: str) -> None:
        """Remember which kind of media the user wants to start."""
        self._attr_source = source
        self.async_write_ha_state()

    async def async_play_media(
        self, media_type: MediaType | str, media_id: str, **kwargs: Any
    ) -> None:
        """Start a SID, PRG, CRT or disk image on the C64."""
        # Media chosen in the HA media browser arrives as a media-source URI;
        # the identifier of the Ultimate media source is the device path.
        if is_media_source_id(media_id):
            try:
                item = MediaSourceItem.from_uri(self.hass, media_id, self.entity_id)
            except ValueError as err:
                raise HomeAssistantError(f"Invalid media id {media_id}") from err
            media_id = _strip_device_prefix(self.hass, unquote(item.identifier or ""))
            if not media_id:
                raise HomeAssistantError("No file selected in the media browser")

        path, song = _split_media_id(media_id)
        if not path:
            raise HomeAssistantError("No media id given")

        if path.startswith(("http://", "https://")):
            raise HomeAssistantError(
                "UltimateControl needs a file path on the Ultimate or a "
                "media-source URI, not an http URL"
            )

        suffix = _suffix(path)
        self._cancel_stop_timer()

        if suffix in SID_EXTENSIONS:
            await self._async_play_sid(path, song)
        elif suffix == ".prg":
            await self._async_call(self._runtime.api.async_run_prg(path))
            self._set_state(MediaPlayerState.ON, path)
        elif suffix == ".crt":
            await self._async_call(self._runtime.api.async_run_crt(path))
            self._set_state(MediaPlayerState.ON, path)
        elif suffix in DISK_EXTENSIONS:
            await self._async_call(
                self._runtime.api.async_mount_drive(drive="a", image=path)
            )
            self._set_state(MediaPlayerState.ON, path)
        else:
            raise HomeAssistantError(
                f"Unsupported media type '{suffix or path}'. "
                "Supported: SID, PRG, CRT, D64, D71, D81, G64, G71."
            )

    async def async_media_next_track(self) -> None:
        """Play the next tune of the queue."""
        await self._async_queue_step("next")

    async def async_media_previous_track(self) -> None:
        """Play the previous tune of the queue."""
        await self._async_queue_step("previous")

    async def _async_queue_step(self, which: str) -> None:
        """Step the folder queue the dashboard started."""
        queue = getattr(self._runtime, "queue", None)
        if queue is None or not queue.state.items:
            raise HomeAssistantError(
                "There is no queue: start a folder or playlist in the dashboard first."
            )
        self._cancel_stop_timer()
        await self._async_call(getattr(queue, which)())
        notify_queue(self._runtime)

    async def async_media_stop(self) -> None:
        """Stop a running SID by resetting the C64."""
        queue = getattr(self._runtime, "queue", None)
        if queue is not None:
            queue.stop()
        self._cancel_stop_timer()
        await self._async_call(self._runtime.api.async_reset())
        self._set_state(MediaPlayerState.IDLE, None)

    async def async_media_pause(self) -> None:
        """Pause the machine (freezes the CPU)."""
        await self._async_call(self._runtime.api.async_pause())
        queue = getattr(self._runtime, "queue", None)
        if queue is not None:
            # A frozen machine must not get the next tune from the timer.
            queue.cancel()
            queue.state.playing = False
            queue.state.remaining = None
        self._set_state(MediaPlayerState.PAUSED, self._current_path)

    async def async_media_play(self) -> None:
        """Resume a paused machine, or replay the last SID."""
        queue = getattr(self._runtime, "queue", None)
        queue_idle = (
            queue is not None
            and queue.current is not None
            and not queue.state.playing
        )
        # After a restart the entity does not know it was paused, but a queue
        # that stands still on a tune is exactly what "resume" continues.
        if self._attr_state == MediaPlayerState.PAUSED or queue_idle:
            await self._async_call(self._runtime.api.async_resume())
            if queue is not None and queue.state.items and queue.current is not None:
                # Same as the dashboard: continue the queue from this tune.
                await self._async_call(queue.start())
                notify_queue(self._runtime)
                return
            self._set_state(MediaPlayerState.PLAYING, self._current_path)
            return
        if self._current_path and _suffix(self._current_path) in SID_EXTENSIONS:
            await self._async_play_sid(self._current_path, self._current_song)

    # ------------------------------------------------------------------
    # internals
    # ------------------------------------------------------------------
    async def _async_play_sid(self, path: str, song: int | None) -> None:
        """Play a SID from the device, or from disk when given a local file.

        The Ultimate II+ cannot download files over REST and has no writable
        RAM disk for a SID, so a file that is not on the device is streamed to
        the ``sidplay`` runner in one POST instead of being uploaded first.
        """
        data: bytes | None = None
        duration: int | None = None
        async with self._lock:
            # Only a plain path is looked at locally: a device path such as
            # /Usb0/song.sid must never be read from (or found on) this host.
            local_file = Path(path) if not path.startswith("/") else None
            if local_file is not None and local_file.is_file():
                data = await self.hass.async_add_executor_job(local_file.read_bytes)
                # The length goes two ways: with the upload, so the device's own
                # player knows it, and as a timer here, so the entity returns to
                # idle when the tune ends.
                duration = self._length_of(data, song)
                await self._async_call(
                    self._runtime.api.async_upload_and_play_sid(
                        data, song, ssl_payload_for(data, self._runtime.songlengths)
                    )
                )
            else:
                await self._async_call(
                    self._runtime.api.async_play_sid(path, song)
                )

        self._current_path = path
        self._current_song = song
        self._attr_media_content_type = MediaType.MUSIC
        self._attr_media_duration = duration
        self._set_state(MediaPlayerState.PLAYING, path)
        self._schedule_stop(self._attr_media_duration)

    def _lookup_duration(self, path: str, song: int | None) -> int | None:
        """Return the song length in seconds, if the database knows the file."""
        local_file = Path(path)
        if not local_file.is_file():
            return None
        try:
            data = local_file.read_bytes()
        except OSError:
            return None
        return self._length_of(data, song)

    def _length_of(self, data: bytes, song: int | None) -> int | None:
        """Return a SID's length in seconds from the database, by file hash."""
        lengths = self._runtime.songlengths
        if lengths.is_empty:
            return None
        length = lengths.get_length(data, (song or 1) - 1)
        return int(length) if length else None

    @callback
    def _schedule_stop(self, duration: int | None) -> None:
        """Return to idle after the song length has elapsed."""
        if not duration:
            return
        delay = max(duration, 1)
        self._stop_task = self.hass.async_create_background_task(
            self._async_stop_later(delay),
            name=f"{DOMAIN} sid stop {self.entity_id}",
        )

    async def _async_stop_later(self, delay: int) -> None:
        """Wait for the song to finish, then mark the entity idle."""
        try:
            await asyncio.sleep(delay)
        except asyncio.CancelledError:
            raise
        self._attr_state = MediaPlayerState.IDLE
        self._attr_media_position = 0
        self._attr_media_position_updated_at = None
        self.async_write_ha_state()

    @callback
    def _cancel_stop_timer(self) -> None:
        """Cancel a pending stop timer."""
        if self._stop_task and not self._stop_task.done():
            self._stop_task.cancel()
        self._stop_task = None

    @callback
    def _set_state(self, state: MediaPlayerState, path: str | None) -> None:
        """Update the state and write it to Home Assistant."""
        self._attr_state = state
        self._current_path = path
        self._attr_media_position = 0
        self._attr_media_position_updated_at = dt_util.utcnow() if path else None
        self.async_write_ha_state()

    async def _async_call(self, coro: Any) -> None:
        """Run an API call and translate its errors into HA errors."""
        try:
            await coro
        except UltimateAuthError as err:
            raise HomeAssistantError(str(err)) from err
        except UltimateConnectionError as err:
            raise HomeAssistantError(str(err)) from err
        except UltimateApiError as err:
            raise HomeAssistantError(str(err)) from err


class SidPlayerEntity(MediaPlayerEntity):
    """The virtual SID player: the card in an open browser does the playing.

    Home Assistant cannot make sound itself, so this entity is the remote
    control of the card: play, pause, next, volume ... are sent to every open
    SID player card, and the card reports what it plays. With no card open
    the entity is idle and a command says so.
    """

    _attr_has_entity_name = False
    _attr_should_poll = False
    _attr_supported_features = (
        MediaPlayerEntityFeature.PLAY
        | MediaPlayerEntityFeature.PAUSE
        | MediaPlayerEntityFeature.STOP
        | MediaPlayerEntityFeature.NEXT_TRACK
        | MediaPlayerEntityFeature.PREVIOUS_TRACK
        | MediaPlayerEntityFeature.VOLUME_SET
        | MediaPlayerEntityFeature.SHUFFLE_SET
        | MediaPlayerEntityFeature.REPEAT_SET
    )
    _attr_media_content_type = MediaType.MUSIC

    def __init__(
        self, runtime: UltimateControlRuntimeData, entry: UltimateControlConfigEntry
    ) -> None:
        """Initialise the entity."""
        self._runtime = runtime
        self._entry = entry
        self._attr_name = entry.title
        self._attr_unique_id = f"{entry.entry_id}_media_player"

    async def async_added_to_hass(self) -> None:
        """Follow the card's reports; age them out when the card goes away."""
        self._runtime.remote_listeners.append(self._changed)
        self.async_on_remove(lambda: self._runtime.remote_listeners.remove(self._changed))
        self.async_on_remove(
            async_track_time_interval(self.hass, self._tick, timedelta(seconds=15))
        )

    @callback
    def _changed(self) -> None:
        if self.hass is not None:
            self.async_write_ha_state()

    @callback
    def _tick(self, _now: Any) -> None:
        """Re-evaluate staleness: a closed tab must not stay 'playing'."""
        self.async_write_ha_state()

    @property
    def device_info(self) -> DeviceInfo:
        """Return the device the config flow registered."""
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name=self._entry.title,
            manufacturer=MANUFACTURER,
            model="SID Player (virtual)",
        )

    @property
    def _report(self) -> dict[str, Any]:
        report = self._runtime.remote
        if not report or time.time() - report.get("at", 0) > REMOTE_STALE_SECONDS:
            return {}
        return report

    @property
    def state(self) -> MediaPlayerState:
        """Return what the card reported, idle when no card is open."""
        return {
            "playing": MediaPlayerState.PLAYING,
            "paused": MediaPlayerState.PAUSED,
        }.get(self._report.get("state"), MediaPlayerState.IDLE)

    @property
    def media_title(self) -> str | None:
        """Return the title of the tune the card plays."""
        return self._report.get("title")

    @property
    def media_artist(self) -> str | None:
        """Return the author of the tune."""
        return self._report.get("artist")

    @property
    def media_duration(self) -> int | None:
        """Return the length of the tune in seconds."""
        value = self._report.get("duration")
        return int(value) if value else None

    @property
    def media_position(self) -> int | None:
        """Return the playing position in seconds."""
        value = self._report.get("position")
        return int(value) if value is not None and self._report else None

    @property
    def media_position_updated_at(self):
        """Return when the card reported the position."""
        return dt_util.utc_from_timestamp(self._report["at"]) if self._report else None

    @property
    def volume_level(self) -> float | None:
        """Return the card's volume."""
        return self._report.get("volume")

    @property
    def shuffle(self) -> bool | None:
        """Return whether the card plays the queue in random order."""
        return self._report.get("shuffle")

    @property
    def repeat(self) -> RepeatMode | None:
        """Return the card's repeat mode."""
        if not self._report:
            return None
        return RepeatMode.ALL if self._report.get("repeat") else RepeatMode.OFF

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the queue position and the open card's state."""
        report = self._report
        return {
            "card_open": bool(report),
            "queue_position": (report.get("index", -1) + 1) if report else None,
            "queue_length": report.get("count") if report else None,
            "tune": report.get("tune") if report else None,
            "tunes": report.get("tunes") if report else None,
            "current_media": report.get("path") if report else None,
        }

    def _send(self, command: str, value: Any = None) -> None:
        send_remote_command(self._runtime, command, value)

    async def async_media_play(self) -> None:
        """Resume or start the card's queue."""
        self._send("play")

    async def async_media_pause(self) -> None:
        """Pause the card."""
        self._send("pause")

    async def async_media_stop(self) -> None:
        """Stop the card."""
        self._send("stop")

    async def async_media_next_track(self) -> None:
        """Next tune."""
        self._send("next")

    async def async_media_previous_track(self) -> None:
        """Previous tune."""
        self._send("previous")

    async def async_set_volume_level(self, volume: float) -> None:
        """Set the card's volume."""
        self._send("volume", volume)

    async def async_set_shuffle(self, shuffle: bool) -> None:
        """Switch random order on or off."""
        self._send("shuffle", bool(shuffle))

    async def async_set_repeat(self, repeat: RepeatMode) -> None:
        """Switch repeating the queue on or off."""
        self._send("repeat", repeat != RepeatMode.OFF)
