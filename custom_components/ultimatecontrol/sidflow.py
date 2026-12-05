"""Read SIDFlow's portable similarity bundle (``sidcorr-lite-1``).

SIDFlow (https://github.com/chrisgleissner/sidflow) analyses the HVSC and
publishes a compact bundle of per-tune embeddings. Two tunes that sound alike
sit close together in that vector space, which is what a "more like this"
station needs.

The bundle is a binary file; ``doc/similarity-export-lite.md`` in the SIDFlow
repository describes it, and the generator in
``packages/sidflow-common/src/similarity-export-lite.ts`` writes it. Where the
two disagree the generator wins, so this reader follows the bytes that are
actually published. Nothing beyond the standard library is needed:

* a 32 byte header (vector width, codebook shape, id widths),
* the product-quantisation codebooks and the cluster prototype,
* one or more epochs, each with a file dictionary and fixed-width track rows,
* the trailing index and footer that say where the epochs are.

Similarity is a **weighted cosine** and the weights live in the manifest, not in
the bundle. Ignoring them halves the agreement with SIDFlow's own neighbours, so
``SimilarityIndex`` always takes them from the manifest.
"""

from __future__ import annotations

import gzip
import json
import logging
import math
import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Sequence

_LOGGER = logging.getLogger(__name__)

HEADER_MAGIC = b"SIDCORR\x00"
HEADER_BYTES = 32
EPOCH_HEADER_BYTES = 40
INDEX_ENTRY_BYTES = 32
FOOTER_BYTES = 40

# The published lite bundle is about 8 MB; reading it whole is simpler than
# seeking, and this cap keeps a wrong file from filling the memory.
MAX_BUNDLE_BYTES = 256 * 1024 * 1024


class SidFlowError(Exception):
    """The bundle or its manifest cannot be used."""


@dataclass(slots=True)
class BundleHeader:
    """The fixed header of a ``sidcorr-lite-1`` bundle."""

    format_version: int
    vector_dimensions: int
    pq_subspaces: int
    pq_centroids: int
    cluster_count: int
    file_id_width: int
    song_index_width: int
    codebook_offset: int
    first_epoch_offset: int


@dataclass(slots=True)
class EpochInfo:
    """Where one epoch sits and which ids it covers."""

    offset: int
    length: int
    track_base: int
    track_count: int
    file_base: int
    file_count: int


@dataclass(slots=True)
class Track:
    """One tune: a file plus its sub-tune index."""

    path: str
    song_index: int
    cluster: int
    codes: bytes


@dataclass(slots=True)
class Manifest:
    """The sidecar manifest that carries the metric and the corpus label."""

    schema_version: str = ""
    corpus_version: str = ""
    hvsc_version: str = ""
    track_count: int = 0
    file_count: int = 0
    vector_dimensions: int = 0
    similarity_metric: str = ""
    vector_weights: list[float] = field(default_factory=list)
    pq_subspaces: int = 0
    pq_centroids: int = 0
    cluster_count: int = 0
    bundle_sha256: str = ""
    generated_at: str = ""

    @classmethod
    def from_dict(cls, data: dict) -> "Manifest":
        """Build a manifest from its JSON object."""
        checksums = data.get("file_checksums") or {}
        weights = data.get("vector_weights") or []
        return cls(
            schema_version=str(data.get("schema_version") or ""),
            corpus_version=str(data.get("corpus_version") or ""),
            hvsc_version=str(data.get("hvsc_version") or ""),
            track_count=int(data.get("track_count") or 0),
            file_count=int(data.get("file_count") or 0),
            vector_dimensions=int(data.get("vector_dimensions") or 0),
            similarity_metric=str(data.get("similarity_metric") or ""),
            vector_weights=[float(w) for w in weights],
            pq_subspaces=int(data.get("pq_subspaces") or 0),
            pq_centroids=int(data.get("pq_centroids_per_subspace") or 0),
            cluster_count=int(data.get("cluster_count") or 0),
            bundle_sha256=str(checksums.get("bundle_sha256") or ""),
            generated_at=str(data.get("generated_at") or ""),
        )


def load_manifest(path: Path) -> Manifest:
    """Read the sidecar manifest next to a bundle."""
    try:
        raw = path.read_bytes()
    except OSError as err:
        raise SidFlowError(f"Cannot read {path.name}: {err}") from err
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as err:
        raise SidFlowError(f"{path.name} is not valid JSON: {err}") from err
    if not isinstance(data, dict):
        raise SidFlowError(f"{path.name} does not hold a JSON object")
    return Manifest.from_dict(data)


