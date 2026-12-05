"""A never-ending station of similar tunes, built from SIDFlow's analysis.

SIDFlow publishes a similarity bundle for the whole HVSC: every sub-tune as a
58-dimensional vector. Two tunes that sound alike sit close together, so a
station can simply walk from one tune to its nearest neighbours and on from
there.

This module holds the parts that are not the binary format itself:

* where the bundle lives and how it is downloaded,
* turning a seed into an ordered list of queue items, expanding through
  neighbours so the station does not stop after one hop,
* a small cache so the 8 MB bundle is parsed once, not per request.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Sequence

from .sidflow import (
    SimilarityIndex,
    SidFlowError,
    bundle_paths,
    load_bundle,
)

_LOGGER = logging.getLogger(__name__)

# Folder under ``<config>/ultimatecontrol`` that holds the bundle.
STATION_DIR = "sidflow"

# The published lite bundle: 8 MB, 87 868 tracks, 61 157 files.
BUNDLE_URL = (
    "https://github.com/chrisgleissner/sidflow-data/releases/download/1.0.0/"
    "sidcorr-hvsc-full-sidcorr-lite-1.sidcorr"
)
MANIFEST_URL = (
    "https://github.com/chrisgleissner/sidflow-data/releases/download/1.0.0/"
    "sidcorr-hvsc-full-sidcorr-lite-1.manifest.json"
)

DOWNLOAD_TIMEOUT = 300
MAX_DOWNLOAD_BYTES = 64 * 1024 * 1024

# The HVSC's root folder is always called C64Music. The bundle keeps its paths
# relative to it (DEMOS/0-9/x.sid) while the library keeps them relative to DATA
# (SID/C64Music/DEMOS/0-9/x.sid). Without that conversion no search finds a hit.
HVSC_ROOT = "C64Music"

# How many neighbours are asked for per hop, and how deep the walk goes.
HOP_NEIGHBOURS = 12
MAX_HOPS = 60


class StationError(Exception):
    """A station cannot be built."""


@dataclass(slots=True)
class StationSeed:
    """One tune the station starts from."""

    path: str
    song: int | None = None


def station_dir(base_dir: Path) -> Path:
    """Return the folder that holds the SIDFlow bundle."""
    return base_dir / STATION_DIR


def station_bundle(base_dir: Path) -> tuple[Path | None, Path | None]:
    """Return the bundle and its manifest, or ``(None, None)``."""
    return bundle_paths(station_dir(base_dir))


class StationCache:
    """Keep one parsed bundle in memory, reloaded when the file changes."""

    def __init__(self) -> None:
        """Start empty."""
        self._index: SimilarityIndex | None = None
        self._stamp: tuple[str, int] | None = None
        self._lock = asyncio.Lock()

    def clear(self) -> None:
        """Forget the parsed bundle."""
        self._index = None
        self._stamp = None

    def status(self, base_dir: Path) -> dict[str, Any]:
        """Describe what is on disk, without parsing it."""
        bundle, manifest = station_bundle(base_dir)
        if bundle is None:
            return {
                "installed": False,
                "folder": station_dir(base_dir).as_posix(),
                "bundle": None,
                "bytes": 0,
                "tracks": 0,
                "files": 0,
                "hvsc": "",
                "metric": "",
                "loaded": self._index is not None,
            }
        from .sidflow import load_manifest

        info = load_manifest(manifest) if manifest else None
        return {
            "installed": True,
            "folder": station_dir(base_dir).as_posix(),
            "bundle": bundle.name,
            "bytes": bundle.stat().st_size,
            "tracks": info.track_count if info else 0,
            "files": info.file_count if info else 0,
            "hvsc": info.hvsc_version if info else "",
            "metric": info.similarity_metric if info else "",
            "loaded": self._index is not None,
        }

    async def index(self, base_dir: Path) -> SimilarityIndex:
        """Return the parsed bundle, parsing it on first use."""
        bundle, manifest = station_bundle(base_dir)
        if bundle is None or manifest is None:
            raise StationError(
                "No SIDFlow bundle installed. Download it in the card first."
            )
        stamp = (bundle.as_posix(), bundle.stat().st_mtime_ns)
        if self._index is not None and self._stamp == stamp:
            return self._index
        async with self._lock:
            if self._index is not None and self._stamp == stamp:
                return self._index
            index = await asyncio.get_running_loop().run_in_executor(
                None, load_bundle, bundle, manifest
            )
            self._index = index
            self._stamp = stamp
            _LOGGER.info(
                "SIDFlow bundle loaded: %s tracks, %s dimensions, %s",
                len(index.tracks),
                index.header.vector_dimensions,
                index.manifest.hvsc_version or "unknown release",
            )
            return index


def _relative(path: str) -> str:
    """Normalise a bundle path to the library's relative form."""
    return path.lstrip("/")


def bundle_key(path: str) -> str:
    """The bundle's own form of a library path.

    Everything up to and including the HVSC root folder is dropped, so
    ``SID/C64Music/DEMOS/0-9/x.sid`` becomes ``DEMOS/0-9/x.sid``. A path
    without that folder is returned unchanged.
    """
    clean = path.replace("\\", "/").lstrip("/")
    marker = HVSC_ROOT.lower() + "/"
    low = clean.lower()
    index = low.find("/" + marker)
    if index >= 0:
        return clean[index + 1 + len(marker) :]
    if low.startswith(marker):
        return clean[len(marker) :]
    return clean


