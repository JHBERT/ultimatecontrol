"""The virtual SID player: a device without hardware, a card, an emulator."""

from __future__ import annotations

import ast
import importlib.util
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "custom_components" / "ultimatecontrol"


def _device_type():
    spec = importlib.util.spec_from_file_location("device_type", BASE / "device_type.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_player_is_a_known_type_but_not_a_dropdown_choice():
    dt = _device_type()
    assert dt.TYPE_SID_PLAYER == "sid_player"
    assert dt.TYPE_SID_PLAYER not in dt.DEVICE_TYPES
    assert dt.resolve_device_type("sid_player", {}) == "sid_player"
    assert dt.capabilities_for("sid_player")["screen_mirror"] is False


def test_the_card_files_exist_and_are_served():
    for name in ("ultimatecontrol-sidplayer.js", "ultimatecontrol-sidengine.js"):
        assert (BASE / "frontend" / name).is_file()
    source = (BASE / "__init__.py").read_text(encoding="utf-8")
    assert "SidPlayerView()" in source
    assert "PLAYER_URL" in source
    # the view sits inside the register-once guard
    body = source[source.index("def _async_serve_panel"):]
    assert body.index("if not hass.data.get") < body.index("SidPlayerView()")


def test_the_engine_credits_hermit_and_keeps_its_license_note():
    text = (BASE / "frontend" / "ultimatecontrol-sidengine.js").read_text(encoding="utf-8")
    assert "Hermit" in text and "WTF" in text
    assert "export function createSidEngine" in text


def test_ultimate_cards_never_list_the_player():
    source = (BASE / "websocket_api.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    func = next(n for n in tree.body if isinstance(n, ast.AsyncFunctionDef) and n.name == "ws_devices")
    code = ast.get_source_segment(source, func)
    assert "TYPE_SID_PLAYER" in code and 'msg.get("player")' in code


def test_the_config_flow_offers_the_player_and_it_has_no_options():
    source = (BASE / "config_flow.py").read_text(encoding="utf-8")
    assert 'menu_options=["ultimate", "sid_player"]' in source
    assert 'reason="no_options"' in source
    assert "SID_PLAYER_UNIQUE_ID" in source


def test_strings_match_the_translation_and_name_every_step():
    strings = json.loads((BASE / "strings.json").read_text(encoding="utf-8"))
    english = json.loads((BASE / "translations" / "en.json").read_text(encoding="utf-8"))
    assert strings == english
    steps = strings["config"]["step"]
    for step in ("user", "ultimate", "sid_player"):
        assert step in steps
    assert set(steps["user"]["menu_options"]) == {"ultimate", "sid_player"}


def test_sid_data_checks_the_magic_and_size():
    source = (BASE / "websocket_api.py").read_text(encoding="utf-8")
    assert "ws_sid_data" in source
    assert "async_register_command(hass, ws_sid_data)" in source
    assert "MAX_SID_BYTES" in source and "SID_MAGIC" in source