def _u16(data: bytes, at: int) -> int:
    return struct.unpack_from("<H", data, at)[0]


def _u32(data: bytes, at: int) -> int:
    return struct.unpack_from("<I", data, at)[0]


def _u64(data: bytes, at: int) -> int:
    return struct.unpack_from("<Q", data, at)[0]


def parse_header(data: bytes) -> BundleHeader:
    """Read and check the fixed header."""
    if len(data) < HEADER_BYTES:
        raise SidFlowError("The bundle is shorter than its header")
    if data[:8] != HEADER_MAGIC:
        raise SidFlowError("Not a sidcorr bundle (magic missing)")
    version = _u16(data, 8)
    if version != 1:
        raise SidFlowError(f"Unsupported bundle version {version}")
    if _u16(data, 10) != HEADER_BYTES:
        raise SidFlowError(f"Unexpected header size {_u16(data, 10)}")
    return BundleHeader(
        format_version=version,
        vector_dimensions=_u16(data, 12),
        file_id_width=data[14],
        song_index_width=data[15],
        pq_subspaces=_u16(data, 16),
        pq_centroids=_u16(data, 18),
        cluster_count=_u16(data, 20),
        codebook_offset=_u32(data, 24),
        first_epoch_offset=_u32(data, 28),
    )


def parse_footer(data: bytes) -> tuple[int, int, int, int, int]:
    """Return ``(index_offset, index_length, epochs, files, tracks)``."""
    if len(data) < FOOTER_BYTES:
        raise SidFlowError("The bundle is shorter than its footer")
    foot = len(data) - FOOTER_BYTES
    return (
        _u64(data, foot),
        _u64(data, foot + 8),
        _u32(data, foot + 16),
        _u32(data, foot + 20),
        _u32(data, foot + 24),
    )


def parse_index(data: bytes, offset: int, length: int, count: int) -> list[EpochInfo]:
    """Read the trailing index: one fixed-size entry per epoch."""
    if offset + length > len(data):
        raise SidFlowError("The index reaches past the end of the bundle")
    if count <= 0 or length < count * INDEX_ENTRY_BYTES:
        raise SidFlowError("The index is shorter than its epochs need")
    entries: list[EpochInfo] = []
    at = offset
    for _ in range(count):
        entries.append(
            EpochInfo(
                offset=_u64(data, at),
                length=_u64(data, at + 8),
                track_base=_u32(data, at + 16),
                track_count=_u32(data, at + 20),
                # The generator writes the file count at +24 and leaves +28
                # zero, so the file base is always 0 in a single-epoch bundle.
                file_base=0,
                file_count=_u32(data, at + 24),
            )
        )
        at += INDEX_ENTRY_BYTES
    return entries


def parse_files(data: bytes, at: int, byte_length: int) -> list[str]:
    """Read a file dictionary: ``u16`` length plus UTF-8 path, one after another."""
    paths: list[str] = []
    end = at + byte_length
    if end > len(data):
        raise SidFlowError("The file dictionary is truncated")
    while at < end:
        length = _u16(data, at)
        at += 2
        raw = data[at : at + length]
        if len(raw) != length:
            raise SidFlowError("A file path is truncated")
        at += length
        try:
            paths.append(raw.decode("utf-8"))
        except UnicodeDecodeError as err:
            raise SidFlowError(f"File path {len(paths)} is not UTF-8") from err
    return paths


def _read_id(data: bytes, at: int, width: int) -> int:
    if width == 2:
        return _u16(data, at)
    if width == 3:
        return data[at] | (data[at + 1] << 8) | (data[at + 2] << 16)
    raise SidFlowError(f"Unsupported id width {width}")


def _read_song(data: bytes, at: int, width: int) -> int:
    if width == 1:
        return data[at]
    if width == 2:
        return _u16(data, at)
    raise SidFlowError(f"Unsupported sub-tune width {width}")


