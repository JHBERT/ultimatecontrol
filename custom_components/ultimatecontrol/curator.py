"""Compare a curated SID selection against the High Voltage SID Collection.

This is a port of ``curator.zsh`` (v11.1, "map dat sid") by Rayden,
rewritten for Home Assistant so the check runs on the machine that holds the
library instead of in a shell.

The hash is taken over the file from byte 125 on: the first 124 bytes are the
PSID/RSID header, which carries the metadata and differs between otherwise
identical tunes. Two files with the same payload therefore match even when
their headers were rewritten by a later HVSC release.

Status codes, as in the original:

``===``   file name and hash match - nothing to do
``=×#``   hash match under another name or path (duplicates, "Tune - Author")
``!=~``   the name matches, the hash does not - an update or a corruption
``\\×/``  several names match, none by hash - the tune changed in HVSC
``???``   nothing found - a rename, a custom rip or a file HVSC does not have
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable

HEADER_BYTES = 124
"""The PSID/RSID header is skipped: the payload starts at byte 125."""

PERFECT = "==="
VERIFIED = "=×#"
UPDATE = "!=~"
AMBIGUOUS = "\\×/"
UNKNOWN = "???"

STATUSES = (PERFECT, VERIFIED, UPDATE, AMBIGUOUS, UNKNOWN)
"""Every status, in the order the summary lists them."""

PROBLEMS = (UPDATE, AMBIGUOUS, UNKNOWN)
"""The statuses that want a human."""

CSV_NAME = "map_dat_sid.csv"
DEFAULT_HVSC = "SID/C64Music"
MAX_FILES = 200_000
"""A guard against pointing the scan at a whole disk."""


class CuratorError(Exception):
    """The scan cannot run: a folder is missing or unreadable."""


def sid_hash(data: bytes) -> str:
    """SHA-256 of a SID file without its 124 byte header."""
    return hashlib.sha256(data[HEADER_BYTES:]).hexdigest()


def hash_file(path: Path) -> str:
    """Hash a file on disk, reading only what is needed."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        handle.seek(HEADER_BYTES)
        for block in iter(lambda: handle.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


@dataclass(frozen=True)
class CuratorEntry:
    """One line of ``map_dat_sid.csv``."""

    status: str
    local_name: str
    local_hash: str
    hvsc_name: str
    hvsc_hash: str
    hvsc_path: str

    @property
    def is_problem(self) -> bool:
        return self.status in PROBLEMS

    def as_dict(self) -> dict[str, str]:
        return {
            "status": self.status,
            "local_name": self.local_name,
            "local_hash": self.local_hash,
            "hvsc_name": self.hvsc_name,
            "hvsc_hash": self.hvsc_hash,
            "hvsc_path": self.hvsc_path,
        }

    def as_line(self) -> str:
        return "|".join(
            (
                self.status,
                self.local_name,
                self.local_hash,
                self.hvsc_name,
                self.hvsc_hash,
                self.hvsc_path,
            )
        )


@dataclass
class CuratorResult:
    """What a scan found."""

    entries: list[CuratorEntry] = field(default_factory=list)
    hvsc_files: int = 0
    local_files: int = 0
    skipped: int = 0
    index_path: str | None = None

    def counts(self) -> dict[str, int]:
        counts = {status: 0 for status in STATUSES}
        for entry in self.entries:
            counts[entry.status] = counts.get(entry.status, 0) + 1
        return counts

    def problems(self, limit: int = 50) -> list[CuratorEntry]:
        found = [entry for entry in self.entries if entry.is_problem]
        return found[:limit]

    def as_dict(self) -> dict[str, object]:
        return {
            "counts": self.counts(),
            "total": len(self.entries),
            "problems": [entry.as_dict() for entry in self.problems()],
            "problem_count": sum(1 for entry in self.entries if entry.is_problem),
            "hvsc_files": self.hvsc_files,
            "local_files": self.local_files,
            "skipped": self.skipped,
            "index_path": self.index_path,
        }


def sid_files(root: Path) -> list[Path]:
    """Every ``.sid`` below ``root``, sorted, case-insensitively."""
    if not root.is_dir():
        raise CuratorError(f"Ordner nicht gefunden: {root}")
    found = [
        path
        for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() == ".sid"
    ]
    if len(found) > MAX_FILES:
        raise CuratorError(
            f"{root} enthält mehr als {MAX_FILES} Dateien - bitte einen engeren Ordner wählen"
        )
    return sorted(found, key=lambda path: str(path).lower())


def build_index(hvsc_root: Path) -> dict[str, list[Path]]:
    """Map every file name in HVSC to the paths that carry it.

    HVSC holds the same tune more than once, so a name maps to a list; the
    scan compares hashes to pick the right one.
    """
    index: dict[str, list[Path]] = {}
    for path in sid_files(hvsc_root):
        index.setdefault(path.name, []).append(path)
    return index


def _peel_back(name: str, index: dict[str, list[Path]]) -> list[Path] | None:
    """Drop characters from the right until the name is known in HVSC.

    This finds "Zoolook_-_AMJ.sid" when HVSC only has "Zoolook.sid", which is
    the "Tune - Author" naming some collections use.
    """
    stem = name[:-4] if name.lower().endswith(".sid") else name
    while stem:
        candidate = f"{stem}.sid"
        if candidate in index:
            return index[candidate]
        stem = stem[:-1]
    return None


def scan(
    selection: Path,
    hvsc_root: Path,
    index: dict[str, list[Path]] | None = None,
    progress: Callable[[int, int], None] | None = None,
) -> CuratorResult:
    """Compare every SID in ``selection`` with ``hvsc_root``."""
    local = sid_files(selection)
    if index is None:
        index = build_index(hvsc_root)
    result = CuratorResult(hvsc_files=sum(len(v) for v in index.values()), local_files=len(local))
    for position, path in enumerate(local, start=1):
        if progress is not None:
            progress(position, len(local))
        digest = hash_file(path)
        matches = index.get(path.name)
        if not matches:
            matches = _peel_back(path.name, index)
            if matches:
                hit = next(
                    (candidate for candidate in matches if hash_file(candidate) == digest),
                    None,
                )
                if hit is not None:
                    result.entries.append(_entry(VERIFIED, path, digest, hit, hvsc_root))
                    continue
            result.entries.append(
                CuratorEntry(UNKNOWN, path.name, digest, "N/A", "N/A", "N/A")
            )
            continue
        if len(matches) == 1:
            only = matches[0]
            other = hash_file(only)
            status = PERFECT if other == digest else UPDATE
            result.entries.append(_entry(status, path, digest, only, hvsc_root, other))
            continue
        hit = None
        misses: list[CuratorEntry] = []
        for candidate in matches:
            other = hash_file(candidate)
            if other == digest and hit is None:
                hit = _entry(VERIFIED, path, digest, candidate, hvsc_root, other)
            else:
                misses.append(_entry(AMBIGUOUS, path, digest, candidate, hvsc_root, other))
        if hit is not None:
            result.entries.append(hit)
        else:
            result.entries.extend(misses)
    return result


def _entry(
    status: str,
    local: Path,
    local_hash: str,
    hvsc: Path,
    hvsc_root: Path,
    hvsc_hash: str | None = None,
) -> CuratorEntry:
    try:
        relative = str(hvsc.relative_to(hvsc_root))
    except ValueError:
        relative = str(hvsc)
    return CuratorEntry(
        status=status,
        local_name=local.name,
        local_hash=local_hash,
        hvsc_name=hvsc.name,
        hvsc_hash=hvsc_hash if hvsc_hash is not None else hash_file(hvsc),
        hvsc_path=relative.replace("\\", "/"),
    )


def merge(
    selection: Path,
    hvsc_root: Path,
    target: Path | None = None,
    copy: bool = True,
    choices: Iterable[tuple[str, str]] | None = None,
    index: dict[str, list[Path]] | None = None,
) -> dict[str, object]:
    """Take the tunes the selection is missing into ``target``.

    This is the other half of the curator: ``scan`` says what differs,
    ``merge`` acts on it.

    Only an unambiguous HVSC match replaces a file: a tune the selection does
    not have, or one whose name matches and whose hash does not *and* whose
    name HVSC holds exactly once. Ambiguous (``\×/``) and unknown (``???``)
    entries are reported as ``choices`` instead - one line per questionable
    file with the HVSC candidates next to it, which the dashboard lists as
    buttons. ``choices`` is the answer to that: ``(local_name, hvsc_path)``
    pairs to take over, last step of the round trip.

    With ``copy`` False nothing is written; the plan is only reported, which is
    what the card shows before the user commits.
    """
    target = target or selection
    if index is None:
        index = build_index(hvsc_root)
    result = scan(selection, hvsc_root, index=index)
    taken: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    questionables: list[dict[str, object]] = []
    picked = {(name, path) for name, path in (choices or [])}
    wanted_names = {name for name, _ in picked}

    for entry in result.entries:
        # Der Benutzer hat für diesen Zweifelsfall entschieden.
        if entry.local_name in wanted_names:
            hit = next(
                (
                    (hvsc_path,)
                    for local_name, hvsc_path in picked
                    if local_name == entry.local_name
                ),
                None,
            )
            if hit is not None:
                taken.append({**entry.as_dict(), "hvsc_path": hit[0]})
            continue
        if entry.status == UPDATE:
            only = index.get(entry.hvsc_name) or []
            if len(only) == 1:
                taken.append(entry.as_dict())
            else:
                questionables.append(
                    _question(entry.local_name, [entry.hvsc_name], index, hvsc_root)
                )
        elif entry.status in (AMBIGUOUS, UNKNOWN):
            skipped.append(entry.as_dict())
            question = _question(
                entry.local_name, entry_hvsc_names(entry), index, hvsc_root
            )
            known = next(
                (
                    q
                    for q in questionables
                    if q["local_name"] == entry.local_name
                ),
                None,
            )
            if known is None:
                questionables.append(question)
            else:
                for candidate in question["candidates"]:
                    if candidate not in known["candidates"]:
                        known["candidates"].append(candidate)

    # Was die Auswahl gar nicht hat, kommt aus der HVSC dazu: gleicher Name
    # oder gleicher Hash zaehlt als vorhanden, alles andere wird uebernommen.
    # Namen, die gerade als zweifelhaft laufen, sind nicht "unbekannt": sie
    # warten auf eine Entscheidung und kommen hier nicht ein zweites Mal.
    questionable_names = {q["local_name"] for q in questionables}
    known_names = {entry.local_name for entry in result.entries}
    known_hashes = {entry.local_hash for entry in result.entries}
    for name, paths in sorted(index.items()):
        if name in known_names or name in questionable_names:
            continue
        for candidate in paths:
            digest = hash_file(candidate)
            if digest in known_hashes:
                continue
            taken.append(
                _entry(VERIFIED, candidate, digest, candidate, hvsc_root, digest).as_dict()
            )
            break
    copied = 0
    if copy:
        target.mkdir(parents=True, exist_ok=True)
        for entry in taken:
            source = hvsc_root / entry["hvsc_path"]
            if not source.is_file():
                continue
            destination = target / entry["local_name"]
            if destination.resolve() == source.resolve():
                continue
            destination.write_bytes(source.read_bytes())
            copied += 1
    return {
        "taken": taken,
        "skipped": skipped,
        "choices": questionables,
        "copied": copied,
        "target": str(target),
        "counts": result.counts(),
    }


def entry_hvsc_names(entry: CuratorEntry) -> list[str]:
    """Return the HVSC names a questionable entry could come from."""
    if entry.status == UNKNOWN:
        return []
    return [entry.hvsc_name] if entry.hvsc_name != "N/A" else []


def _question(
    local_name: str,
    hvsc_names: list[str],
    index: dict[str, list[Path]],
    hvsc_root: Path,
) -> dict[str, object]:
    """One questionable file with the HVSC candidates the card may offer."""
    candidates: list[dict[str, str]] = []
    for name in hvsc_names:
        for path in index.get(name, []):
            candidates.append(
                {"name": name, "path": _relative(path, hvsc_root)}
            )
    return {"local_name": local_name, "candidates": candidates}


def _relative(path: Path, hvsc_root: Path) -> str:
    try:
        return str(path.relative_to(hvsc_root)).replace("\\", "/")
    except ValueError:
        return str(path)


def replace_one(
    selection: Path,
    hvsc_root: Path,
    local_name: str,
    hvsc_path: str,
    target: Path | None = None,
) -> Path:
    """Copy one HVSC file over ``local_name`` - the answer to a choice."""
    target = target or selection
    source = hvsc_root / hvsc_path
    if not source.is_file():
        raise CuratorError(f"Nicht in der HVSC: {hvsc_path}")
    destination = target / local_name
    if destination.resolve() == source.resolve():
        return destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(source.read_bytes())
    return destination


def write_csv(entries: Iterable[CuratorEntry], target: Path) -> Path:
    """Write the manifest, sorted by local file name as the script does."""
    ordered = sorted(entries, key=lambda entry: entry.local_name.lower())
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        "".join(f"{entry.as_line()}\n" for entry in ordered), encoding="utf-8"
    )
    return target


def read_csv(target: Path) -> list[CuratorEntry]:
    """Read a manifest back, ignoring lines that do not have six fields."""
    if not target.is_file():
        return []
    entries: list[CuratorEntry] = []
    for line in target.read_text(encoding="utf-8").splitlines():
        parts = line.split("|")
        if len(parts) != 6:
            continue
        entries.append(CuratorEntry(*parts))
    return entries
