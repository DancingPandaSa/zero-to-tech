"""Install a trusted research artifact from a distribution source, verified against the Git anchor.

Input:   --source-ref REF (Git tag holding exactly the artifact files) or --source-dir DIR (verified transfer).
Process: verify the anchor is tracked and unmodified; classify the target; read and verify the source;
         stage beside the target; verify the staging copy; rename it into place under an exclusive lock;
         verify the installed copy.
Output:  exit 0 (installed, or already verified and untouched), 1 (refused or failed; target unchanged),
         2 (usage or environment problem). One log line per stage.

Never generates the artifact, never writes into or removes an existing target, and removes only the
staging directory created by this run. Design: docs/deployment/phase-1-artifact-preflight-design.md, 4.1.
"""
import argparse
import fcntl
import os
from pathlib import Path
import shutil
import sys
import tempfile

from deployment._common import (EXIT_FAIL, EXIT_OK, EXIT_USAGE, REPO_ROOT, StageLog, UsageError,
                                anchor_trust_problems, git, head_revision, new_run_id)
from repositories.research_artifact_registry import (ARTIFACTS, AnchorError, ArtifactSpec, Inspection, State,
                                                     expected_hashes, find_spec, read_directory, verify_contents)

FILE_MODE = 0o644
DIRECTORY_MODE = 0o755


class InstallError(Exception):
    """Installation stopped after the source was accepted; the target was not created or changed."""


def _log_files(log: StageLog, stage: str, spec: ArtifactSpec, inspection: Inspection) -> None:
    for check in inspection.files:
        log(stage=stage, artifact=spec.label, file=check.name, status="ok" if check.ok else "mismatch",
            expected=check.expected[:16], actual=(check.actual or "missing")[:16])


def _check_target_path(root: Path, target: Path) -> None:
    """Reject a target outside the repository, or one reached through a symlink or a non-directory."""
    root = root.resolve()
    if not target.resolve().is_relative_to(root):  # resolve() follows any symlink in the chain
        raise UsageError("target resolves outside the repository")
    current = root
    for part in target.relative_to(root).parts[:-1]:
        current = current / part
        if current.is_symlink():
            raise UsageError(f"target path component is a symlink: {current.relative_to(root)}")
        if current.exists() and not current.is_dir():
            raise UsageError(f"target path component is not a directory: {current.relative_to(root)}")


def _fetch_hint(spec: ArtifactSpec) -> str:
    tag = spec.source_ref.removeprefix("refs/tags/")
    return f"fetch it first: git fetch origin tag {tag}"


def read_source_ref(root: Path, ref: str, spec: ArtifactSpec, expected: dict[str, str]) -> tuple[Inspection, dict]:
    """Read blobs from a Git ref whose tree must hold exactly the artifact files as regular (100644) blobs."""
    if not ref or ref.startswith("-") or any(c.isspace() or ord(c) < 32 for c in ref):
        raise UsageError(f"invalid source ref {ref!r}")
    resolved = git(root, "rev-parse", "--verify", "--quiet", ref + "^{tree}")
    if resolved.returncode != 0:
        raise UsageError(f"source ref not found: {ref}; {_fetch_hint(spec)}")
    tree = resolved.stdout.strip()
    listing = git(root, "ls-tree", "-z", tree)
    if listing.returncode != 0:
        raise UsageError(f"cannot list source ref {ref}")
    blobs, irregular = {}, []
    for record in filter(None, listing.stdout.split("\0")):
        meta, name = record.split("\t", 1)
        mode, kind, oid = meta.split(" ")
        if mode != "100644" or kind != "blob":
            irregular.append(f"{name} ({mode} {kind})")
        else:
            blobs[name] = oid
    if irregular:
        return Inspection(State.UNEXPECTED, problems=(f"non-regular entries {sorted(irregular)}",)), {}
    contents = {}
    for name, oid in blobs.items():
        blob = git(root, "cat-file", "blob", oid, binary=True)
        if blob.returncode != 0:
            raise UsageError(f"cannot read {name} from source ref {ref}")
        contents[name] = blob.stdout
    return verify_contents(contents, expected), contents


def _write_file(path: Path, data: bytes) -> None:
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), FILE_MODE)
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fchmod(handle.fileno(), FILE_MODE)   # independent of the caller's umask
        os.fsync(handle.fileno())


