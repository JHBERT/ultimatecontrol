"""The curator's choices: replace what is clear, ask about the rest."""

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


def test_an_outdated_tune_is_replaced_automatically(tmp_path):
    module = _module()
    _write(tmp_path / "hvsc" / "Commando.sid", b"new")
    _write(tmp_path / "phat" / "Commando.sid", b"old")
    plan = module.merge(tmp_path / "phat", tmp_path / "hvsc", copy=True)
    assert plan["copied"] == 1
    assert plan["choices"] == []
    assert (tmp_path / "phat" / "Commando.sid").read_bytes().endswith(b"new")


def test_an_ambiguous_tune_is_offered_as_a_choice(tmp_path):
    module = _module()
    # Zwei HVSC-Ordner, derselbe Dateiname, keiner passt dem Hash nach.
    _write(tmp_path / "hvsc" / "Mega/Tune.sid", b"one")
    _write(tmp_path / "hvsc" / "Other/Tune.sid", b"two")
    _write(tmp_path / "phat" / "Tune.sid", b"three")
    plan = module.merge(tmp_path / "phat", tmp_path / "hvsc", copy=False)
    # Zwei Kandidaten unter einem Namen: die Wahl fragt, statt zu ersetzen.
    assert len(plan["choices"]) == 1
    assert plan["choices"][0]["candidates"] == [
        {"name": "Tune.sid", "path": "Mega/Tune.sid"},
        {"name": "Tune.sid", "path": "Other/Tune.sid"},
    ]
    # Nichts wurde ersetzt: die Wahl ist offen.
    assert (tmp_path / "phat" / "Tune.sid").read_bytes().endswith(b"three")


def test_a_choice_copies_the_picked_candidate(tmp_path):
    module = _module()
    _write(tmp_path / "hvsc" / "Mega/Tune.sid", b"one")
    _write(tmp_path / "hvsc" / "Mega/Tune.sid.bak.sid", b"two")
    _write(tmp_path / "phat" / "Tune.sid", b"three")
    plan = module.merge(
        tmp_path / "phat",
        tmp_path / "hvsc",
        copy=True,
        choices=[("Tune.sid", "Mega/Tune.sid")],
    )
    # Tune.sid.bak.sid kommt aus dem Nachschub fehlender Namen dazu.
    assert plan["copied"] == 2
    assert (tmp_path / "phat" / "Tune.sid").read_bytes().endswith(b"one")
    assert (tmp_path / "phat" / "Tune.sid.bak.sid").read_bytes().endswith(b"two")
    assert plan["choices"] == []


def test_a_choice_writes_under_the_local_name(tmp_path):
    module = _module()
    _write(tmp_path / "hvsc" / "Mega/Original.sid", b"real")
    _write(tmp_path / "phat" / "Cracked.sid", b"other")
    plan = module.merge(
        tmp_path / "phat",
        tmp_path / "hvsc",
        copy=True,
        choices=[("Cracked.sid", "Mega/Original.sid")],
    )
    # Der Nachschub haelt Original.sid unter seinem eigenen Namen.
    assert plan["copied"] == 2
    assert (tmp_path / "phat" / "Cracked.sid").read_bytes().endswith(b"real")
    assert (tmp_path / "phat" / "Original.sid").is_file()


def test_an_unknown_tune_without_candidates_stays(tmp_path):
    module = _module()
    _write(tmp_path / "hvsc" / "Commando.sid", b"tune")
    _write(tmp_path / "phat" / "Mystery.sid", b"other")
    plan = module.merge(tmp_path / "phat", tmp_path / "hvsc", copy=True)
    # Commando.sid fehlt und kommt als Nachschub; Mystery.sid bleibt, wie es ist.
    assert [entry["local_name"] for entry in plan["taken"]] == ["Commando.sid"]
    assert len(plan["choices"]) == 1
    assert plan["choices"][0]["candidates"] == []
    assert (tmp_path / "phat" / "Mystery.sid").read_bytes().endswith(b"other")


def test_replace_one_copies_one_file(tmp_path):
    module = _module()
    _write(tmp_path / "hvsc" / "Mega/Tune.sid", b"real")
    module.replace_one(tmp_path / "phat", tmp_path / "hvsc", "Mine.sid", "Mega/Tune.sid")
    assert (tmp_path / "phat" / "Mine.sid").read_bytes().endswith(b"real")
