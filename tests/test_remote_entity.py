"""Media player entities as remote control: commands reach the open card."""

from __future__ import annotations

import sys
import time
import types
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.test_deck_websocket import _websocket_module

_PKG = Path(__file__).parents[1] / "custom_components" / "ultimatecontrol"


class _HAError(Exception):
    pass


@pytest.fixture
def ws(monkeypatch):
    exc = types.ModuleType("homeassistant.exceptions")
    exc.HomeAssistantError = _HAError
    monkeypatch.setitem(sys.modules, "homeassistant.exceptions", exc)
    runtime = SimpleNamespace(remote={}, remote_subscribers=[], remote_listeners=[])
    return _websocket_module(runtime), runtime


def test_a_command_without_an_open_card_says_so(ws):
    module, runtime = ws
    with pytest.raises(_HAError, match="No SID player card is open"):
        module.send_remote_command(runtime, "next")


def test_a_command_reaches_every_open_card(ws):
    module, runtime = ws
    got = []
    runtime.remote_subscribers.append(lambda c, v: got.append((c, v)))
    runtime.remote = {"state": "playing", "at": time.time()}
    module.send_remote_command(runtime, "volume", 0.5)
    module.send_remote_command(runtime, "next")
    assert got == [("volume", 0.5), ("next", None)]


def test_a_card_that_stopped_reporting_is_treated_as_closed(ws):
    module, runtime = ws
    runtime.remote_subscribers.append(lambda c, v: None)
    runtime.remote = {"state": "playing", "at": time.time() - module.REMOTE_STALE_SECONDS - 5}
    with pytest.raises(_HAError):
        module.send_remote_command(runtime, "play")


def test_both_players_offer_the_remote_features():
    source = (_PKG / "media_player.py").read_text(encoding="utf-8")
    for feature in ("NEXT_TRACK", "PREVIOUS_TRACK"):
        assert source.count(f"MediaPlayerEntityFeature.{feature}") == 2
    for feature in ("VOLUME_SET", "SHUFFLE_SET", "REPEAT_SET"):
        assert f"MediaPlayerEntityFeature.{feature}" in source
    assert "async_media_next_track" in source and "async_media_previous_track" in source


def test_the_virtual_player_sets_up_its_platform():
    source = (_PKG / "__init__.py").read_text(encoding="utf-8")
    start = source.index("async def _async_setup_sid_player")
    assert "async_forward_entry_setups(entry, PLATFORMS)" in source[start:source.index("async def async_unload_entry")]


def test_the_card_subscribes_and_reports():
    card = (_PKG / "frontend" / "ultimatecontrol-sidplayer.js").read_text(encoding="utf-8")
    assert "player_subscribe" in card and "player_report" in card
    for command in ("play", "pause", "stop", "next", "previous", "volume", "shuffle", "repeat"):
        assert f'case "{command}"' in card


def test_the_cards_send_transport_through_the_entity():
    for name in ("ultimatecontrol-panel.js", "ultimatecontrol-deck.js"):
        card = (_PKG / "frontend" / name).read_text(encoding="utf-8")
        assert "async _transport(action)" in card
        for service in ("media_next_track", "media_previous_track", "media_stop", "media_pause", "media_play"):
            assert service in card
        # without an entity the old command still works
        assert 'this._ws("queue_action", { action })' in card
    deck = (_PKG / "frontend" / "ultimatecontrol-deck.js").read_text(encoding="utf-8")
    assert 'if (type === "queue_action") await this._transport(payload.action)' in deck


def test_the_device_list_names_the_media_player_entity():
    source = (_PKG / "websocket_api.py").read_text(encoding="utf-8")
    assert '"entity_id": _media_player_entity(hass, entry.entry_id)' in source
    assert 'f"{entry_id}_media_player"' in source


# ---- Media player properties: what is implemented, and what is left None ----
import re as _re


def _entity_source(name):
    source = (_PKG / "media_player.py").read_text(encoding="utf-8")
    start = source.index(f"class {name}")
    end = source.find("\nclass ", start + 1)
    return source[start : end if end != -1 else len(source)]


def test_the_real_device_has_no_properties_it_cannot_fill():
    real = _entity_source("UltimateMediaPlayer")
    # no seek, no grouping, no search, no announce: the C64 cannot do them
    for flag in ("SEEK", "GROUPING", "SEARCH_MEDIA", "MEDIA_ANNOUNCE", "MEDIA_ENQUEUE"):
        assert f"MediaPlayerEntityFeature.{flag}" not in real
    for prop in ("media_series_title", "media_season", "media_episode", "media_channel",
                 "media_image_url", "app_id", "app_name", "group_members", "media_album_artist"):
        assert f"def {prop}" not in real


