"""Song length lookup for SID files.

The High Voltage SID Collection ships ``DOCUMENTS/Songlengths.md5`` (INI style,
since HVSC#71):

    [Database]
    ; /MUSICIANS/H/Hubbard_Rob/Commando.sid
    c4c5ff8cfefdf683c50e66775cfac1ee=3:57 1:02 0:06

The key is the MD5 of the whole file, the value holds one length per sub tune
(``mm:ss`` or ``mm:ss.SSS``). See ``DOCUMENTS/Songlengths.faq`` in the HVSC.

This module parses that file into a dict and looks up lengths by the MD5 of the
SID bytes. It is deliberately independent of Home Assistant so it can be tested
on its own.
"""

from __future__ import annotations

import hashlib
import logging
import re
from pathlib import Path

_LOGGER = logging.getLogger(__name__)

# ``3:57``, ``1:02.5``, ``0:06.250``
_LENGTH_RE = re.compile(r"^(\d+):(\d{2})(?:\.(\d{1,3}))?$")
# Optional trailing attribute markers of the old format, e.g. ``0:06(G)``
_ATTR_RE = re.compile(r"\([GMZB]+\)$")


def parse_song_lengths_line(value: str) -> list[float]:
    """Parse the right-hand side of a song length line into seconds."""
    lengths: list[float] = []
    for token in value.split():
        token = _ATTR_RE.sub("", token.strip())
        match = _LENGTH_RE.match(token)
        if not match:
            continue
        minutes, seconds, fraction = match.groups()
        length = int(minutes) * 60 + int(seconds)
        if fraction:
            length += int(fraction) / (10 ** len(fraction))
        lengths.append(round(length, 3))
    return lengths


def count_subtunes(sid_bytes: bytes) -> int:
    """Return the number of sub tunes in SID bytes (1 for anything unreadable).

    The header of a PSID/RSID file carries the count at offset 14 (big endian);
    ``0`` means "one tune" and RSID files always have a single one.
    """
    if len(sid_bytes) < 16 or sid_bytes[:4] not in (b"PSID", b"RSID"):
        return 1
    if sid_bytes[:4] == b"RSID":
        return 1
    songs = int.from_bytes(sid_bytes[14:16], "big")
    return max(songs, 1)


def start_song(sid_bytes: bytes) -> int:
    """Return the 1-based sub tune the SID asks to be played first.

    The header carries it at offset 16 (big endian, PSID only). ``0`` means the
    first tune; a value beyond the tune count is clamped, because a damaged
    header must never send the device a tune number it rejects.
    """
    if len(sid_bytes) < 18 or sid_bytes[:4] != b"PSID":
        return 1
    start = int.from_bytes(sid_bytes[16:18], "big")
    if start < 1:
        return 1
    return min(start, count_subtunes(sid_bytes))


def sid_md5(sid_bytes: bytes) -> str:
    """Return the HVSC song length key (MD5 of the whole file) for SID bytes."""
    return hashlib.md5(sid_bytes).hexdigest()


