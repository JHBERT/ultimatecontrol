"""Tests for the SIDFlow bundle reader and the station walk."""

from __future__ import annotations

import importlib.util
import json
import math
import struct
import sys
import types
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parents[1] / "custom_components" / "ultimatecontrol"


def _package() -> None:
    """Make the integration importable as a package without Home Assistant."""
    if "ultimatecontrol" in sys.modules:
        return
    module = types.ModuleType("ultimatecontrol")
    module.__path__ = [str(PACKAGE)]
    sys.modules["ultimatecontrol"] = module


def _load(name: str):
    """Load one module of the integration by its file path."""
    _package()
    full = f"ultimatecontrol.{name}"
    if full in sys.modules:
        return sys.modules[full]
    spec = importlib.util.spec_from_file_location(full, PACKAGE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[full] = module
    spec.loader.exec_module(module)
    return module


sidflow = _load("sidflow")
station = _load("station")


# ----------------------------------------------------------------------
# a tiny bundle, written the way SIDFlow writes it
# ----------------------------------------------------------------------
def _bundle(
    paths: list[str],
    tracks: list[tuple[int, int, list[int]]],
    codebooks: list[list[float]],
    weights: list[float] | None = None,
    centroids: int | None = None,
) -> tuple[bytes, dict]:
    """Build a one-epoch bundle plus its manifest."""
    dimensions = len(codebooks)
    centroids = centroids or len(codebooks[0])
    file_id_width = 2 if len(paths) <= 0xFFFF else 3
    song_width = 1 if all(song <= 0xFF for _f, song, _c in tracks) else 2

    header = bytearray(32)
    header[0:8] = b"SIDCORR\x00"
    struct.pack_into("<H", header, 8, 1)
    struct.pack_into("<H", header, 10, 32)
    struct.pack_into("<H", header, 12, dimensions)
    header[14] = file_id_width
    header[15] = song_width
    struct.pack_into("<H", header, 16, dimensions)
    struct.pack_into("<H", header, 18, centroids)
    struct.pack_into("<H", header, 20, 1)
    struct.pack_into("<I", header, 24, 32)
    struct.pack_into("<I", header, 28, 32)  # patched below

    book = bytearray(4)
    struct.pack_into("<H", book, 0, dimensions)
    struct.pack_into("<H", book, 2, centroids)
    for book_values in codebooks:
        for value in book_values:
            book += struct.pack("<f", value)

    cluster = bytearray(4)
    struct.pack_into("<H", cluster, 0, 1)
    struct.pack_into("<H", cluster, 2, dimensions)
    for _ in range(dimensions):
        cluster += struct.pack("<f", 0.0)

    dictionary = bytearray()
    for path in paths:
        raw = path.encode("utf-8")
        dictionary += struct.pack("<H", len(raw)) + raw

    row_bytes = file_id_width + song_width + 2 + dimensions
    table = bytearray()
    for file_id, song, codes in tracks:
        table += struct.pack("<H" if file_id_width == 2 else "<I", file_id)[:file_id_width]
        table += struct.pack("<B" if song_width == 1 else "<H", song)
        table += struct.pack("<H", 0)
        table += bytes(codes)

    epoch = bytearray(40)
    struct.pack_into("<I", epoch, 0, len(tracks))
    struct.pack_into("<I", epoch, 4, len(paths))
    struct.pack_into("<I", epoch, 8, len(dictionary))
    struct.pack_into("<I", epoch, 12, len(table))

    first_epoch = 32 + len(book) + len(cluster)
    struct.pack_into("<I", header, 28, first_epoch)

    index = bytearray(32)
    struct.pack_into("<Q", index, 0, first_epoch)
    struct.pack_into("<Q", index, 8, 40 + len(dictionary) + len(table))
    struct.pack_into("<I", index, 16, 0)
    struct.pack_into("<I", index, 20, len(tracks))
    struct.pack_into("<I", index, 24, len(paths))

    index_offset = first_epoch + 40 + len(dictionary) + len(table)
    footer = bytearray(40)
    struct.pack_into("<Q", footer, 0, index_offset)
    struct.pack_into("<Q", footer, 8, len(index))
    struct.pack_into("<I", footer, 16, 1)
    struct.pack_into("<I", footer, 20, len(paths))
    struct.pack_into("<I", footer, 24, len(tracks))

    payload = bytes(header) + bytes(book) + bytes(cluster) + bytes(epoch)
    payload += bytes(dictionary) + bytes(table) + bytes(index) + bytes(footer)

    manifest = {
        "schema_version": "sidcorr-lite-1",
        "corpus_version": "hvsc",
        "hvsc_version": "HVSC 85 + Update 85",
        "track_count": len(tracks),
        "file_count": len(paths),
        "vector_dimensions": dimensions,
        "similarity_metric": "weighted-cosine" if weights else "cosine",
        "pq_subspaces": dimensions,
        "pq_centroids_per_subspace": centroids,
        "cluster_count": 1,
        "file_checksums": {"bundle_sha256": "0" * 64},
    }
    if weights:
        manifest["vector_weights"] = list(weights)
    return payload, manifest


def _write(tmp_path: Path, payload: bytes, manifest: dict) -> Path:
    """Write the bundle and its manifest, returning the bundle path."""
    bundle = tmp_path / "lite.sidcorr"
    bundle.write_bytes(payload)
    (tmp_path / "lite.sidcorr.manifest.json").write_text(
        json.dumps(manifest), encoding="utf-8"
    )
    return bundle


def _simple() -> tuple[bytes, dict]:
    """Three tunes on two axes, one of them a clear neighbour of the seed."""
    codebooks = [[0.0, 1.0], [0.0, 1.0]]
    paths = ["A/seed.sid", "A/close.sid", "A/far.sid"]
    tracks = [(0, 1, [1, 1]), (1, 1, [1, 1]), (2, 1, [0, 1])]
    return _bundle(paths, tracks, codebooks, weights=[1.0, 1.0])


# ----------------------------------------------------------------------
# header, footer, index
# ----------------------------------------------------------------------
def test_the_header_is_read_the_way_the_generator_writes_it():
    payload, manifest = _simple()
    header = sidflow.parse_header(payload)
    assert header.format_version == 1
    assert header.vector_dimensions == 2
    assert header.pq_centroids == 2
    assert header.file_id_width == 2
    assert header.song_index_width == 1
    assert header.codebook_offset == 32


def test_a_file_that_is_not_a_bundle_is_refused():
    with pytest.raises(sidflow.SidFlowError):
        sidflow.parse_header(b"PK\x03\x04" + b"\x00" * 40)


def test_a_wrong_version_is_refused():
    payload, _manifest = _simple()
    broken = bytearray(payload)
    struct.pack_into("<H", broken, 8, 2)
    with pytest.raises(sidflow.SidFlowError):
        sidflow.parse_header(bytes(broken))


def test_the_footer_names_the_index_and_the_counts():
    payload, manifest = _simple()
    offset, length, epochs, files, tracks = sidflow.parse_footer(payload)
    assert epochs == 1
    assert files == 3
    assert tracks == 3
    assert length == 32
    assert offset + length == len(payload) - 40


def test_the_index_keeps_the_file_count_where_the_generator_writes_it():
    payload, _manifest = _simple()
    offset, length, count, _files, _tracks = sidflow.parse_footer(payload)
    entries = sidflow.parse_index(payload, offset, length, count)
    assert len(entries) == 1
    assert entries[0].track_count == 3
    assert entries[0].file_count == 3


# ----------------------------------------------------------------------
# parsing a whole bundle
# ----------------------------------------------------------------------
def test_a_bundle_yields_one_track_per_row():
    payload, manifest = _simple()
    index = sidflow.parse_bundle(payload, sidflow.Manifest.from_dict(manifest))
    assert [track.path for track in index.tracks] == [
        "A/seed.sid",
        "A/close.sid",
        "A/far.sid",
    ]
    assert [track.song_index for track in index.tracks] == [1, 1, 1]
    assert index.header.vector_dimensions == 2


def test_the_manifest_carries_the_metric_and_the_release():
    payload, manifest = _simple()
    index = sidflow.parse_bundle(payload, sidflow.Manifest.from_dict(manifest))
    assert index.manifest.similarity_metric == "weighted-cosine"
    assert index.manifest.hvsc_version == "HVSC 85 + Update 85"


def test_a_manifest_that_disagrees_about_the_width_is_refused():
    payload, manifest = _simple()
    manifest["vector_dimensions"] = 58
    with pytest.raises(sidflow.SidFlowError, match="vector width"):
        sidflow.parse_bundle(payload, sidflow.Manifest.from_dict(manifest))


def test_a_truncated_track_table_is_refused():
    payload, manifest = _simple()
    broken = payload[: 32 + 4 + 16 + 16 + 40 + 34 + 3]
    with pytest.raises(sidflow.SidFlowError):
        sidflow.parse_bundle(broken, sidflow.Manifest.from_dict(manifest))


def test_a_track_pointing_at_an_unknown_file_is_refused():
    codebooks = [[0.0, 1.0], [0.0, 1.0]]
    payload, manifest = _bundle(["A/only.sid"], [(5, 1, [1, 1])], codebooks)
    with pytest.raises(sidflow.SidFlowError, match="unknown file"):
        sidflow.parse_bundle(payload, sidflow.Manifest.from_dict(manifest))


# ----------------------------------------------------------------------
# similarity
# ----------------------------------------------------------------------
def test_the_seed_itself_scores_one_and_its_neighbour_follows():
    payload, manifest = _simple()
    index = sidflow.parse_bundle(payload, sidflow.Manifest.from_dict(manifest))
    found = index.similar([("A/seed.sid", 1)], limit=3)
    assert found[0][0] == "A/seed.sid"
    assert found[0][2] == pytest.approx(1.0)
    assert found[1][0] == "A/close.sid"
    assert found[1][2] == pytest.approx(1.0)
    assert found[2][0] == "A/far.sid"


def test_only_candidates_are_answered():
    payload, manifest = _simple()
    index = sidflow.parse_bundle(payload, sidflow.Manifest.from_dict(manifest))
    found = index.similar(
        [("A/seed.sid", 1)], limit=5, candidates={"A/seed.sid", "A/far.sid"}
    )
    assert [path for path, _song, _score in found] == ["A/seed.sid", "A/far.sid"]


def test_a_seed_can_be_left_out():
    payload, manifest = _simple()
    index = sidflow.parse_bundle(payload, sidflow.Manifest.from_dict(manifest))
    found = index.similar([("A/seed.sid", 1)], limit=5, exclude={"A/seed.sid"})
    assert [path for path, _song, _score in found] == ["A/close.sid", "A/far.sid"]


def test_an_unknown_seed_answers_nothing():
    payload, manifest = _simple()
    index = sidflow.parse_bundle(payload, sidflow.Manifest.from_dict(manifest))
    assert index.similar([("Nope/missing.sid", None)], limit=5) == []


def test_the_weights_of_the_manifest_change_the_order():
    codebooks = [[1.0, 0.5], [1.0, 0.5]]
    paths = ["A/seed.sid", "A/first.sid", "A/second.sid"]
    tracks = [(0, 1, [0, 0]), (1, 1, [1, 0]), (2, 1, [0, 1])]
    flat, flat_manifest = _bundle(paths, tracks, codebooks)
    weighted, weighted_manifest = _bundle(
        paths, tracks, codebooks, weights=[1.0, 0.1]
    )
    plain = sidflow.parse_bundle(flat, sidflow.Manifest.from_dict(flat_manifest))
    scaled = sidflow.parse_bundle(
        weighted, sidflow.Manifest.from_dict(weighted_manifest)
    )
    assert [p for p, _s, _c in plain.similar([("A/seed.sid", 1)], limit=3)] == [
        "A/seed.sid",
        "A/first.sid",
        "A/second.sid",
    ]
    assert [p for p, _s, _c in scaled.similar([("A/seed.sid", 1)], limit=3)] == [
        "A/seed.sid",
        "A/second.sid",
        "A/first.sid",
    ]


def test_a_manifest_without_weights_falls_back_to_plain_cosine():
    payload, manifest = _simple()
    manifest.pop("similarity_metric")
    manifest.pop("vector_weights", None)
    index = sidflow.parse_bundle(payload, sidflow.Manifest.from_dict(manifest))
    assert index._weights == [1.0, 1.0]


def test_a_manifest_with_the_wrong_number_of_weights_falls_back():
    payload, manifest = _simple()
    manifest["vector_weights"] = [1.0, 1.0, 1.0]
    index = sidflow.parse_bundle(payload, sidflow.Manifest.from_dict(manifest))
    assert index._weights == [1.0, 1.0]


def test_a_sub_tune_is_found_by_its_number():
    codebooks = [[0.0, 1.0], [0.0, 1.0]]
    payload, manifest = _bundle(
        ["A/multi.sid"], [(0, 1, [0, 1]), (0, 2, [1, 1])], codebooks
    )
    index = sidflow.parse_bundle(payload, sidflow.Manifest.from_dict(manifest))
    assert index.positions("A/multi.sid") == [0, 1]
    assert index.positions("A/multi.sid", 2) == [1]
    assert index.positions("A/multi.sid", 9) == []


# ----------------------------------------------------------------------
# files on disk
# ----------------------------------------------------------------------
def test_a_bundle_is_read_from_disk_with_its_manifest(tmp_path):
    payload, manifest = _simple()
    bundle = _write(tmp_path, payload, manifest)
    index = sidflow.load_bundle(bundle)
    assert len(index.tracks) == 3


def test_a_gzipped_bundle_is_unpacked(tmp_path):
    import gzip

    payload, manifest = _simple()
    bundle = tmp_path / "lite.sidcorr"
    bundle.write_bytes(gzip.compress(payload))
    (tmp_path / "lite.sidcorr.manifest.json").write_text(
        json.dumps(manifest), encoding="utf-8"
    )
    assert len(sidflow.load_bundle(bundle).tracks) == 3


def test_a_missing_manifest_is_reported(tmp_path):
    payload, _manifest = _simple()
    bundle = tmp_path / "lite.sidcorr"
    bundle.write_bytes(payload)
    with pytest.raises(sidflow.SidFlowError):
        sidflow.load_bundle(bundle)


def test_a_manifest_that_is_not_json_is_reported(tmp_path):
    payload, _manifest = _simple()
    bundle = tmp_path / "lite.sidcorr"
    bundle.write_bytes(payload)
    (tmp_path / "lite.sidcorr.manifest.json").write_text("nope", encoding="utf-8")
    with pytest.raises(sidflow.SidFlowError, match="not valid JSON"):
        sidflow.load_bundle(bundle)


def test_the_bundle_is_found_in_a_folder(tmp_path):
    payload, manifest = _simple()
    _write(tmp_path, payload, manifest)
    bundle, manifest_path = sidflow.bundle_paths(tmp_path)
    assert bundle is not None and bundle.name == "lite.sidcorr"
    assert manifest_path is not None and manifest_path.is_file()


def test_an_empty_folder_holds_no_bundle(tmp_path):
    assert sidflow.bundle_paths(tmp_path) == (None, None)
    assert sidflow.bundle_paths(tmp_path / "missing") == (None, None)


# ----------------------------------------------------------------------
# the station walk
# ----------------------------------------------------------------------
def _index():
    payload, manifest = _simple()
    return sidflow.parse_bundle(payload, sidflow.Manifest.from_dict(manifest))


def test_the_walk_starts_at_the_seed_and_keeps_going():
    found = station.walk(
        _index(),
        [station.StationSeed("A/seed.sid", 1)],
        ["A/seed.sid", "A/close.sid", "A/far.sid"],
        limit=3,
    )
    assert [path for path, _song, _score in found] == [
        "A/seed.sid",
        "A/close.sid",
        "A/far.sid",
    ]


def test_the_walk_never_repeats_a_tune():
    found = station.walk(
        _index(),
        [station.StationSeed("A/seed.sid", 1)],
        ["A/seed.sid", "A/close.sid", "A/far.sid"],
        limit=10,
    )
    assert len({path for path, _song, _score in found}) == len(found)


def test_the_walk_stops_when_the_library_holds_nothing():
    assert station.walk(_index(), [station.StationSeed("A/seed.sid", 1)], [], limit=5) == []


def test_the_walk_skips_a_seed_the_library_does_not_hold():
    found = station.walk(
        _index(),
        [station.StationSeed("Nope/missing.sid", 1)],
        ["A/seed.sid"],
        limit=5,
    )
    assert found == []


def test_a_leading_slash_is_ignored():
    found = station.walk(
        _index(),
        [station.StationSeed("/A/seed.sid", 1)],
        ["A/seed.sid"],
        limit=2,
    )
    assert found[0][0] == "A/seed.sid"


# ----------------------------------------------------------------------
# the station folder
# ----------------------------------------------------------------------
def test_the_station_lives_in_its_own_folder(tmp_path):
    assert station.station_dir(tmp_path) == tmp_path / "sidflow"


def test_the_status_says_that_nothing_is_installed(tmp_path):
    cache = station.StationCache()
    status = cache.status(tmp_path)
    assert status["installed"] is False
    assert status["tracks"] == 0
    assert status["loaded"] is False


def test_the_status_reads_the_manifest(tmp_path):
    payload, manifest = _simple()
    folder = tmp_path / "sidflow"
    folder.mkdir()
    _write(folder, payload, manifest)
    status = station.StationCache().status(tmp_path)
    assert status["installed"] is True
    assert status["tracks"] == 3
    assert status["files"] == 3
    assert status["hvsc"] == "HVSC 85 + Update 85"
    assert status["metric"] == "weighted-cosine"


def test_the_cache_parses_once(tmp_path):
    payload, manifest = _simple()
    folder = tmp_path / "sidflow"
    folder.mkdir()
    _write(folder, payload, manifest)
    cache = station.StationCache()

    import asyncio

    first = asyncio.run(cache.index(tmp_path))
    second = asyncio.run(cache.index(tmp_path))
    assert first is second
    cache.clear()
    third = asyncio.run(cache.index(tmp_path))
    assert third is not first


def test_a_missing_bundle_is_reported_by_the_cache(tmp_path):
    import asyncio

    with pytest.raises(station.StationError, match="No SIDFlow bundle"):
        asyncio.run(station.StationCache().index(tmp_path))


# ----------------------------------------------------------------------
# the HVSC root folder
# ----------------------------------------------------------------------
def test_the_hvsc_root_is_cut_off_a_library_path():
    assert station.bundle_key("SID/C64Music/DEMOS/0-9/x.sid") == "DEMOS/0-9/x.sid"
    assert station.bundle_key("/C64Music/MUSICIANS/H/Hubbard_Rob/Commando.sid") == (
        "MUSICIANS/H/Hubbard_Rob/Commando.sid"
    )
    assert station.bundle_key("DEMOS/0-9/x.sid") == "DEMOS/0-9/x.sid"


def test_a_path_without_the_root_is_left_alone():
    assert station.bundle_key("/sids/x.sid") == "sids/x.sid"
    assert station.bundle_key("x.sid") == "x.sid"


def test_the_root_is_found_however_deep_it_sits(tmp_path):
    root = tmp_path / "SID" / "C64Music"
    (root / "DEMOS").mkdir(parents=True)
    assert station.hvsc_root(tmp_path) == root
    assert station.hvsc_root(tmp_path / "SID") == root
    assert station.hvsc_root(tmp_path / "nope") is None


class _Lib:
    """A library that only knows its folders."""

    def __init__(self, base):
        self.library_dir = base / "DATA"
        self.favorites_dir = base / "favorites"


def test_the_library_is_mapped_onto_the_bundles_paths(tmp_path):
    base = _Lib(tmp_path)
    tune = base.library_dir / "SID" / "C64Music" / "DEMOS" / "0-9" / "x.sid"
    tune.parent.mkdir(parents=True)
    tune.write_bytes(b"PSID")
    other = base.library_dir / "loose.sid"
    other.write_bytes(b"PSID")
    mapping = station.library_map(base)
    assert mapping["DEMOS/0-9/x.sid"] == "SID/C64Music/DEMOS/0-9/x.sid"
    assert mapping["loose.sid"] == "loose.sid"


def test_a_seed_inside_the_hvsc_root_finds_its_neighbours(tmp_path):
    base = _Lib(tmp_path)
    for name in ("seed", "close", "far"):
        folder = base.library_dir / "SID" / "C64Music" / "A"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{name}.sid").write_bytes(b"PSID")
    mapping = station.library_map(base)
    found = station.walk(
        _index(),
        [station.StationSeed("SID/C64Music/A/seed.sid", 1)],
        mapping,
        limit=3,
    )
    assert [mapping[path] for path, _song, _score in found] == [
        "SID/C64Music/A/seed.sid",
        "SID/C64Music/A/close.sid",
        "SID/C64Music/A/far.sid",
    ]
