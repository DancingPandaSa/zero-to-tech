"""Installer: trusted sources only, atomic, idempotent, never overwrites, cleans only its own staging.

Every test uses a throwaway Git repository in tmp_path; the real repository and benchmark are untouched.
"""
import ast
import fcntl
import os
from pathlib import Path
import stat

import pytest

from deployment import install_artifacts as installer
from deployment._common import EXIT_FAIL, EXIT_OK, EXIT_USAGE, UsageError
from repositories.research_artifact_registry import State, inspect_directory, expected_hashes
from tests.deployment_support import SPEC, Capture, artifact_files, git, make_repo, make_tag, snapshot, write_dir


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    files = make_repo(root)
    return root, files


def target_of(root):
    return root / SPEC.target


def run(root, **kwargs):
    capture = Capture("install_artifacts", root)
    code = installer.install(root, SPEC, log=capture.log, **kwargs)
    return code, capture


def staging_dirs(root):
    parent = target_of(root).parent
    return sorted(p.name for p in parent.iterdir() if p.name.startswith(SPEC.staging_prefix)) if parent.is_dir() else []


# --- successful installs and idempotency ---------------------------------------------------------

def test_installs_verified_source_dir_atomically(repo, tmp_path):
    root, files = repo
    source = write_dir(tmp_path / "transfer", files)
    code, out = run(root, source_dir=source)
    target = target_of(root)
    assert code == EXIT_OK and "status=installed" in out.text
    assert inspect_directory(target, expected_hashes(root, SPEC)).state is State.VERIFIED
    assert stat.S_IMODE(target.stat().st_mode) == 0o755
    assert {stat.S_IMODE((target / n).stat().st_mode) for n in files} == {0o644}
    assert staging_dirs(root) == []
    assert git(root, "status", "--porcelain").decode() == ""     # the target is ignored, nothing else changed


def test_installs_from_tag(repo):
    root, files = repo
    make_tag(root, files)
    code, out = run(root, source_ref=SPEC.source_ref)
    assert code == EXIT_OK and "source=ref" in out.text and "status=installed" in out.text
    assert inspect_directory(target_of(root), expected_hashes(root, SPEC)).state is State.VERIFIED


def test_second_run_is_a_verified_noop(repo, tmp_path):
    root, files = repo
    source = write_dir(tmp_path / "transfer", files)
    assert run(root, source_dir=source)[0] == EXIT_OK
    before = snapshot(target_of(root).parent)
    code, out = run(root, source_dir=source)
    assert code == EXIT_OK and "status=already_verified" in out.text
    assert snapshot(target_of(root).parent) == before


def test_existing_valid_install_ignores_the_source(repo, tmp_path):
    root, files = repo
    write_dir(target_of(root), files)
    before = snapshot(target_of(root))
    code, out = run(root, source_dir=tmp_path / "does-not-exist")
    assert code == EXIT_OK and "already_verified" in out.text and snapshot(target_of(root)) == before


def test_dry_run_writes_nothing(repo, tmp_path):
    root, files = repo
    code, out = run(root, source_dir=write_dir(tmp_path / "transfer", files), dry_run=True)
    assert code == EXIT_OK and "status=would_install" in out.text
    assert not (root / "backend/research/data").exists()


# --- existing invalid installs fail closed and are never replaced ---------------------------------

@pytest.mark.parametrize("prepare, state", [
    (lambda t, f: t.mkdir(parents=True), "INCOMPLETE"),
    (lambda t, f: write_dir(t, {k: v for k, v in f.items() if k != "labels.json"}), "INCOMPLETE"),
    (lambda t, f: write_dir(t, {**f, "observations.json": b"tampered"}), "CORRUPTED"),
    (lambda t, f: write_dir(t, artifact_files(2.0)), "CORRUPTED"),            # self-consistent, untrusted
    (lambda t, f: write_dir(t, {**f, "extra.json": b"{}"}), "UNEXPECTED"),
])
def test_existing_invalid_target_is_refused_and_untouched(repo, tmp_path, prepare, state):
    root, files = repo
    prepare(target_of(root), files)
    before = snapshot(target_of(root).parent)
    code, out = run(root, source_dir=write_dir(tmp_path / "transfer", files))
    assert code == EXIT_FAIL and f"state={state}" in out.text and "never replaces" in out.text
    assert snapshot(target_of(root).parent) == before


# --- untrusted, incomplete or unavailable sources ------------------------------------------------

