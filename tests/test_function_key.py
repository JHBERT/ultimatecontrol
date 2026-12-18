"""F1..F8 as keyboard buffer bytes, and the command that sends them."""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "custom_components" / "ultimatecontrol"


def _module():
    package = types.ModuleType("ultimatecontrol")
    package.__path__ = [str(BASE)]
    sys.modules["ultimatecontrol"] = package
    spec = importlib.util.spec_from_file_location(
        "ultimatecontrol.keyboard", BASE / "keyboard.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["ultimatecontrol.keyboard"] = module
    spec.loader.exec_module(module)
    return module


def test_every_function_key_is_one_byte():
    module = _module()
    for number in range(1, 9):
        assert len(module.function_key(number)) == 1


def test_the_codes_are_the_ones_the_kernal_reports():
    module = _module()
    assert module.function_key(1) == b"\x85"
    assert module.function_key(3) == b"\x86"
    assert module.function_key(8) == b"\x8c"


def test_the_codes_are_all_different():
    module = _module()
    codes = {module.function_key(number) for number in range(1, 9)}
    assert len(codes) == 8


def test_a_key_outside_the_range_says_so():
    module = _module()
    for number in (0, 9, 12):
        try:
            module.function_key(number)
        except module.KeyboardError as err:
            assert "F1 bis F8" in str(err)
        else:
            raise AssertionError(f"F{number} wurde nicht abgelehnt")


def test_the_schema_names_the_function_key_command():
    """The card sends entry_id and key; the schema must accept both."""
    import ast

    tree = ast.parse((BASE / "websocket_api.py").read_text(encoding="utf-8"))
    found: dict[str, set[str]] = {}
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for decorator in node.decorator_list:
            call = decorator if isinstance(decorator, ast.Call) else None
            if call is None or not call.args:
                continue
            if getattr(call.func, "attr", "") != "websocket_command":
                continue
            schema = call.args[0]
            if not isinstance(schema, ast.Dict):
                continue
            keys = set()
            for key in schema.keys:
                if isinstance(key, ast.Call) and key.args:
                    if isinstance(key.args[0], ast.Constant):
                        keys.add(str(key.args[0].value))
            found[node.name] = keys
    assert "entry_id" in found["ws_function_key"]
    assert "key" in found["ws_function_key"]
