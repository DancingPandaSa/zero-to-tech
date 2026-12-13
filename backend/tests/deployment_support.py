"""Throwaway Git repositories with a synthetic anchor and artifact, for the deployment-tool tests.

Nothing here touches the real repository or the real benchmark. All bytes are synthetic.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess

from deployment._common import StageLog
from repositories.research_artifact_registry import ANOMALY_BENCHMARK_V1

SPEC = ANOMALY_BENCHMARK_V1
GIT_IDENTITY = ("-c", "user.name=test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false",
                "-c", "tag.gpgsign=false")


def git(root: Path, *args: str, input: bytes | None = None) -> bytes:
    return subprocess.run(["git", "-C", str(root), *GIT_IDENTITY, *args], input=input, capture_output=True,
                          check=True).stdout


def encoded(value) -> bytes:
    return (json.dumps(value, indent=2) + "\n").encode()


def artifact_files(observation: float = 1.0) -> dict[str, bytes]:
    """A self-consistent synthetic artifact: manifest.json records the other three files' hashes."""
    files = {"observations.json": encoded({"synthetic": True, "scenarios": [{"value": observation}]}),
             "labels.json": encoded({"synthetic": True, "scenarios": {}}),
             "configurations.json": encoded([{"id": "test"}])}
    files["manifest.json"] = encoded({"synthetic": True,
                                      "files_sha256": {n: hashlib.sha256(b).hexdigest() for n, b in files.items()}})
    return files


GENERATOR = {"backend/research/anomalies/freeze.py": b"# synthetic generator\n"}


def make_repo(root: Path, files: dict[str, bytes] | None = None) -> dict[str, bytes]:
    """Create a committed repository whose anchor pins `files` (default: artifact_files()) and GENERATOR."""
    files = files or artifact_files()
    root.mkdir(parents=True, exist_ok=True)
    for path, data in GENERATOR.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_bytes(data)
    inputs = {SPEC.anchor_prefix + name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
    inputs.update({path: hashlib.sha256(data).hexdigest() for path, data in GENERATOR.items()})
    anchor = root / SPEC.anchor
    anchor.parent.mkdir(parents=True, exist_ok=True)
    anchor.write_bytes(encoded({"synthetic": True, "inputs_sha256": inputs}))
    (root / "backend/repositories").mkdir(parents=True, exist_ok=True)
    (root / "backend/repositories/keep.py").write_bytes(b"")
    (root / ".gitignore").write_text("backend/research/data/\n")
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "fixture")
    return files


def write_dir(directory: Path, files: dict[str, bytes]) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (directory / name).write_bytes(data)
    return directory


def make_tag(root: Path, files: dict[str, bytes], ref: str = SPEC.source_ref,
             modes: dict[str, str] | None = None) -> str:
    """Build an orphan commit holding `files` at the tree root with plumbing only, and tag it."""
    modes = modes or {}
    lines = []
    for name, data in sorted(files.items()):
        oid = git(root, "hash-object", "-w", "--stdin", input=data).decode().strip()
        lines.append(f"{modes.get(name, '100644')} blob {oid}\t{name}\n")
    tree = git(root, "mktree", input="".join(lines).encode()).decode().strip()
    commit = git(root, "commit-tree", tree, "-m", "synthetic artifact").decode().strip()
    git(root, "tag", "-a", ref.removeprefix("refs/tags/"), commit, "-m", "synthetic artifact")
    return commit


def snapshot(root: Path) -> dict[str, tuple]:
    """(size, mtime_ns, mode) of every path under root except .git, to prove a run wrote nothing."""
    result = {}
    for folder, directories, names in os.walk(root):
        directories[:] = [d for d in directories if d != ".git"]
        for name in directories + names:
            path = Path(folder) / name
            info = path.lstat()
            result[str(path.relative_to(root))] = (info.st_size, info.st_mtime_ns, info.st_mode)
    return result


class Capture:
    """A StageLog sink that keeps lines for assertions."""

    def __init__(self, tool: str, root: Path):
        self.lines: list[str] = []
        self.log = StageLog(tool, "0" * 32, stream=self, redact_root=root)

    def write(self, text: str) -> None:
        self.lines += [line for line in text.splitlines() if line]

    def flush(self) -> None:
        pass

    @property
    def text(self) -> str:
        return "\n".join(self.lines)
