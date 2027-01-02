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
    BrowseMedia,
    MediaClass,
    MediaPlayerDeviceClass,
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
    RepeatMode,
)
from homeassistant.components import media_source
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
from .websocket_api import (
    REMOTE_STALE_SECONDS,
    _library,
    notify_queue,
    queue_for,
    send_remote_command,
)

_LOGGER = logging.getLogger(__name__)

PARALLEL_UPDATES = 1

REAL_FEATURES = (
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
    | MediaPlayerEntityFeature.CLEAR_PLAYLIST
    | MediaPlayerEntityFeature.SHUFFLE_SET
    | MediaPlayerEntityFeature.REPEAT_SET
)

# The four SID outputs of the Ultimate's audio mixer (REST: /v1/configs).
MIXER = "Audio Mixer"
MIXER_ITEMS = ("Vol UltiSid 1", "Vol UltiSid 2", "Vol Socket 1", "Vol Socket 2")
# Volume 1.0 is 0 dB; the mixer can boost further, the entity does not.
UNITY_DB = " 0 dB"
# "Sound mode" = the filter curve of the two UltiSIDs.
FILTER = "UltiSID Configuration"
FILTER_ITEMS = ("UltiSID 1 Filter Curve", "UltiSID 2 Filter Curve")
MIXER_REFRESH_SECONDS = 60


def _step_to_level(values: list[str], current: str) -> float | None:
    """Map a mixer value (" -6 dB") to 0..1 on the steps from OFF up to 0 dB."""
    steps = values[: values.index(UNITY_DB) + 1] if UNITY_DB in values else values
    if current not in steps:
        return 1.0 if current in values else None
    return steps.index(current) / (len(steps) - 1)