class SimilarityIndex:
    """The parsed bundle: tracks, quantised vectors and the metric weights."""

    def __init__(
        self,
        header: BundleHeader,
        codebooks: list[list[float]],
        tracks: list[Track],
        manifest: Manifest,
    ) -> None:
        """Hold what was parsed and pre-scale the codebooks."""
        self.header = header
        self.manifest = manifest
        self.tracks = tracks
        self.codebooks = codebooks
        self._weights = self._scaled_weights()
        # Every centroid, already multiplied by sqrt(weight), so a comparison
        # is a plain dot product afterwards.
        self._scaled = [
            [value * math.sqrt(weight) for value in book]
            for book, weight in zip(codebooks, self._weights)
        ]
        self._norms = self._track_norms()
        self._by_path: dict[str, list[int]] = {}
        for position, track in enumerate(tracks):
            self._by_path.setdefault(track.path, []).append(position)

    # ------------------------------------------------------------------
    # building
    # ------------------------------------------------------------------
    def _scaled_weights(self) -> list[float]:
        """Return one weight per dimension, falling back to 1.0."""
        count = self.header.vector_dimensions
        weights = list(self.manifest.vector_weights)
        if self.manifest.similarity_metric != "weighted-cosine" or not weights:
            return [1.0] * count
        if len(weights) != count:
            _LOGGER.warning(
                "Manifest has %s weights for %s dimensions, using plain cosine",
                len(weights),
                count,
            )
            return [1.0] * count
        return weights

    def _track_norms(self) -> list[float]:
        """Length of every reconstructed vector, for the cosine denominator."""
        norms: list[float] = []
        scaled = self._scaled
        for track in self.tracks:
            total = 0.0
            for subspace, code in enumerate(track.codes):
                value = scaled[subspace][code]
                total += value * value
            norms.append(math.sqrt(total))
        return norms

    def vector(self, position: int) -> list[float]:
        """The reconstructed, weight-scaled vector of one track."""
        track = self.tracks[position]
        return [self._scaled[s][code] for s, code in enumerate(track.codes)]

    # ------------------------------------------------------------------
    # lookup
    # ------------------------------------------------------------------
    def positions(self, path: str, song_index: int | None = None) -> list[int]:
        """Track positions of a SID path, optionally for one sub-tune."""
        found = self._by_path.get(path) or []
        if song_index is None:
            return list(found)
        return [
            position
            for position in found
            if self.tracks[position].song_index == song_index
        ]

    def similar(
        self,
        seeds: Sequence[tuple[str, int | None]],
        limit: int = 25,
        candidates: Iterable[str] | None = None,
        exclude: Iterable[str] = (),
    ) -> list[tuple[str, int, float]]:
        """Tunes closest to the seeds, as ``(path, song_index, score)``.

        ``candidates`` limits the answer to paths that can actually be played
        (the library); without it every track in the bundle is a candidate.
        """
        profile = self._profile(seeds)
        if profile is None:
            return []
        allowed = None if candidates is None else set(candidates)
        blocked = set(exclude)
        scores: list[tuple[float, int]] = []
        scaled = self._scaled
        norms = self._norms
        for position, track in enumerate(self.tracks):
            if allowed is not None and track.path not in allowed:
                continue
            if track.path in blocked:
                continue
            norm = norms[position]
            if norm <= 0.0:
                continue
            total = 0.0
            for subspace, code in enumerate(track.codes):
                total += profile[subspace] * scaled[subspace][code]
            scores.append((total / norm, position))
        scores.sort(key=lambda item: (-item[0], item[1]))
        return [
            (self.tracks[position].path, self.tracks[position].song_index, round(score, 6))
            for score, position in scores[:limit]
        ]

    def _profile(self, seeds: Sequence[tuple[str, int | None]]) -> list[float] | None:
        """The summed, normalised vector of the seeds."""
        total = [0.0] * self.header.vector_dimensions
        used = 0
        for path, song_index in seeds:
            for position in self.positions(path, song_index) or self.positions(path):
                for subspace, value in enumerate(self.vector(position)):
                    total[subspace] += value
                used += 1
        if not used:
            return None
        length = math.sqrt(sum(value * value for value in total))
        if length <= 0.0:
            return None
        return [value / length for value in total]


