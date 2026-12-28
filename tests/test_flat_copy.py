"""The flat favourites copy: one folder, no sub folders, unique names."""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "custom_components" / "ultimatecontrol"


def _library():
    package = types.ModuleType("ultimatecontrol")
    package.__path__ = [str(BASE)]
    sys.modules["ultimatecontrol"] = package
    sl = types.ModuleType("ultimatecontrol.songlengths")

    class SongLengthsDatabase:  # the library only holds it
        pass

    sl.SongLengthsDatabase = SongLengthsDatabase
    sl.SongLengths = SongLengthsDatabase
    sl.count_subtunes = lambda data: 1
    sl.sid_md5 = lambda data: ""
    sl.start_song = lambda data: 1
    sys.modules["ultimatecontrol.songlengths"] = sl
    spec = importlib.util.spec_from_file_location(
        "ultimatecontrol.library", BASE / "library.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["ultimatecontrol.library"] = module
    spec.loader.exec_module(module)
    return module.SidLibrary(Path("."), None)


def _sid(path: Path, musician: bytes = b"Martin Galway") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    header = bytearray(124)
    header[0x25:0x25 + len(musician)] = musician
    path.write_bytes(bytes(header) + b"payload")
    return path


def _base(tmp_path):
    lib = _library()
    lib.base_dir = tmp_path
    lib.library_dir = tmp_path / "DATA"
    lib.favorites_dir = tmp_path / "favorites"
    return lib


def test_a_first_copy_keeps_its_name(tmp_path):
    lib = _base(tmp_path)
    _sid(tmp_path / "DATA" / "A" / "X.sid")
    target = lib.flat_copy("A/X.sid", "flat")
    assert target == tmp_path / "DATA" / "flat" / "X.sid"


def test_a_second_copy_carries_the_musician(tmp_path):
    lib = _base(tmp_path)
    _sid(tmp_path / "DATA" / "A" / "X.sid", b"Galway")
    _sid(tmp_path / "DATA" / "B" / "X.sid", b"Hubbard")
    lib.flat_copy("A/X.sid", "flat")
    target = lib.flat_copy("B/X.sid", "flat")
    assert target.name == "Hubbard - X.sid"


def test_a_third_copy_counts_on(tmp_path):
    lib = _base(tmp_path)
    _sid(tmp_path / "DATA" / "A" / "X.sid", b"Galway")
    _sid(tmp_path / "DATA" / "B" / "X.sid", b"Hubbard")
    _sid(tmp_path / "DATA" / "C" / "X.sid", b"Silvia")
    lib.flat_copy("A/X.sid", "flat")
    lib.flat_copy("B/X.sid", "flat")
    target = lib.flat_copy("C/X.sid", "flat")
    # Jeder Musician ist einzigartig - der Zaehler faengt erst an, wenn auch
    # "Musician - X.sid" schon vergeben ist.
    assert target.name == "Silvia - X.sid"


def test_a_musicless_header_uses_the_folder(tmp_path):
    lib = _base(tmp_path)
    _sid(tmp_path / "DATA" / "HVSC" / "Galway" / "X.sid", b"")
    _sid(tmp_path / "DATA" / "OTHER" / "X.sid", b"")
    lib.flat_copy("HVSC/Galway/X.sid", "flat")
    target = lib.flat_copy("OTHER/X.sid", "flat")
    assert target.name == "OTHER - X.sid"


def test_the_musician_is_cleaned_for_a_file_name(tmp_path):
    lib = _base(tmp_path)
    _sid(tmp_path / "DATA" / "A" / "X.sid", b"Weird/Name")
    _sid(tmp_path / "DATA" / "B" / "X.sid", b"Weird/Name2")
    lib.flat_copy("A/X.sid", "flat")
    target = lib.flat_copy("B/X.sid", "flat")
    assert "/" not in target.name
