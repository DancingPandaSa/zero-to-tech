"""Trusted, Git-ignored research artifacts: what each release needs and how to judge a copy of it.

Input:   the repository root, an ArtifactSpec, and a directory or in-memory file contents.
Process: expected SHA-256 values are read from the Git-tracked anchor (never from the artifact's own
         manifest), then a candidate is classified into exactly one State.
Output:  an Inspection (state, per-file results, problems) and, from read_directory, the verified bytes.

Read-only and standard-library only. Deployment tools use it now; the runtime can reuse it in Phase 2.
Design: docs/deployment/phase-1-artifact-preflight-design.md, sections 2.3 and 2.4.
"""
from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import os
from pathlib import Path
import re
import stat

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
# Opening with O_NOFOLLOW makes a symlink swapped in after the directory scan fail instead of being read.
_READ_FLAGS = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)


class AnchorError(ValueError):
    """The trusted anchor is missing, unreadable, or does not list exactly the registered files."""


@dataclass(frozen=True)
class ArtifactSpec:
    id: str
    version: str
    target: str          # repository-relative directory the runtime reads
    anchor: str          # repository-relative, Git-tracked JSON file holding the trusted hashes
    anchor_key: str      # top-level key of that JSON: {repository-relative path: sha256}
    files: tuple[str, ...]
    source_ref: str      # distribution reference only; never proof of integrity

    @property
    def label(self) -> str:
        return f"{self.id}/{self.version}"

    @property
    def anchor_prefix(self) -> str:
        return self.target.rstrip("/") + "/"

    @property
    def staging_prefix(self) -> str:
        return f".{self.version}.staging-"


ANOMALY_BENCHMARK_V1 = ArtifactSpec(
    id="anomaly-benchmark",
    version="v1",
    target="backend/research/data/anomaly_benchmark/v1",
    anchor="docs/surveillance/phase-5.4/manifest.json",
    anchor_key="inputs_sha256",
    files=("configurations.json", "labels.json", "manifest.json", "observations.json"),
    source_ref="refs/tags/research-artifact/anomaly-benchmark/v1",
)

# Every artifact this revision requires. A new version is a new entry with a new directory and anchor;
# existing entries are never edited to point at different bytes.
ARTIFACTS = (ANOMALY_BENCHMARK_V1,)


def find_spec(label: str) -> ArtifactSpec:
    for spec in ARTIFACTS:
        if spec.label == label:
            return spec
    raise KeyError(f"unknown artifact {label!r}; registered: {[s.label for s in ARTIFACTS]}")


class State(str, Enum):
    ABSENT = "ABSENT"
    VERIFIED = "VERIFIED"
    INCOMPLETE = "INCOMPLETE"
    CORRUPTED = "CORRUPTED"
    UNEXPECTED = "UNEXPECTED"
    UNREADABLE = "UNREADABLE"


@dataclass(frozen=True)
class FileCheck:
    name: str
    expected: str
    actual: str | None   # None: the file is missing

    @property
    def ok(self) -> bool:
        return self.actual == self.expected


@dataclass(frozen=True)
class Inspection:
    state: State
    files: tuple[FileCheck, ...] = ()
    problems: tuple[str, ...] = ()


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def expected_hashes(root: Path, spec: ArtifactSpec) -> dict[str, str]:
    """{file name: sha256} for the spec, read from the Git-tracked anchor under root."""
    path = Path(root) / spec.anchor
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise AnchorError(f"anchor missing: {spec.anchor}") from None
    except (OSError, ValueError) as error:
        raise AnchorError(f"anchor unreadable: {spec.anchor} ({type(error).__name__})") from None
    table = document.get(spec.anchor_key) if isinstance(document, dict) else None
    if not isinstance(table, dict):
        raise AnchorError(f"anchor {spec.anchor} has no {spec.anchor_key!r} table")
    expected = {key[len(spec.anchor_prefix):]: value for key, value in table.items()
                if isinstance(key, str) and key.startswith(spec.anchor_prefix)}
    if sorted(expected) != sorted(spec.files):
        raise AnchorError(f"anchor {spec.anchor} lists {sorted(expected)} for {spec.label}; "
                          f"registry expects {sorted(spec.files)}")
    bad = sorted(name for name, value in expected.items() if not (isinstance(value, str) and _SHA256.match(value)))
    if bad:
        raise AnchorError(f"anchor {spec.anchor} has malformed SHA-256 values for {bad}")
    return expected


def verify_contents(contents: dict[str, bytes], expected: dict[str, str]) -> Inspection:
    """Classify an in-memory candidate (for example blobs read from a Git ref)."""
    checks = tuple(FileCheck(name, digest, sha256_hex(contents[name]) if name in contents else None)
                   for name, digest in sorted(expected.items()))
    extra = sorted(set(contents) - set(expected))
    if extra:
        return Inspection(State.UNEXPECTED, checks, (f"unexpected files {extra}",))
    missing = [c.name for c in checks if c.actual is None]
    if missing:
        return Inspection(State.INCOMPLETE, checks, (f"missing files {missing}",))
    mismatched = [c.name for c in checks if not c.ok]
    if mismatched:
        return Inspection(State.CORRUPTED, checks, (f"SHA-256 differs from the trusted anchor for {mismatched}",))
    return Inspection(State.VERIFIED, checks)


def read_directory(directory: Path, expected: dict[str, str]) -> tuple[Inspection, dict[str, bytes]]:
    """Classify a directory and return the bytes that were hashed (so callers never re-read after verifying).

    Only regular files directly inside the directory are accepted: symlinks, subdirectories and other
    entries make the directory UNEXPECTED. Returned bytes are meaningful only when the state is VERIFIED.
    """
    directory = Path(directory)
    try:
        info = os.lstat(directory)
    except FileNotFoundError:
        return Inspection(State.ABSENT), {}
    except OSError as error:
        return Inspection(State.UNREADABLE, problems=(f"cannot stat directory ({type(error).__name__})",)), {}
    if stat.S_ISLNK(info.st_mode):
        return Inspection(State.UNEXPECTED, problems=("path is a symlink",)), {}
    if not stat.S_ISDIR(info.st_mode):
        return Inspection(State.UNEXPECTED, problems=("path is not a directory",)), {}
    try:
        with os.scandir(directory) as scan:
            entries = sorted(scan, key=lambda entry: entry.name)
    except OSError as error:
        return Inspection(State.UNREADABLE, problems=(f"cannot list directory ({type(error).__name__})",)), {}
    irregular = [entry.name for entry in entries
                 if entry.is_symlink() or not entry.is_file(follow_symlinks=False)]
    if irregular:
        return Inspection(State.UNEXPECTED, problems=(f"non-regular entries {irregular}",)), {}
    contents = {}
    for entry in entries:
        if entry.name not in expected:
            contents[entry.name] = b""   # reported as unexpected; its bytes are never needed
            continue
        try:
            descriptor = os.open(entry.path, _READ_FLAGS)
            with os.fdopen(descriptor, "rb") as handle:
                contents[entry.name] = handle.read()
        except OSError as error:
            return Inspection(State.UNREADABLE,
                              problems=(f"cannot read {entry.name} ({type(error).__name__})",)), {}
    return verify_contents(contents, expected), contents


def inspect_directory(directory: Path, expected: dict[str, str]) -> Inspection:
    return read_directory(directory, expected)[0]
