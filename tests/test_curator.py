"""The curator check: a selection against the HVSC, as curator.zsh does it."""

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


def _sid(payload: bytes, header: bytes = b"H") -> bytes:
    """A fake SID: 124 header bytes, then the payload that is hashed."""
    return header.ljust(124, b"\x00") + payload


def _write(path: Path, payload: bytes, header: bytes = b"H") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(_sid(payload, header))
    return path


def test_the_header_is_not_part_of_the_hash():
    module = _module()
    assert module.sid_hash(_sid(b"abc", b"one")) == module.sid_hash(_sid(b"abc", b"two"))
    assert module.sid_hash(_sid(b"abc")) != module.sid_hash(_sid(b"abd"))


def test_the_hash_starts_at_byte_125():
    module = _module()
    assert module.HEADER_BYTES == 124
    assert module.sid_hash(b"x" * 124 + b"payload") == module.sid_hash(b"y" * 124 + b"payload")


def test_a_matching_file_is_a_perfect_match(tmp_path):
    module = _module()
    _write(tmp_path / "hvsc" / "MUSICIANS" / "H" / "Hubbard_Rob" / "Commando.sid", b"tune")
    _write(tmp_path / "phat" / "Commando.sid", b"tune")
    result = module.scan(tmp_path / "phat", tmp_path / "hvsc")
    assert [entry.status for entry in result.entries] == [module.PERFECT]
    assert result.entries[0].hvsc_path == "MUSICIANS/H/Hubbard_Rob/Commando.sid"


def test_a_changed_payload_is_an_update(tmp_path):
    module = _module()
    _write(tmp_path / "hvsc" / "Commando.sid", b"new")
    _write(tmp_path / "phat" / "Commando.sid", b"old")
    result = module.scan(tmp_path / "phat", tmp_path / "hvsc")
    assert [entry.status for entry in result.entries] == [module.UPDATE]


def test_a_duplicate_is_resolved_by_hash(tmp_path):
    module = _module()
    _write(tmp_path / "hvsc" / "A" / "Commando.sid", b"one")
    _write(tmp_path / "hvsc" / "B" / "Commando.sid", b"two")
    _write(tmp_path / "phat" / "Commando.sid", b"two")
    result = module.scan(tmp_path / "phat", tmp_path / "hvsc")
    assert [entry.status for entry in result.entries] == [module.VERIFIED]
    assert result.entries[0].hvsc_path == "B/Commando.sid"


def test_duplicates_without_a_hash_match_are_ambiguous(tmp_path):
    module = _module()
    _write(tmp_path / "hvsc" / "A" / "Commando.sid", b"one")
    _write(tmp_path / "hvsc" / "B" / "Commando.sid", b"two")
    _write(tmp_path / "phat" / "Commando.sid", b"three")
    result = module.scan(tmp_path / "phat", tmp_path / "hvsc")
    assert [entry.status for entry in result.entries] == [module.AMBIGUOUS, module.AMBIGUOUS]


def test_a_tune_first_name_is_peeled_back(tmp_path):
    module = _module()
    _write(tmp_path / "hvsc" / "Zoolook.sid", b"tune")
    _write(tmp_path / "phat" / "Zoolook_-_AMJ.sid", b"tune")
    result = module.scan(tmp_path / "phat", tmp_path / "hvsc")
    assert [entry.status for entry in result.entries] == [module.VERIFIED]
    assert result.entries[0].hvsc_name == "Zoolook.sid"


def test_something_hvsc_does_not_have_is_unknown(tmp_path):
    module = _module()
    _write(tmp_path / "hvsc" / "Commando.sid", b"tune")
    _write(tmp_path / "phat" / "Mystery.sid", b"other")
    result = module.scan(tmp_path / "phat", tmp_path / "hvsc")
    entry = result.entries[0]
    assert entry.status == module.UNKNOWN
    assert (entry.hvsc_name, entry.hvsc_hash, entry.hvsc_path) == ("N/A", "N/A", "N/A")


def test_the_summary_counts_every_status(tmp_path):
    module = _module()
    _write(tmp_path / "hvsc" / "A.sid", b"same")
    _write(tmp_path / "hvsc" / "B.sid", b"new")
    _write(tmp_path / "phat" / "A.sid", b"same")
    _write(tmp_path / "phat" / "B.sid", b"old")
    _write(tmp_path / "phat" / "C.sid", b"gone")
    result = module.scan(tmp_path / "phat", tmp_path / "hvsc")
    counts = result.counts()
    assert counts[module.PERFECT] == 1
    assert counts[module.UPDATE] == 1
    assert counts[module.UNKNOWN] == 1
    assert counts[module.VERIFIED] == 0
    assert result.as_dict()["problem_count"] == 2


def test_the_manifest_round_trips(tmp_path):
    module = _module()
    _write(tmp_path / "hvsc" / "A.sid", b"same")
    _write(tmp_path / "phat" / "A.sid", b"same")
    result = module.scan(tmp_path / "phat", tmp_path / "hvsc")
    target = module.write_csv(result.entries, tmp_path / "out" / module.CSV_NAME)
    assert target.name == "map_dat_sid.csv"
    line = target.read_text(encoding="utf-8").strip()
    assert line.split("|")[0] == module.PERFECT
    assert len(line.split("|")) == 6
    back = module.read_csv(target)
    assert [entry.as_dict() for entry in back] == [entry.as_dict() for entry in result.entries]


def test_a_missing_folder_says_so(tmp_path):
    module = _module()
    try:
        module.scan(tmp_path / "nope", tmp_path / "hvsc")
    except module.CuratorError as err:
        assert "nicht gefunden" in str(err)
    else:
        raise AssertionError("kein Fehler")


def test_the_scan_reports_progress(tmp_path):
    module = _module()
    _write(tmp_path / "hvsc" / "A.sid", b"same")
    _write(tmp_path / "phat" / "A.sid", b"same")
    _write(tmp_path / "phat" / "B.sid", b"other")
    seen: list[tuple[int, int]] = []
    module.scan(tmp_path / "phat", tmp_path / "hvsc", progress=lambda i, n: seen.append((i, n)))
    assert seen == [(1, 2), (2, 2)]


def test_a_given_index_is_reused(tmp_path):
    module = _module()
    _write(tmp_path / "hvsc" / "A.sid", b"same")
    _write(tmp_path / "phat" / "A.sid", b"same")
    index = module.build_index(tmp_path / "hvsc")
    result = module.scan(tmp_path / "phat", tmp_path / "hvsc", index=index)
    assert result.hvsc_files == 1
    assert [entry.status for entry in result.entries] == [module.PERFECT]