def parse_bundle(data: bytes, manifest: Manifest) -> SimilarityIndex:
    """Parse a whole ``sidcorr-lite-1`` bundle."""
    header = parse_header(data)
    if manifest.vector_dimensions and manifest.vector_dimensions != header.vector_dimensions:
        raise SidFlowError(
            "Manifest and bundle disagree about the vector width "
            f"({manifest.vector_dimensions} vs {header.vector_dimensions})"
        )
    if header.pq_subspaces != header.vector_dimensions:
        raise SidFlowError(
            "Only one centroid per dimension is supported "
            f"({header.pq_subspaces} subspaces for {header.vector_dimensions} dimensions)"
        )
    index_offset, index_length, epoch_count, file_total, track_total = parse_footer(data)
    epochs = parse_index(data, index_offset, index_length, epoch_count)
    if sum(epoch.track_count for epoch in epochs) != track_total:
        raise SidFlowError("The index and the footer disagree about the track count")

    # Codebooks: a small header, then one float32 per centroid per dimension.
    at = header.codebook_offset
    book_dims = _u16(data, at)
    book_centroids = _u16(data, at + 2)
    if book_dims != header.vector_dimensions or book_centroids != header.pq_centroids:
        raise SidFlowError("The codebook header contradicts the bundle header")
    at += 4
    codebooks: list[list[float]] = []
    for _ in range(header.vector_dimensions):
        values = struct.unpack_from(f"<{header.pq_centroids}f", data, at)
        codebooks.append(list(values))
        at += header.pq_centroids * 4

    tracks: list[Track] = []
    for epoch in epochs:
        epoch_at = epoch.offset
        if epoch_at + EPOCH_HEADER_BYTES > len(data):
            raise SidFlowError(f"Epoch at {epoch_at} reaches past the end")
        tracks_in_epoch = _u32(data, epoch_at)
        files_in_epoch = _u32(data, epoch_at + 4)
        dictionary_bytes = _u32(data, epoch_at + 8)
        table_bytes = _u32(data, epoch_at + 12)
        paths = parse_files(data, epoch_at + EPOCH_HEADER_BYTES, dictionary_bytes)
        if len(paths) != files_in_epoch or len(paths) != epoch.file_count:
            raise SidFlowError("An epoch and its index entry disagree about its files")
        row_bytes = (
            header.file_id_width
            + header.song_index_width
            + 2
            + header.vector_dimensions
        )
        if table_bytes != tracks_in_epoch * row_bytes:
            raise SidFlowError("The track table does not match the header sizes")
        cursor = epoch_at + EPOCH_HEADER_BYTES + dictionary_bytes
        for _ in range(tracks_in_epoch):
            file_id = _read_id(data, cursor, header.file_id_width)
            cursor += header.file_id_width
            song_index = _read_song(data, cursor, header.song_index_width)
            cursor += header.song_index_width
            cursor += 2  # packed ratings, not used here
            codes = data[cursor : cursor + header.vector_dimensions]
            cursor += header.vector_dimensions
            if file_id >= len(paths):
                raise SidFlowError(f"Track points at unknown file {file_id}")
            tracks.append(Track(paths[file_id], song_index, 0, codes))
        if len(tracks) > track_total:
            raise SidFlowError("More tracks than the footer announced")
    if len(tracks) != track_total:
        raise SidFlowError("Fewer tracks than the footer announced")
    if file_total and len({track.path for track in tracks}) > file_total:
        raise SidFlowError("More files than the footer announced")
    return SimilarityIndex(header, codebooks, tracks, manifest)


def load_bundle(bundle: Path, manifest_path: Path | None = None) -> SimilarityIndex:
    """Read a bundle and its manifest from disk."""
    manifest_path = manifest_path or bundle.parent / f"{bundle.name}.manifest.json"
    if not manifest_path.is_file():
        manifest_path = bundle.with_suffix(".manifest.json")
    manifest = load_manifest(manifest_path)
    try:
        size = bundle.stat().st_size
    except OSError as err:
        raise SidFlowError(f"Cannot read {bundle.name}: {err}") from err
    if size > MAX_BUNDLE_BYTES:
        raise SidFlowError(f"{bundle.name} is larger than {MAX_BUNDLE_BYTES} bytes")
    raw = bundle.read_bytes()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return parse_bundle(raw, manifest)


def bundle_paths(folder: Path) -> tuple[Path | None, Path | None]:
    """Find the bundle and its manifest in a folder."""
    if not folder.is_dir():
        return None, None
    bundles = sorted(folder.glob("*.sidcorr"))
    if not bundles:
        return None, None
    bundle = bundles[0]
    manifest = folder / f"{bundle.name}.manifest.json"
    if not manifest.is_file():
        manifest = bundle.with_suffix(".manifest.json")
    return bundle, (manifest if manifest.is_file() else None)