def hvsc_root(base: Path) -> Path | None:
    """The C64Music folder inside a library folder, if there is one."""
    if not base.is_dir():
        return None
    for folder in base.rglob("*"):
        if folder.is_dir() and folder.name.lower() == HVSC_ROOT.lower():
            return folder
    return None


def library_map(library: Any, source: str = "library") -> dict[str, str]:
    """Bundle path -> library path, for every SID the library holds.

    Besides the path relative to the HVSC root, the bare file name is offered
    as well, so a library that keeps its SIDs outside C64Music still matches.
    """
    found: dict[str, str] = {}
    for path in sorted(library_paths(library, source)):
        found.setdefault(bundle_key(path), path)
    for path in sorted(library_paths(library, source)):
        found.setdefault(path.rsplit("/", 1)[-1], path)
    return found


def library_paths(library: Any, source: str = "library") -> set[str]:
    """Every SID path of the library, relative and with forward slashes."""
    base = library.favorites_dir if source == "favorites" else library.library_dir
    found: set[str] = set()
    if not base.is_dir():
        return found
    for file in base.rglob("*"):
        if file.is_file() and file.suffix.lower() == ".sid":
            found.add(file.relative_to(base).as_posix())
    return found


def walk(
    index: SimilarityIndex,
    seeds: Sequence[StationSeed],
    available: Iterable[str],
    limit: int = 50,
    hop_neighbours: int = HOP_NEIGHBOURS,
) -> list[tuple[str, int, float]]:
    """Grow a station from the seeds, hop by hop, without repeats.

    The first hop is the seeds' own neighbourhood; every tune taken from it
    becomes the seed of the next hop, so the station drifts away from the
    starting point instead of circling it.
    """
    allowed = {_relative(path) for path in available}
    if not allowed:
        return []
    pairs = [(_relative(bundle_key(seed.path)), seed.song) for seed in seeds]
    seen: set[str] = set()
    result: list[tuple[str, int, float]] = []
    for _ in range(MAX_HOPS):
        if len(result) >= limit or not pairs:
            continue
        found = index.similar(
            pairs,
            limit=hop_neighbours,
            candidates=allowed,
            exclude=seen,
        )
        if not found:
            break
        pairs = []
        for path, song, score in found:
            if path in seen:
                continue
            seen.add(path)
            result.append((path, song, score))
            pairs.append((path, song))
            if len(result) >= limit:
                break
    return result[:limit]


async def download_bundle(
    session: Any,
    base_dir: Path,
    url: str = BUNDLE_URL,
    manifest_url: str = MANIFEST_URL,
) -> dict[str, Any]:
    """Fetch the bundle and its manifest into the station folder."""
    target = station_dir(base_dir)
    target.mkdir(parents=True, exist_ok=True)
    bundle = target / url.rsplit("/", 1)[-1]
    manifest = target / manifest_url.rsplit("/", 1)[-1]
    for source, destination in ((manifest_url, manifest), (url, bundle)):
        part = destination.with_suffix(destination.suffix + ".part")
        try:
            async with session.get(
                source, timeout=__import__("aiohttp").ClientTimeout(total=DOWNLOAD_TIMEOUT)
            ) as response:
                if response.status != 200:
                    raise StationError(
                        f"{source.rsplit('/', 1)[-1]}: HTTP {response.status}"
                    )
                written = 0
                with part.open("wb") as handle:
                    async for chunk in response.content.iter_chunked(65536):
                        written += len(chunk)
                        if written > MAX_DOWNLOAD_BYTES:
                            raise StationError("The download is larger than expected")
                        handle.write(chunk)
            part.replace(destination)
        except StationError:
            part.unlink(missing_ok=True)
            raise
        except Exception as err:  # noqa: BLE001 - the caller reports it
            part.unlink(missing_ok=True)
            raise StationError(f"{source.rsplit('/', 1)[-1]}: {err}") from err
    return {
        "bundle": bundle.name,
        "bytes": bundle.stat().st_size,
        "folder": target.as_posix(),
    }


def station_items(
    index: SimilarityIndex,
    library: Any,
    seeds: Sequence[StationSeed],
    limit: int = 50,
    source: str = "library",
) -> list[Any]:
    """Build queue items for a station, in the order the walk found them."""
    from .queue_player import QueueItem

    mapping = library_map(library, source)
    base = library.favorites_dir if source == "favorites" else library.library_dir
    items: list[Any] = []
    for key, song, _score in walk(index, seeds, mapping, limit=limit):
        path = mapping.get(key, key)
        file = base / path
        if not file.is_file():
            continue
        try:
            info = library.inspect(file)
        except Exception:  # noqa: BLE001 - a broken SID is skipped
            continue
        wanted = song or info.start_song or 1
        items.append(
            QueueItem(
                source=source,
                path=path,
                name=file.name,
                song=max(1, min(wanted, info.songs)),
                length=info.duration if wanted == 1 else None,
                start_song=info.start_song,
            )
        )
    return items