def _level_to_step(values: list[str], level: float) -> str:
    """Map 0..1 to the nearest mixer step between OFF and 0 dB."""
    steps = values[: values.index(UNITY_DB) + 1] if UNITY_DB in values else values
    return steps[round(max(0.0, min(1.0, level)) * (len(steps) - 1))]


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
    _base_features = REAL_FEATURES
    _attr_device_class = MediaPlayerDeviceClass.SPEAKER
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
        # Mixer and filter exist only on some firmware/devices; None = absent.
        self._volume: float | None = None
        self._muted: bool | None = None
        self._mixer_values: list[str] | None = None
        self._saved_mix: dict[str, str] = {}
        self._filter_values: list[str] | None = None
        self._sound_mode: str | None = None
        self._mixer_checked = 0.0
        self._last_info: dict[str, Any] = {}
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
        await self._async_read_mixer()
        self._handle_coordinator()

    @property
    def supported_features(self) -> MediaPlayerEntityFeature:
        """Offer volume and sound mode only when the device has a mixer/filter."""
        features = self._base_features
        if self._mixer_values:
            features |= (
                MediaPlayerEntityFeature.VOLUME_SET
                | MediaPlayerEntityFeature.VOLUME_STEP
                | MediaPlayerEntityFeature.VOLUME_MUTE
            )
        if self._filter_values:
            features |= MediaPlayerEntityFeature.SELECT_SOUND_MODE
        return features

    @property
    def volume_level(self) -> float | None:
        """Return the mixer volume of the SID outputs (0 = off, 1 = 0 dB)."""
        return self._volume

    @property
    def is_volume_muted(self) -> bool | None:
        """Return whether all SID outputs are off."""
        return self._muted

    @property
    def sound_mode(self) -> str | None:
        """Return the filter curve of the UltiSIDs."""
        return self._sound_mode

    @property
    def sound_mode_list(self) -> list[str] | None:
        """Return the filter curves the firmware offers."""
        return self._filter_values

    async def _async_read_mixer(self) -> None:
        """Read mixer and filter from the device; absent on devices without."""
        api = self._runtime.api
        try:
            item = await api.async_get_config_item(MIXER, MIXER_ITEMS[0])
            values = list(item.get("values") or [])
            if values:
                self._mixer_values = values
                category = await api.async_get_config_category(MIXER)
                current = [str(category.get(name, "")) for name in MIXER_ITEMS if name in category]
                levels = [_step_to_level(values, c) for c in current]
                self._muted = bool(current) and all(c.strip() == "OFF" for c in current)
                known = [x for x in levels if x is not None]
                self._volume = max(known) if known else None
        except Exception as err:  # noqa: BLE001 - a missing mixer must never block the entity
            _LOGGER.debug("No audio mixer readable: %s", err)
            self._mixer_values = None
            self._volume = self._muted = None
        try:
            item = await api.async_get_config_item(FILTER, FILTER_ITEMS[0])
            self._filter_values = list(item.get("values") or []) or None
            self._sound_mode = item.get("current") if self._filter_values else None
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("No UltiSID filter readable: %s", err)
            self._filter_values = None
            self._sound_mode = None
        self._mixer_checked = time.monotonic()

    async def async_set_volume_level(self, volume: float) -> None:
        """Set all SID outputs of the mixer to one level (1.0 = 0 dB)."""
        if not self._mixer_values:
            raise HomeAssistantError("This device has no audio mixer")
        value = _level_to_step(self._mixer_values, volume)
        for name in MIXER_ITEMS:
            await self._async_call(self._runtime.api.async_set_config(MIXER, name, value))
        self._saved_mix = {}
        self._volume = _step_to_level(self._mixer_values, value)
        self._muted = value.strip() == "OFF"
        self.async_write_ha_state()

    async def async_volume_up(self) -> None:
        """One mixer step louder (up to 0 dB)."""
        await self._async_volume_step(1)

    async def async_volume_down(self) -> None:
        """One mixer step quieter."""
        await self._async_volume_step(-1)

    async def _async_volume_step(self, direction: int) -> None:
        if not self._mixer_values:
            raise HomeAssistantError("This device has no audio mixer")
        steps = self._mixer_values[: self._mixer_values.index(UNITY_DB) + 1] if UNITY_DB in self._mixer_values else self._mixer_values
        now = round((self._volume or 0.0) * (len(steps) - 1))
        target = max(0, min(len(steps) - 1, now + direction))
        await self.async_set_volume_level(target / (len(steps) - 1))

    async def async_mute_volume(self, mute: bool) -> None:
        """Switch the SID outputs off, or back to what they were."""
        if not self._mixer_values:
            raise HomeAssistantError("This device has no audio mixer")
        api = self._runtime.api
        if mute:
            current = await api.async_get_config_category(MIXER)
            self._saved_mix = {
                n: str(current[n]) for n in MIXER_ITEMS if n in current and str(current[n]).strip() != "OFF"
            }
            for name in MIXER_ITEMS:
                await self._async_call(api.async_set_config(MIXER, name, "OFF"))
        else:
            restore = self._saved_mix or {n: UNITY_DB for n in MIXER_ITEMS}
            for name, value in restore.items():
                await self._async_call(api.async_set_config(MIXER, name, value))
            self._saved_mix = {}
        self._muted = mute
        await self._async_read_mixer_soon()

    async def _async_read_mixer_soon(self) -> None:
        await self._async_read_mixer()
        self.async_write_ha_state()

    async def async_select_sound_mode(self, sound_mode: str) -> None:
        """Set the filter curve of both UltiSIDs."""
        if not self._filter_values or sound_mode not in self._filter_values:
            raise HomeAssistantError(f"Unknown sound mode {sound_mode}")
        for name in FILTER_ITEMS:
            await self._async_call(self._runtime.api.async_set_config(FILTER, name, sound_mode))
        self._sound_mode = sound_mode
        self.async_write_ha_state()

    @property
    def shuffle(self) -> bool | None:
        """Return whether the queue plays in random order."""
        queue = getattr(self._runtime, "queue", None)
        return queue.shuffle if queue is not None else False

    @property
    def repeat(self) -> RepeatMode | None:
        """Return the repeat mode of the queue."""
        queue = getattr(self._runtime, "queue", None)
        return RepeatMode(queue.repeat) if queue is not None else RepeatMode.OFF

    async def async_set_shuffle(self, shuffle: bool) -> None:
        """Play the queue in random order."""
        queue_for(self._runtime).shuffle = bool(shuffle)
        self.async_write_ha_state()

    async def async_set_repeat(self, repeat: RepeatMode) -> None:
        """Repeat the whole queue, one tune, or nothing."""
        queue_for(self._runtime).repeat = RepeatMode(repeat).value
        self.async_write_ha_state()

    async def async_clear_playlist(self) -> None:
        """Empty the queue (the tune that plays keeps playing)."""
        queue = getattr(self._runtime, "queue", None)
        if queue is not None:
            queue.replace([], title="")
            notify_queue(self._runtime)
        self.async_write_ha_state()

    async def async_browse_media(
        self,
        media_content_type: MediaType | str | None = None,
        media_content_id: str | None = None,
    ) -> BrowseMedia:
        """Browse the files of the Ultimate through the media source."""
        return await media_source.async_browse_media(self.hass, media_content_id)

    @callback
    def _queue_moved(self) -> None:
        """Take over state and title when the queue plays or advances."""
        queue = getattr(self._runtime, "queue", None)
        item = queue.current if queue is not None else None
        played = getattr(self._runtime, "last_played", None) or {}
        if (
            played.get("direct")
            and not (queue is not None and queue.state.playing)
            and played.get("path")
        ):
            # A tune started straight from the card, outside the queue.
            played.pop("direct", None)
            self._cancel_stop_timer()
            length = played.get("song_length") or played.get("length")
            self._current_path = played["path"]
            self._current_song = played.get("song")
            self._attr_media_content_type = MediaType.MUSIC
            self._attr_media_duration = int(length) if length else None
            self._set_state(MediaPlayerState.PLAYING, played["path"])
            self._schedule_stop(self._attr_media_duration)
            return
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
        if (
            self._mixer_values
            and self.hass is not None
            and time.monotonic() - self._mixer_checked > MIXER_REFRESH_SECONDS
        ):
            self._mixer_checked = time.monotonic()
            self.hass.async_create_task(self._async_read_mixer_soon())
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
    def _tags(self) -> dict[str, Any]:
        """Return the header tags of the tune the queue plays, if known."""
        played = getattr(self._runtime, "last_played", None) or {}
        if played.get("path") == self._current_path or (
            self._current_path and played.get("name") == PurePosixPath(self._current_path).name
        ):
            return played
        return {}

    @property
    def media_title(self) -> str | None:
        """Return the title of the current media."""
        if not self._current_path:
            return None
        return self._tags.get("title") or PurePosixPath(self._current_path).name

    @property
    def media_artist(self) -> str | None:
        """Return the author of the tune (SID header)."""
        return self._tags.get("author") or None

    @property
    def media_album_name(self) -> str | None:
        """Return the "released" line of the SID header (year and publisher)."""
        return self._tags.get("released") or None

    @property
    def media_track(self) -> int | None:
        """Return the sub tune number."""
        return self._current_song if self._current_path else None

    @property
    def media_content_id(self) -> str | None:
        """Return the path of the current media."""
        return self._current_path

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
        position = None
        if self._attr_media_position_updated_at is not None:
            position = (self._attr_media_position or 0) + int(
                (dt_util.utcnow() - self._attr_media_position_updated_at).total_seconds()
            )
        self._set_state(MediaPlayerState.PAUSED, self._current_path)
        if position is not None:
            self._attr_media_position = position
            self.async_write_ha_state()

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
        | MediaPlayerEntityFeature.VOLUME_STEP
        | MediaPlayerEntityFeature.VOLUME_MUTE
        | MediaPlayerEntityFeature.SHUFFLE_SET
        | MediaPlayerEntityFeature.REPEAT_SET
        | MediaPlayerEntityFeature.SEEK
        | MediaPlayerEntityFeature.SELECT_SOUND_MODE
        | MediaPlayerEntityFeature.SELECT_SOURCE
        | MediaPlayerEntityFeature.PLAY_MEDIA
        | MediaPlayerEntityFeature.MEDIA_ENQUEUE
        | MediaPlayerEntityFeature.BROWSE_MEDIA
        | MediaPlayerEntityFeature.CLEAR_PLAYLIST
    )
    _attr_device_class = MediaPlayerDeviceClass.SPEAKER
    _attr_media_content_type = MediaType.MUSIC
    _attr_sound_mode_list = ["Auto", "MOS 6581", "MOS 8580"]
    _attr_source_list = ["library", "favorites"]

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
    def is_volume_muted(self) -> bool | None:
        """Return whether the card is muted."""
        return self._report.get("muted") if self._report else None

    @property
    def sound_mode(self) -> str | None:
        """Return the SID chip model the card emulates."""
        if not self._report:
            return None
        return {"6581": "MOS 6581", "8580": "MOS 8580"}.get(
            str(self._report.get("model")), "Auto"
        )

    @property
    def source(self) -> str | None:
        """Return which folder the card browses: library or favorites."""
        return self._report.get("source") if self._report else None

    @property
    def media_album_name(self) -> str | None:
        """Return the "released" line of the SID header."""
        return self._report.get("released")

    @property
    def media_track(self) -> int | None:
        """Return the sub tune number."""
        return self._report.get("tune")

    @property
    def media_content_id(self) -> str | None:
        """Return the library path of the tune."""
        return self._report.get("path")

    @property
    def media_playlist(self) -> str | None:
        """Return the folder the queue was built from."""
        return self._report.get("folder")

    @property
    def shuffle(self) -> bool | None:
        """Return whether the card plays the queue in random order."""
        return self._report.get("shuffle")

    @property
    def repeat(self) -> RepeatMode | None:
        """Return the card's repeat mode."""
        if not self._report:
            return None
        value = self._report.get("repeat")
        if value is True:
            return RepeatMode.ALL
        return RepeatMode(value) if value in ("all", "one") else RepeatMode.OFF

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
        """Repeat nothing, the queue or one tune."""
        self._send("repeat", RepeatMode(repeat).value)

    async def async_media_seek(self, position: float) -> None:
        """Jump to a time: a SID cannot seek, the card re-renders up to it."""
        self._send("seek", position)

    async def async_volume_up(self) -> None:
        """Louder by one step."""
        self._send("volume_step", 0.1)

    async def async_volume_down(self) -> None:
        """Quieter by one step."""
        self._send("volume_step", -0.1)

    async def async_mute_volume(self, mute: bool) -> None:
        """Mute or unmute the card."""
        self._send("mute", bool(mute))

    async def async_select_sound_mode(self, sound_mode: str) -> None:
        """Choose the SID chip model."""
        model = {"MOS 6581": "6581", "MOS 8580": "8580"}.get(sound_mode, "auto")
        self._send("model", model)

    async def async_select_source(self, source: str) -> None:
        """Switch the card between library and favourites."""
        if source not in ("library", "favorites"):
            raise HomeAssistantError(f"Unknown source {source}")
        self._send("source", source)

    async def async_clear_playlist(self) -> None:
        """Empty the card's queue."""
        self._send("clear")

    async def async_browse_media(
        self,
        media_content_type: MediaType | str | None = None,
        media_content_id: str | None = None,
    ) -> BrowseMedia:
        """Browse the SID library (media source of the integration)."""
        return await media_source.async_browse_media(self.hass, media_content_id)

    async def async_play_media(
        self, media_type: MediaType | str, media_id: str, **kwargs: Any
    ) -> None:
        """Play (or add to the queue) a SID of the library: "library/Folder/x.sid"."""
        if is_media_source_id(media_id):
            raise HomeAssistantError(
                "Pick the tune by its library path, for example library/MUSICIANS/H/Hubbard_Rob/Commando.sid"
            )
        source, _, path = media_id.partition("/")
        if source not in ("library", "favorites") or not path:
            raise HomeAssistantError(
                "Media id must look like library/Folder/Tune.sid or favorites/Tune.sid"
            )
        enqueue = kwargs.get("enqueue")
        self._send("play_media", {"source": source, "path": path, "enqueue": str(getattr(enqueue, "value", enqueue) or "play")})
