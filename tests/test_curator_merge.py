"""The merge half of the curator: take over what the selection is missing."""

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
        "ultimatecontrol.curator", BASE / "curator.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["ultimatecontrol.curator"] = module
    spec.loader.exec_module(module)
    return module


def _write(path: Path, payload: bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"H".ljust(124, b"\x00") + payload)
    return path


def test_a_missing_tune_is_taken_over(tmp_path):
    module = _module()
    _write(tmp_path / "hvsc" / "Commando.sid", b"tune")
    _write(tmp_path / "phat" / "Other.sid", b"x")
    plan = module.merge(tmp_path / "phat", tmp_path / "hvsc", copy=False)
    assert [entry["local_name"] for entry in plan["taken"]] == ["Commando.sid"]
    assert plan["copied"] == 0
    assert not (tmp_path / "phat" / "Commando.sid").exists()


def test_copy_writes_the_file(tmp_path):
    module = _module()
    _write(tmp_path / "hvsc" / "Commando.sid", b"tune")
    _write(tmp_path / "phat" / "Other.sid", b"x")
    plan = module.merge(tmp_path / "phat", tmp_path / "hvsc", copy=True)
    assert plan["copied"] == 1
    assert (tmp_path / "phat" / "Commando.sid").read_bytes().endswith(b"tune")


def test_an_outdated_tune_is_replaced(tmp_path):
    module = _module()
    _write(tmp_path / "hvsc" / "Commando.sid", b"new")
    _write(tmp_path / "phat" / "Commando.sid", b"old")
    plan = module.merge(tmp_path / "phat", tmp_path / "hvsc", copy=True)
    assert [entry["status"] for entry in plan["taken"]] == [module.UPDATE]
    assert (tmp_path / "phat" / "Commando.sid").read_bytes().endswith(b"new")


def test_an_unknown_tune_is_left_alone(tmp_path):
    module = _module()
    _write(tmp_path / "hvsc" / "Commando.sid", b"tune")
    _write(tmp_path / "phat" / "Mystery.sid", b"other")
    plan = module.merge(tmp_path / "phat", tmp_path / "hvsc", copy=True)
    # Commando.sid fehlt in der Auswahl und kommt dazu, Mystery.sid bleibt liegen.
    assert [entry["local_name"] for entry in plan["taken"]] == ["Commando.sid"]
    assert [entry["status"] for entry in plan["skipped"]] == [module.UNKNOWN]


def test_a_perfect_match_is_not_copied(tmp_path):
    module = _module()
    _write(tmp_path / "hvsc" / "Commando.sid", b"tune")
    _write(tmp_path / "phat" / "Commando.sid", b"tune")
    plan = module.merge(tmp_path / "phat", tmp_path / "hvsc", copy=True)
    assert plan["taken"] == []
    assert plan["copied"] == 0


def test_the_target_can_be_another_folder(tmp_path):
    module = _module()
    _write(tmp_path / "hvsc" / "Commando.sid", b"tune")
    _write(tmp_path / "phat" / "Other.sid", b"x")
    plan = module.merge(
        tmp_path / "phat", tmp_path / "hvsc", tmp_path / "out", copy=True
    )
    assert (tmp_path / "out" / "Commando.sid").is_file()
    assert not (tmp_path / "phat" / "Commando.sid").exists()
    assert plan["target"].endswith("out")