def _fsync_directory(path: Path) -> None:
    descriptor = os.open(path, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _stage_and_rename(spec: ArtifactSpec, target: Path, contents: dict[str, bytes],
                      expected: dict[str, str], log: StageLog) -> None:
    """Write a staging copy next to the target (same filesystem), verify it, and rename it into place."""
    staging = Path(tempfile.mkdtemp(prefix=spec.staging_prefix, dir=target.parent))
    log(stage="stage", artifact=spec.label, status="created", staging=staging.name)
    renamed = False
    try:
        for name in sorted(expected):
            _write_file(staging / name, contents[name])
        os.chmod(staging, DIRECTORY_MODE)
        _fsync_directory(staging)
        staged, _ = read_directory(staging, expected)
        if staged.state is not State.VERIFIED:
            _log_files(log, "verify_staging", spec, staged)
            raise InstallError(f"staging copy failed verification ({staged.state.value})")
        log(stage="verify_staging", artifact=spec.label, status="verified", files=len(staged.files))
        # os.rename would silently replace an existing EMPTY directory on POSIX. The exclusive lock held by
        # the caller and this final check are what make "never overwrite" hold.
        if os.path.lexists(target):
            raise InstallError("target appeared before the rename; nothing was replaced")
        os.rename(staging, target)
        renamed = True
        _fsync_directory(target.parent)
    finally:
        if not renamed and staging.is_dir() and staging.parent == target.parent \
                and staging.name.startswith(spec.staging_prefix):
            shutil.rmtree(staging)
            log(stage="cleanup", artifact=spec.label, status="staging_removed", staging=staging.name)


def install(root: Path, spec: ArtifactSpec, *, source_ref: str | None = None, source_dir: Path | None = None,
            dry_run: bool = False, log: StageLog) -> int:
    root = Path(root)
    log(stage="start", artifact=spec.label, revision=head_revision(root)[:12],
        source="ref" if source_ref else "dir", dry_run=str(dry_run).lower())
    problems = anchor_trust_problems(root, spec.anchor)
    if problems:
        raise UsageError("; ".join(problems))
    try:
        expected = expected_hashes(root, spec)
    except AnchorError as error:
        raise UsageError(str(error)) from None
    log(stage="anchor", artifact=spec.label, status="trusted", anchor=spec.anchor, files=len(expected))

    target = root / spec.target
    _check_target_path(root, target)
    current = read_directory(target, expected)[0]
    if current.state is State.VERIFIED:
        log(stage="target", artifact=spec.label, status="already_verified", action="none")
        return EXIT_OK
    if current.state is not State.ABSENT:
        _log_files(log, "target", spec, current)
        log(stage="target", artifact=spec.label, status="refused", state=current.state.value,
            reason="; ".join(current.problems) or "existing target is not the trusted artifact",
            action="none; review the existing directory manually, the installer never replaces it")
        return EXIT_FAIL
    log(stage="target", artifact=spec.label, status="absent")

    if source_ref is not None:
        candidate, contents = read_source_ref(root, source_ref, spec, expected)
    else:
        candidate, contents = read_directory(Path(source_dir), expected)
        if candidate.state is State.ABSENT:
            raise UsageError(f"source directory not found: {source_dir}")
    if candidate.state is not State.VERIFIED:
        _log_files(log, "verify_source", spec, candidate)
        log(stage="verify_source", artifact=spec.label, status="rejected", state=candidate.state.value,
            reason="; ".join(candidate.problems), action="none; the source is not the trusted artifact")
        return EXIT_FAIL
    log(stage="verify_source", artifact=spec.label, status="verified", files=len(candidate.files))
    if dry_run:
        log(stage="dry_run", artifact=spec.label, status="would_install", action="none")
        return EXIT_OK

    target.parent.mkdir(mode=DIRECTORY_MODE, parents=True, exist_ok=True)
    lock = os.open(target.parent, os.O_RDONLY)
    try:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            log(stage="lock", artifact=spec.label, status="busy", action="none; another installer is running")
            return EXIT_FAIL
        current = read_directory(target, expected)[0]   # re-check under the lock
        if current.state is State.VERIFIED:
            log(stage="target", artifact=spec.label, status="already_verified", action="none")
            return EXIT_OK
        if current.state is not State.ABSENT:
            log(stage="target", artifact=spec.label, status="refused", state=current.state.value, action="none")
            return EXIT_FAIL
        try:
            _stage_and_rename(spec, target, contents, expected, log)
        except (InstallError, OSError) as error:
            log(stage="install", artifact=spec.label, status="failed", reason=f"{type(error).__name__}: {error}",
                action="target not created")
            return EXIT_FAIL
    finally:
        os.close(lock)   # closing the descriptor releases the lock

    installed = read_directory(target, expected)[0]
    if installed.state is not State.VERIFIED:
        _log_files(log, "verify_installed", spec, installed)
        log(stage="verify_installed", artifact=spec.label, status="failed", state=installed.state.value,
            action="do not use; review manually (not removed automatically)")
        return EXIT_FAIL
    log(stage="install", artifact=spec.label, status="installed", files=len(installed.files),
        mode_files=oct(FILE_MODE), mode_dir=oct(DIRECTORY_MODE))
    if os.geteuid() == 0:
        log(stage="owner", artifact=spec.label, status="warn", reason="installed as root; files are owned by root")
    return EXIT_OK


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--source-ref", help="Git ref holding exactly the artifact files, e.g. "
                        + ARTIFACTS[0].source_ref)
    source.add_argument("--source-dir", type=Path, help="directory from a verified operator transfer")
    parser.add_argument("--artifact", default=ARTIFACTS[0].label, choices=[spec.label for spec in ARTIFACTS])
    parser.add_argument("--dry-run", action="store_true", help="verify everything, write nothing")
    args = parser.parse_args(argv)
    log = StageLog("install_artifacts", new_run_id())
    try:
        code = install(REPO_ROOT, find_spec(args.artifact), source_ref=args.source_ref,
                       source_dir=args.source_dir, dry_run=args.dry_run, log=log)
    except UsageError as error:
        log(stage="error", status="usage", reason=str(error))
        code = EXIT_USAGE
    log(stage="result", status={EXIT_OK: "ok", EXIT_FAIL: "failed", EXIT_USAGE: "usage_error"}[code], exit=code)
    return code


if __name__ == "__main__":
    sys.exit(main())