class SongLengthsDatabase:
    """In-memory view of ``Songlengths.md5``."""

    def __init__(self, lengths: dict[str, list[float]] | None = None) -> None:
        """Initialise the database with an optional pre-parsed mapping."""
        self._lengths = lengths or {}

    def __len__(self) -> int:
        """Return the number of indexed SID files."""
        return len(self._lengths)

    @property
    def is_empty(self) -> bool:
        """Return True when no song lengths are loaded."""
        return not self._lengths

    @classmethod
    def from_text(cls, text: str) -> SongLengthsDatabase:
        """Parse the content of a Songlengths.md5 file."""
        lengths: dict[str, list[float]] = {}
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line or line.startswith((";", "[")) or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip().lower()
            parsed = parse_song_lengths_line(value)
            if key and parsed:
                lengths[key] = parsed
        return cls(lengths)

    @classmethod
    def from_file(cls, path: Path) -> SongLengthsDatabase:
        """Parse a Songlengths.md5 file from disk (blocking, run in executor)."""
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as err:
            _LOGGER.warning("Cannot read song lengths database %s: %s", path, err)
            return cls()
        database = cls.from_text(text)
        _LOGGER.debug(
            "Loaded %s song lengths entries from %s", len(database), path
        )
        return database

    @classmethod
    def from_mapping(cls, mapping: dict[str, list[float]]) -> SongLengthsDatabase:
        """Build the database from a pre-parsed mapping (JSON cache file)."""
        cleaned: dict[str, list[float]] = {}
        for key, values in mapping.items():
            try:
                lengths = [float(value) for value in values]
            except (TypeError, ValueError):
                continue
            if lengths:
                cleaned[str(key).strip().lower()] = lengths
        return cls(cleaned)

    @classmethod
    def from_json_file(cls, path: Path) -> SongLengthsDatabase:
        """Load the JSON cache written by ``tools/build_songlengths.py``."""
        import json

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as err:
            _LOGGER.warning("Cannot read song lengths cache %s: %s", path, err)
            return cls()
        if not isinstance(data, dict):
            _LOGGER.warning("Song lengths cache %s has an unexpected format", path)
            return cls()
        database = cls.from_mapping(data)
        _LOGGER.debug("Loaded %s song lengths from %s", len(database), path)
        return database

    def get_length(self, sid_bytes: bytes, song_nr: int = 0) -> float | None:
        """Return the length in seconds of one sub tune.

        ``song_nr`` is 0-based; the device's ``songnr`` parameter is 1-based, so
        callers translate. Returns ``None`` when the SID is unknown or the sub
        tune has no entry.
        """
        lengths = self._lengths.get(sid_md5(sid_bytes))
        if not lengths or song_nr < 0 or song_nr >= len(lengths):
            return None
        return lengths[song_nr]

    def get_all_lengths(self, sid_bytes: bytes) -> list[float]:
        """Return all sub tune lengths of a SID file."""
        return list(self._lengths.get(sid_md5(sid_bytes), []))

    def get_lengths(self, md5: str) -> list[float]:
        """Return all sub tune lengths for a known file hash (no file needed)."""
        return list(self._lengths.get(md5.strip().lower(), []))

    def length_of(self, md5: str, song_nr: int = 0) -> float | None:
        """Return one sub tune's length in seconds (0-based), None if unknown."""
        lengths = self._lengths.get(md5.strip().lower())
        if not lengths or song_nr < 0 or song_nr >= len(lengths):
            return None
        return lengths[song_nr]


def bcd_byte(value: int) -> int:
    """Encode a number from 0 to 99 as one packed BCD byte."""
    value = max(0, min(99, int(value)))
    return ((value // 10) << 4) | (value % 10)


def build_ssl_payload(lengths: list[float], songs: int) -> bytes | None:
    """Build the ``.ssl`` length array the Ultimate's SID player reads.

    The device wants two packed BCD bytes per sub tune - minutes, then seconds -
    and reads at most 512 bytes, i.e. 256 sub tunes. Sub tunes without a known
    length become ``00 00``, which makes the player keep its own default for
    them. Returns ``None`` when nothing is known, so no attachment is sent.
    """
    if not lengths or songs < 1:
        return None
    payload = bytearray()
    for index in range(min(songs, 256)):
        if index >= len(lengths):
            payload.extend((0, 0))
            continue
        total = int(round(float(lengths[index])))
        minutes, seconds = divmod(max(total, 0), 60)
        if minutes > 99:
            minutes, seconds = 99, 59
        payload.extend((bcd_byte(minutes), bcd_byte(seconds)))
    return bytes(payload) if any(payload) else None


def ssl_payload_for(sid_bytes: bytes, database: SongLengthsDatabase) -> bytes | None:
    """Build the length array for SID bytes, or ``None`` when unknown."""
    lengths = database.get_all_lengths(sid_bytes)
    if not lengths:
        return None
    return build_ssl_payload(lengths, count_subtunes(sid_bytes))


def sid_header_text(sid_bytes: bytes) -> dict[str, str]:
    """Return title, author and released of a PSID/RSID header ("" if unknown).

    The three fields are 32 bytes each, at offsets 0x16, 0x36 and 0x56.
    """
    if len(sid_bytes) < 0x76 or sid_bytes[:4] not in (b"PSID", b"RSID"):
        return {"title": "", "author": "", "released": ""}

    def field(start: int) -> str:
        raw = sid_bytes[start : start + 32].split(b"\0", 1)[0]
        return raw.decode("latin-1").strip()

    return {"title": field(0x16), "author": field(0x36), "released": field(0x56)}