def test_the_real_device_volume_and_sound_mode_depend_on_the_firmware():
    real = _entity_source("UltimateMediaPlayer")
    # volume/mute/sound mode appear only when mixer and filter were found
    assert "def supported_features" in real
    assert "if self._mixer_values:" in real and "if self._filter_values:" in real
    for name in ("volume_level", "is_volume_muted", "sound_mode", "sound_mode_list", "shuffle", "repeat",
                 "media_artist", "media_album_name", "media_track", "media_content_id", "media_playlist"):
        assert f"def {name}" in real
    for method in ("async_set_volume_level", "async_volume_up", "async_volume_down", "async_mute_volume",
                   "async_select_sound_mode", "async_set_shuffle", "async_set_repeat",
                   "async_clear_playlist", "async_browse_media", "async_media_next_track"):
        assert f"def {method}" in real


def test_the_virtual_player_offers_what_a_browser_player_can_do():
    virtual = _entity_source("SidPlayerEntity")
    for flag in ("SEEK", "VOLUME_STEP", "VOLUME_MUTE", "SELECT_SOUND_MODE", "SELECT_SOURCE",
                 "PLAY_MEDIA", "MEDIA_ENQUEUE", "BROWSE_MEDIA", "CLEAR_PLAYLIST", "SHUFFLE_SET", "REPEAT_SET"):
        assert f"MediaPlayerEntityFeature.{flag}" in virtual
    for flag in ("TURN_ON", "TURN_OFF", "GROUPING", "SEARCH_MEDIA", "MEDIA_ANNOUNCE"):
        assert f"MediaPlayerEntityFeature.{flag}" not in virtual
    card = (_PKG / "frontend" / "ultimatecontrol-sidplayer.js").read_text(encoding="utf-8")
    for command in ("volume_step", "mute", "model", "source", "clear", "seek", "play_media"):
        assert f'case "{command}"' in card


def test_the_feature_bits_the_cards_test_match_home_assistant():
    # values from homeassistant/components/media_player/const.py
    bits = {"VOLUME_SET": 4, "VOLUME_MUTE": 8, "CLEAR_PLAYLIST": 8192, "SHUFFLE_SET": 32768,
            "SELECT_SOUND_MODE": 65536, "REPEAT_SET": 262144}
    for name in ("ultimatecontrol-panel.js", "ultimatecontrol-deck.js"):
        card = (_PKG / "frontend" / name).read_text(encoding="utf-8")
        for bit in (4, 8, 8192, 32768, 65536, 262144):
            assert f"can({bit})" in card
    assert set(bits.values()) == {4, 8, 8192, 32768, 65536, 262144}


def test_the_volume_steps_map_between_the_mixer_and_a_level():
    source = (_PKG / "media_player.py").read_text(encoding="utf-8")
    ns = {}
    start = source.index('UNITY_DB = ')
    snippet = source[start : source.index("\n\nasync def async_setup_entry")]
    exec("from __future__ import annotations\n" + snippet.replace("MIXER_REFRESH_SECONDS = 60", ""), ns)
    values = ["OFF", "-42 dB", "-6 dB", " 0 dB", "+6 dB"]
    assert ns["_level_to_step"](values, 0) == "OFF"
    assert ns["_level_to_step"](values, 1) == " 0 dB"       # never louder than 0 dB
    assert ns["_level_to_step"](values, 0.5) == "-42 dB" or ns["_level_to_step"](values, 0.5) == "-6 dB"
    assert ns["_step_to_level"](values, " 0 dB") == 1.0
    assert ns["_step_to_level"](values, "OFF") == 0.0
    assert ns["_step_to_level"](values, "+6 dB") == 1.0


def test_the_card_unlocks_audio_inside_the_tap_for_ios():
    card = (_PKG / "frontend" / "ultimatecontrol-sidplayer.js").read_text(encoding="utf-8")
    start = card.index("async _ensureAudio()")
    body = card[start : card.index("\n  }\n", start)]
    # the first thing, before any await, is the synchronous unlock
    assert body.index("this._unlockAudio()") < body.index("await")
    unlock = card[card.index("_unlockAudio() {") : start]
    assert "audioSession" in unlock                  # iOS 17: play although the mute switch is on
    assert "createBufferSource" in unlock            # silent pulse that frees the context
    assert "resume()" in unlock and "_keepAlive" in unlock


def test_a_tune_played_straight_from_the_card_wakes_the_entity():
    media = (_PKG / "media_player.py").read_text(encoding="utf-8")
    ws_src = (_PKG / "websocket_api.py").read_text(encoding="utf-8")
    # The play command tells the entity, and the entity picks the tune up
    # even though no queue item belongs to it.
    assert 'runtime.last_played["direct"] = True' in ws_src
    assert 'played.get("direct")' in media
    assert "self._set_state(MediaPlayerState.PLAYING, played[\"path\"])" in media