@pytest.mark.parametrize("make_source, state", [
    (lambda f: {**f, "observations.json": f["observations.json"] + b"x"}, "CORRUPTED"),   # wrong SHA-256
    (lambda f: artifact_files(2.0), "CORRUPTED"),                                     # self-consistent, untrusted
    (lambda f: {k: v for k, v in f.items() if k != "manifest.json"}, "INCOMPLETE"),
    (lambda f: {**f, "README": b"x"}, "UNEXPECTED"),
])
def test_rejected_source_dir_creates_nothing(repo, tmp_path, make_source, state):
    root, files = repo
    code, out = run(root, source_dir=write_dir(tmp_path / "transfer", make_source(files)))
    assert code == EXIT_FAIL and "status=rejected" in out.text and f"state={state}" in out.text
    assert not (root / "backend/research/data").exists()


def test_source_dir_with_symlink_is_rejected(repo, tmp_path):
    root, files = repo
    source = write_dir(tmp_path / "transfer", {k: v for k, v in files.items() if k != "labels.json"})
    (tmp_path / "elsewhere.json").write_bytes(files["labels.json"])
    os.symlink(tmp_path / "elsewhere.json", source / "labels.json")
    code, out = run(root, source_dir=source)
    assert code == EXIT_FAIL and "state=UNEXPECTED" in out.text
    assert not target_of(root).exists()


def test_missing_source_dir_is_a_usage_error(repo, tmp_path):
    root, _ = repo
    with pytest.raises(UsageError, match="source directory not found"):
        run(root, source_dir=tmp_path / "nowhere")


def test_missing_tag_explains_how_to_fetch_it(repo):
    root, _ = repo
    with pytest.raises(UsageError, match="git fetch origin tag research-artifact/anomaly-benchmark/v1"):
        run(root, source_ref=SPEC.source_ref)
    assert not (root / "backend/research/data").exists()


@pytest.mark.parametrize("ref", ["-x", "refs/tags/a b", ""])
def test_invalid_ref_is_a_usage_error(repo, ref):
    root, _ = repo
    with pytest.raises(UsageError, match="invalid source ref"):
        run(root, source_ref=ref)


@pytest.mark.parametrize("files_for_tag, modes, state", [
    (lambda f: {**f, "observations.json": b"other"}, None, "CORRUPTED"),
    (lambda f: artifact_files(2.0), None, "CORRUPTED"),
    (lambda f: {**f, "extra.json": b"{}"}, None, "UNEXPECTED"),
    (lambda f: {k: v for k, v in f.items() if k != "labels.json"}, None, "INCOMPLETE"),
    (lambda f: f, {"labels.json": "120000"}, "UNEXPECTED"),     # symlink entry
    (lambda f: f, {"labels.json": "100755"}, "UNEXPECTED"),     # executable entry
])
def test_untrusted_tag_contents_are_rejected(repo, files_for_tag, modes, state):
    root, files = repo
    make_tag(root, files_for_tag(files), modes=modes)
    code, out = run(root, source_ref=SPEC.source_ref)
    assert code == EXIT_FAIL and f"state={state}" in out.text
    assert not (root / "backend/research/data").exists()


# --- anchor trust and path safety ----------------------------------------------------------------

def test_modified_anchor_is_untrusted(repo, tmp_path):
    root, files = repo
    (root / SPEC.anchor).write_bytes((root / SPEC.anchor).read_bytes() + b"\n")
    with pytest.raises(UsageError, match="anchor differs from HEAD"):
        run(root, source_dir=write_dir(tmp_path / "transfer", files))


def test_untracked_anchor_and_missing_git_are_untrusted(tmp_path):
    files = artifact_files()
    plain = tmp_path / "plain"
    make_repo(plain, files)
    git(plain, "rm", "-q", "--cached", SPEC.anchor)
    with pytest.raises(UsageError, match="not tracked"):
        run(plain, source_dir=write_dir(tmp_path / "t1", files))
    no_git = tmp_path / "nogit"
    no_git.mkdir()
    with pytest.raises(UsageError, match="not a Git checkout"):
        run(no_git, source_dir=write_dir(tmp_path / "t2", files))


def test_symlinked_parent_outside_the_repository_is_refused(repo, tmp_path):
    root, files = repo
    outside = tmp_path / "outside"
    outside.mkdir()
    os.symlink(outside, root / "backend/research/data")
    with pytest.raises(UsageError, match="outside the repository|symlink"):
        run(root, source_dir=write_dir(tmp_path / "transfer", files))
    assert list(outside.iterdir()) == []


def test_symlinked_parent_inside_the_repository_is_refused(repo, tmp_path):
    root, files = repo
    (root / "elsewhere").mkdir()
    os.symlink(root / "elsewhere", root / "backend/research/data")
    with pytest.raises(UsageError, match="symlink"):
        run(root, source_dir=write_dir(tmp_path / "transfer", files))


# --- interruption, concurrency and races ---------------------------------------------------------

