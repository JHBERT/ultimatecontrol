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
