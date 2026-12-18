"""The device picker must show the name the user gave the device."""

from __future__ import annotations

import ast
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "custom_components" / "ultimatecontrol"


def _functions():
    tree = ast.parse((BASE / "websocket_api.py").read_text(encoding="utf-8"))
    return {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}


class _Device:
    def __init__(self, name, name_by_user=None):
        self.name = name
        self.name_by_user = name_by_user


class _Registry:
    def __init__(self, device):
        self._device = device

    def async_get_device(self, identifiers=None):
        return self._device


def _call(device):
    """Run _device_name with the given registry result."""
    namespace: dict = {"Any": object, "DOMAIN": "ultimatecontrol"}
    source = (BASE / "websocket_api.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    wanted = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name in ("_device_name", "_device_registry")
    ]
    module = ast.Module(body=wanted, type_ignores=[])
    exec(compile(module, "ws", "exec"), namespace)  # noqa: S102
    return namespace["_device_name"](_Registry(device), "abc")


def test_the_name_the_user_gave_wins():
    assert _call(_Device("Ultimate 2 Cartridge", "C64 im Wohnzimmer")) == "C64 im Wohnzimmer"


def test_without_a_rename_the_device_name_is_used():
    assert _call(_Device("Ultimate 2 Cartridge")) == "Ultimate 2 Cartridge"


def test_a_missing_device_gives_an_empty_name():
    assert _call(None) == ""


def test_the_command_reports_the_registry_name():
    tree = ast.parse((BASE / "websocket_api.py").read_text(encoding="utf-8"))
    source = ast.get_source_segment(
        (BASE / "websocket_api.py").read_text(encoding="utf-8"),
        next(n for n in tree.body if isinstance(n, ast.AsyncFunctionDef) and n.name == "ws_devices"),
    )
    assert '"name": _device_name(registry, entry.entry_id)' in source