def test_rename_failure_leaves_no_target_and_no_staging(repo, tmp_path, monkeypatch):
    root, files = repo
    def failing_rename(src, dst):
        raise OSError("simulated power loss before rename")
    monkeypatch.setattr(installer.os, "rename", failing_rename)
    code, out = run(root, source_dir=write_dir(tmp_path / "transfer", files))
    assert code == EXIT_FAIL and "status=failed" in out.text and "status=staging_removed" in out.text
    assert not target_of(root).exists() and staging_dirs(root) == []


def test_write_failure_midway_cleans_its_own_staging_only(repo, tmp_path, monkeypatch):
    root, files = repo
    target_of(root).parent.mkdir(parents=True)
    leftover = target_of(root).parent / (SPEC.staging_prefix + "from-an-earlier-crash")
    leftover.mkdir()
    real_write, calls = installer._write_file, []
    def flaky_write(path, data):
        calls.append(path.name)
        if len(calls) == 2:
            raise OSError("simulated disk full")
        real_write(path, data)
    monkeypatch.setattr(installer, "_write_file", flaky_write)
    code, _ = run(root, source_dir=write_dir(tmp_path / "transfer", files))
    assert code == EXIT_FAIL and not target_of(root).exists()
    assert staging_dirs(root) == [leftover.name]      # the earlier run's leftover is not ours to delete


def test_install_succeeds_beside_a_leftover_staging_dir(repo, tmp_path):
    root, files = repo
    target_of(root).parent.mkdir(parents=True)
    (target_of(root).parent / (SPEC.staging_prefix + "old")).mkdir()
    assert run(root, source_dir=write_dir(tmp_path / "transfer", files))[0] == EXIT_OK
    assert staging_dirs(root) == [SPEC.staging_prefix + "old"]


def test_concurrent_installer_is_refused(repo, tmp_path):
    root, files = repo
    parent = target_of(root).parent
    parent.mkdir(parents=True)
    holder = os.open(parent, os.O_RDONLY)
    fcntl.flock(holder, fcntl.LOCK_EX)
    try:
        code, out = run(root, source_dir=write_dir(tmp_path / "transfer", files))
    finally:
        os.close(holder)
    assert code == EXIT_FAIL and "status=busy" in out.text and not target_of(root).exists()


def test_target_created_while_waiting_for_the_lock_is_not_replaced(repo, tmp_path, monkeypatch):
    root, files = repo
    real_flock = installer.fcntl.flock
    def flock_then_race(fd, operation):
        real_flock(fd, operation)
        target_of(root).mkdir()          # another process creates an EMPTY target
    monkeypatch.setattr(installer.fcntl, "flock", flock_then_race)
    code, out = run(root, source_dir=write_dir(tmp_path / "transfer", files))
    assert code == EXIT_FAIL and "state=INCOMPLETE" in out.text
    assert list(target_of(root).iterdir()) == [] and staging_dirs(root) == []


def test_empty_target_appearing_before_rename_is_never_replaced(repo, tmp_path):
    """os.rename would silently replace an empty directory; the final existence check must stop it."""
    root, files = repo
    target = target_of(root)
    target.mkdir(parents=True)
    capture = Capture("install_artifacts", root)
    with pytest.raises(installer.InstallError, match="target appeared"):
        installer._stage_and_rename(SPEC, target, files, expected_hashes(root, SPEC), capture.log)
    assert list(target.iterdir()) == [] and staging_dirs(root) == []


# --- logging, CLI and the never-generate guard ---------------------------------------------------

def test_log_lines_carry_run_id_and_no_absolute_paths(repo, tmp_path):
    root, files = repo
    _, out = run(root, source_dir=write_dir(tmp_path / "transfer", files))
    assert out.lines and all(line.endswith("run_id=" + "0" * 32) for line in out.lines)
    assert str(root) not in out.text and str(root.resolve()) not in out.text


def test_installer_never_imports_the_generator():
    tree = ast.parse(Path(installer.__file__).read_text())
    modules = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    modules |= {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    assert not any(m and m.startswith("research") for m in modules)
    assert "freeze" not in Path(installer.__file__).read_text().replace("never", "")


def test_cli_requires_a_source(capsys):
    with pytest.raises(SystemExit) as raised:
        installer.main([])
    assert raised.value.code == EXIT_USAGE


def test_cli_on_this_checkout_leaves_the_real_benchmark_untouched(capsys):
    """The real benchmark is already verified, so even a dry run reports a no-op."""
    from deployment._common import REPO_ROOT
    before = snapshot(REPO_ROOT / SPEC.target)
    assert installer.main(["--source-dir", "/nonexistent", "--dry-run"]) == EXIT_OK
    assert "status=already_verified" in capsys.readouterr().out
    assert snapshot(REPO_ROOT / SPEC.target) == before
