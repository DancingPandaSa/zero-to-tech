"""Registry: anchor reading and the six artifact states (design section 2.3). Synthetic fixtures only."""
import hashlib
import json
import os

import pytest

from deployment._common import REPO_ROOT
from repositories.research_artifact_registry import (ANOMALY_BENCHMARK_V1, ARTIFACTS, AnchorError, State,
                                                     expected_hashes, find_spec, inspect_directory, verify_contents)
from tests.deployment_support import SPEC, artifact_files, encoded, make_repo, write_dir


@pytest.fixture
def repo(tmp_path):
    files = make_repo(tmp_path / "repo")
    return tmp_path / "repo", files


def test_real_anchor_pins_the_trusted_benchmark():
    expected = expected_hashes(REPO_ROOT, ANOMALY_BENCHMARK_V1)
    assert {name: digest[:16] for name, digest in expected.items()} == {
        "configurations.json": "c1f5597452f6966f", "labels.json": "9dd005f835648375",
        "manifest.json": "cbcdf7a0ff27b833", "observations.json": "a890aad33dee3f79"}


def test_spec_lookup_and_registry():
    assert ARTIFACTS == (ANOMALY_BENCHMARK_V1,)
    assert find_spec("anomaly-benchmark/v1") is ANOMALY_BENCHMARK_V1
    assert ANOMALY_BENCHMARK_V1.source_ref == "refs/tags/research-artifact/anomaly-benchmark/v1"
    with pytest.raises(KeyError):
        find_spec("anomaly-benchmark/v2")


def test_expected_hashes_come_from_the_anchor(repo):
    root, files = repo
    assert expected_hashes(root, SPEC) == {n: hashlib.sha256(b).hexdigest() for n, b in files.items()}


@pytest.mark.parametrize("content, message", [
    (None, "anchor missing"),
    (b"{not json", "anchor unreadable"),
    (encoded({"outputs_sha256": {}}), "no 'inputs_sha256' table"),
    (encoded({"inputs_sha256": {SPEC.anchor_prefix + "manifest.json": "0" * 64}}), "registry expects"),
    (encoded({"inputs_sha256": {SPEC.anchor_prefix + n: "XYZ" for n in SPEC.files}}), "malformed SHA-256"),
])
def test_anchor_errors(tmp_path, content, message):
    if content is not None:
        (tmp_path / SPEC.anchor).parent.mkdir(parents=True)
        (tmp_path / SPEC.anchor).write_bytes(content)
    with pytest.raises(AnchorError, match=message):
        expected_hashes(tmp_path, SPEC)


def _expected(files):
    return {n: hashlib.sha256(b).hexdigest() for n, b in files.items()}


def test_absent_and_verified(tmp_path):
    files = artifact_files()
    assert inspect_directory(tmp_path / "missing", _expected(files)).state is State.ABSENT
    result = inspect_directory(write_dir(tmp_path / "v1", files), _expected(files))
    assert result.state is State.VERIFIED and all(c.ok for c in result.files) and len(result.files) == 4


def test_empty_and_partial_directories_are_incomplete(tmp_path):
    files = artifact_files()
    (tmp_path / "empty").mkdir()
    assert inspect_directory(tmp_path / "empty", _expected(files)).state is State.INCOMPLETE
    partial = {k: v for k, v in files.items() if k != "labels.json"}
    result = inspect_directory(write_dir(tmp_path / "partial", partial), _expected(files))
    assert result.state is State.INCOMPLETE and "labels.json" in result.problems[0]


@pytest.mark.parametrize("mutate", [
    lambda f: {**f, "observations.json": f["observations.json"] + b" "},     # one byte appended
    lambda f: {**f, "manifest.json": f["manifest.json"][:20]},              # truncated manifest
])
def test_changed_bytes_are_corrupted(tmp_path, mutate):
    files = artifact_files()
    result = inspect_directory(write_dir(tmp_path / "v1", mutate(files)), _expected(files))
    assert result.state is State.CORRUPTED


def test_self_consistent_untrusted_manifest_is_corrupted(tmp_path):
    """Audit fault scenario 7: altered data with a recomputed manifest must still be rejected."""
    trusted, altered = artifact_files(1.0), artifact_files(2.0)
    manifest = json.loads(altered["manifest.json"])
    assert manifest["files_sha256"]["observations.json"] == hashlib.sha256(altered["observations.json"]).hexdigest()
    result = inspect_directory(write_dir(tmp_path / "v1", altered), _expected(trusted))
    assert result.state is State.CORRUPTED
    assert {c.name for c in result.files if not c.ok} == {"manifest.json", "observations.json"}


def test_extra_entries_symlinks_and_wrong_types_are_unexpected(tmp_path):
    files, expected = artifact_files(), _expected(artifact_files())
    extra = write_dir(tmp_path / "extra", {**files, "notes.json": b"{}"})
    assert inspect_directory(extra, expected).state is State.UNEXPECTED
    nested = write_dir(tmp_path / "nested", files)
    (nested / "sub").mkdir()
    assert inspect_directory(nested, expected).state is State.UNEXPECTED
    linked = write_dir(tmp_path / "linked", {k: v for k, v in files.items() if k != "labels.json"})
    (tmp_path / "outside.json").write_bytes(files["labels.json"])
    os.symlink(tmp_path / "outside.json", linked / "labels.json")
    assert inspect_directory(linked, expected).state is State.UNEXPECTED
    real = write_dir(tmp_path / "real", files)
    os.symlink(real, tmp_path / "alias")
    assert inspect_directory(tmp_path / "alias", expected).problems == ("path is a symlink",)
    (tmp_path / "plain").write_bytes(b"")
    assert inspect_directory(tmp_path / "plain", expected).state is State.UNEXPECTED


@pytest.mark.skipif(os.geteuid() == 0, reason="root can read mode-000 files")
def test_unreadable_file(tmp_path):
    files = artifact_files()
    folder = write_dir(tmp_path / "v1", files)
    (folder / "labels.json").chmod(0)
    try:
        assert inspect_directory(folder, _expected(files)).state is State.UNREADABLE
    finally:
        (folder / "labels.json").chmod(0o644)


def test_in_memory_candidates_use_the_same_rules():
    files, expected = artifact_files(), _expected(artifact_files())
    assert verify_contents(files, expected).state is State.VERIFIED
    assert verify_contents({**files, "x": b""}, expected).state is State.UNEXPECTED
    assert verify_contents({}, expected).state is State.INCOMPLETE
