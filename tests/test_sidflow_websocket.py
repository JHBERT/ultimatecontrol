"""The similar-tunes command must find the library's SIDs.

The SIDFlow bundle keeps its paths relative to the HVSC root folder
(``DEMOS/0-9/x.sid``), the library keeps them relative to DATA
(``SID/C64Music/DEMOS/0-9/x.sid``). Comparing the two directly left no
candidate at all, so every search answered "no similar tunes". This test drives
the handler over a library laid out that way and expects hits.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import struct
import sys
import types
from pathlib import Path

_PKG = Path(__file__).parents[1] / "custom_components" / "ultimatecontrol"


class FakeConnection:
    def __init__(self):
        self.result = None
        self.error = None

    def send_result(self, msg_id, result):
        self.result = result

    def send_error(self, msg_id, code, message):
        self.error = (code, message)


def _module():
    hass_mod = types.ModuleType("homeassistant.core")
    hass_mod.HomeAssistant = object
    hass_mod.callback = lambda f: f

    vol = types.ModuleType("voluptuous")

    def _identity(*args, **kwargs):
        return args[0] if args else None

    for name in ("Required", "Optional", "In", "All", "Coerce", "Range"):
        setattr(vol, name, _identity)
    vol.Schema = object

    ws_mod = types.ModuleType("homeassistant.components.websocket_api")
    ws_mod.websocket_command = lambda *a, **k: (lambda f: f)
    ws_mod.async_response = lambda f: f
    ws_mod.async_register_command = lambda *a, **k: None
    ws_mod.ActiveConnection = object
    ws_mod.ConnectionError = type("ConnectionError", (Exception,), {})

    components = types.ModuleType("homeassistant.components")
    components.__path__ = []
    http_mod = types.ModuleType("homeassistant.components.http")
    http_mod.HomeAssistantView = object
    aiohttp_client = types.ModuleType("homeassistant.helpers.aiohttp_client")
    aiohttp_client.async_get_clientsession = lambda hass: None
    helpers = types.ModuleType("homeassistant.helpers")
    helpers.__path__ = []
    ha_root = types.ModuleType("homeassistant")
    ha_root.__path__ = []
    config_entries = types.ModuleType("homeassistant.config_entries")
    config_entries.ConfigEntry = object

    const = types.ModuleType("ultimatecontrol.const")
    const.DOMAIN = "ultimatecontrol"
    const.CONF_HOST = "host"
    const.CONF_PASSWORD = "password"
    const.CONF_PORT = "port"
    const.CONF_DEVICE_TYPE = "device_type"
    const.CONF_FAVORITES_FOLDER = "favorites_folder"
    const.CONF_FAVORITES_COPY = "favorites_copy"
    const.DEFAULT_PORT = 80

    api = types.ModuleType("ultimatecontrol.api")
    api.UltimateApi = object
    api.UltimateApiError = type("UltimateApiError", (Exception,), {})
    api.UltimateConnectionError = type("UltimateConnectionError", (Exception,), {})

    library = types.ModuleType("ultimatecontrol.library")
    library.SidLibrary = object
    library.SidLibraryError = type("SidLibraryError", (Exception,), {})

    runtime_mod = types.ModuleType("ultimatecontrol.runtime_data")
    runtime_mod.UltimateControlRuntimeData = object

    pkg = types.ModuleType("ultimatecontrol")
    pkg.__path__ = [str(_PKG)]

    for name, module in {
        "homeassistant": ha_root,
        "homeassistant.config_entries": config_entries,
        "homeassistant.core": hass_mod,
        "homeassistant.components": components,
        "homeassistant.components.http": http_mod,
        "homeassistant.helpers": helpers,
        "homeassistant.helpers.aiohttp_client": aiohttp_client,
        "homeassistant.components.websocket_api": ws_mod,
        "voluptuous": vol,
        "ultimatecontrol": pkg,
        "ultimatecontrol.const": const,
        "ultimatecontrol.api": api,
        "ultimatecontrol.library": library,
        "ultimatecontrol.runtime_data": runtime_mod,
    }.items():
        sys.modules[name] = module

    spec = importlib.util.spec_from_file_location(
        "ultimatecontrol.websocket_api", _PKG / "websocket_api.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["ultimatecontrol.websocket_api"] = module
    spec.loader.exec_module(module)
    return module


class FakeEntry:
    domain = "ultimatecontrol"
    runtime_data = None


class FakeHass:
    def __init__(self, runtime):
        self.runtime = runtime
        self.config_entries = self

    def async_get_entry(self, entry_id):
        entry = FakeEntry()
        entry.runtime_data = self.runtime
        return entry

    async def async_add_executor_job(self, func, *args):
        return func(*args)


class _Lib:
    """A library with the HVSC inside its DATA folder."""

    def __init__(self, base):
        self.library_dir = base / "DATA"
        self.favorites_dir = base / "favorites"

    def inspect(self, path):
        raise AssertionError("not used here")


class _Runtime:
    def __init__(self, base):
        self.media_path = base
        self.songlengths = None
        self.library = _Lib(base)
        self.station = None


def _bundle(tmp_path):
    """A tiny bundle whose paths are relative to the HVSC root."""
    payload, manifest = _simple()
    folder = tmp_path / "sidflow"
    folder.mkdir(parents=True, exist_ok=True)
    bundle = folder / "lite.sidcorr"
    bundle.write_bytes(payload)
    (folder / "lite.sidcorr.manifest.json").write_text(
        json.dumps(manifest), encoding="utf-8"
    )
    return bundle


def _build(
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


def _simple() -> tuple[bytes, dict]:
    """Three tunes on two axes, one of them a clear neighbour of the seed."""
    codebooks = [[0.0, 1.0], [0.0, 1.0]]
    paths = ["A/seed.sid", "A/close.sid", "A/far.sid"]
    tracks = [(0, 1, [1, 1]), (1, 1, [1, 1]), (2, 1, [0, 1])]
    return _build(paths, tracks, codebooks, weights=[1.0, 1.0])


def test_a_sid_inside_the_hvsc_root_finds_its_neighbours(tmp_path):
    module = _module()
    runtime = _Runtime(tmp_path)
    bundle = _bundle(tmp_path)
    runtime.station = module.station_for(runtime)
    seed = "SID/C64Music/A/seed.sid"
    for name in ("seed", "close", "far"):
        folder = runtime.library.library_dir / "SID" / "C64Music" / "A"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{name}.sid").write_bytes(b"PSID")
    connection = FakeConnection()
    asyncio.run(
        module.ws_sidflow_similar(
            FakeHass(runtime),
            connection,
            {"id": 1, "entry_id": "E1", "path": seed, "song": 1, "source": "library", "limit": 10},
        )
    )
    assert connection.error is None, connection.error
    assert connection.result["count"] == 2
    names = [track["path"] for track in connection.result["tracks"]]
    assert names == ["SID/C64Music/A/close.sid", "SID/C64Music/A/far.sid"]
    assert bundle.is_file()


def test_a_library_without_the_hvsc_root_still_matches(tmp_path):
    module = _module()
    runtime = _Runtime(tmp_path)
    _bundle(tmp_path)
    runtime.station = module.station_for(runtime)
    folder = runtime.library.library_dir / "A"
    folder.mkdir(parents=True)
    for name in ("seed", "close"):
        (folder / f"{name}.sid").write_bytes(b"PSID")
    connection = FakeConnection()
    asyncio.run(
        module.ws_sidflow_similar(
            FakeHass(runtime),
            connection,
            {"id": 1, "entry_id": "E1", "path": "A/seed.sid", "song": 1, "source": "library", "limit": 10},
        )
    )
    assert connection.error is None, connection.error
    assert [track["path"] for track in connection.result["tracks"]] == ["A/close.sid"]
