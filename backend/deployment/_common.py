"""Shared pieces of the deployment tools: exit codes, stage logging and Git trust checks."""
from pathlib import Path
import subprocess
import sys
import uuid

EXIT_OK = 0
EXIT_FAIL = 1     # a check or verification failed; nothing unsafe was done
EXIT_USAGE = 2    # bad arguments or an environment problem (no Git, no anchor, source unavailable)

REPO_ROOT = Path(__file__).resolve().parents[2]


class UsageError(Exception):
    """Raised for problems the operator must fix before the tool can judge anything (exit 2)."""


def new_run_id() -> str:
    return uuid.uuid4().hex


def _format(value) -> str:
    text = str(value)
    return '"' + text.replace('"', "'") + '"' if (" " in text or not text) else text


class StageLog:
    """One `key=value` line per stage, ending with the run's correlation ID. Never pass secrets here.

    The repository's absolute path is rewritten to `$REPO` in every value (for example inside exception
    text), so log lines never reveal where the checkout lives on a server.
    """

    def __init__(self, tool: str, run_id: str, stream=None, redact_root: Path = REPO_ROOT):
        self.tool, self.run_id, self.stream = tool, run_id, stream
        self._roots = sorted({str(Path(redact_root)), str(Path(redact_root).resolve())}, key=len, reverse=True)

    def _redact(self, value) -> str:
        text = str(value)
        for root in self._roots:
            text = text.replace(root, "$REPO")
        return text

    def __call__(self, **fields) -> None:
        line = " ".join(f"{key}={_format(self._redact(value))}" for key, value in fields.items())
        print(f"tool={self.tool} {line} run_id={self.run_id}", file=self.stream or sys.stdout, flush=True)


def git(root: Path, *args: str, binary: bool = False) -> subprocess.CompletedProcess:
    """Run a read-only Git command in root. Raises UsageError when Git itself is unavailable."""
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=False,
                              text=not binary, timeout=60)
    except FileNotFoundError:
        raise UsageError("git is not installed or not on PATH") from None
    except subprocess.TimeoutExpired:
        raise UsageError(f"git {args[0]} timed out") from None


def anchor_trust_problems(root: Path, anchor: str) -> list[str]:
    """Empty when root is a Git checkout and the anchor is tracked and identical to HEAD."""
    top = git(root, "rev-parse", "--show-toplevel")
    if top.returncode != 0:
        return ["not a Git checkout: the trusted anchor cannot be established"]
    if Path(top.stdout.strip()).resolve() != Path(root).resolve():
        return ["the Git top level is not the repository root"]
    if git(root, "ls-files", "--error-unmatch", "--", anchor).returncode != 0:
        return [f"anchor is not tracked by Git: {anchor}"]
    if git(root, "diff", "--quiet", "HEAD", "--", anchor).returncode != 0:
        return [f"anchor differs from HEAD: {anchor}"]
    return []


def head_revision(root: Path) -> str:
    result = git(root, "rev-parse", "HEAD")
    return result.stdout.strip() if result.returncode == 0 else "unknown"
