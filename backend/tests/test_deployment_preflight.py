"""Preflight: blocking failures vs warnings, History, secrets never printed, and strictly read-only."""
import pytest

from deployment import preflight
from deployment._common import EXIT_FAIL, EXIT_OK, REPO_ROOT
from repositories.research_artifact_registry import ANOMALY_BENCHMARK_V1, expected_hashes
from tests.deployment_support import SPEC, Capture, artifact_files, git, make_repo, snapshot, write_dir


class FakeProbe:
    """Stands in for the application loaders so the synthetic repository can be checked."""

    def __init__(self, root, **overrides):
        self.root, self.overrides = root, overrides

    def _maybe(self, name, default):
        value = self.overrides.get(name, default)
        if isinstance(value, Exception):
            raise value
        return value

    def benchmark_manifest_sha256(self):
        return self._maybe("manifest", expected_hashes(self.root, SPEC)["manifest.json"])

    def tracked_artifact_keys(self):
        return self._maybe("keys", ["daily", "traces"])

    def generator_load(self):
        self._maybe("generator", None)

    def startup_data(self):
        return self._maybe("startup", ["knowledge", "model_registry"])

    def full_check(self, root):
        return self._maybe("full_result", (True, "reproduced 94 outputs"))


@pytest.fixture(autouse=True)
def no_history_env(monkeypatch):
    monkeypatch.delenv("HISTORY_ENABLED", raising=False)


@pytest.fixture
def installed(tmp_path):
    root = tmp_path / "repo"
    files = make_repo(root)
    write_dir(root / SPEC.target, files)
    return root


def run(root, env_file=None, full=False, **probe):
    capture = Capture("preflight", root)
    code = preflight.run(root, env_file or root / "backend/.env", full, FakeProbe(root, **probe), capture.log)
    return code, capture


def status_of(capture, check):
    line = next(l for l in capture.lines if f"check={check} " in l)
    return line.split("status=")[1].split()[0]


def test_all_checks_pass_and_optional_full_is_not_counted_as_passed(installed):
    code, out = run(installed)
    assert code == EXIT_OK
    assert [status_of(out, f"P{i}") for i in range(1, 10)] == ["PASS"] * 8 + ["NOT_RUN"]
    assert "status=PASS passed=8 warnings=0 failed=0 not_run=1" in out.text
    assert "recommended on every release" in out.text


def test_full_check_pass_and_fail(installed):
    assert run(installed, full=True)[0] == EXIT_OK
    code, out = run(installed, full=True, full_result=(False, "Reproducibility mismatch: results.json"))
    assert code == EXIT_FAIL and status_of(out, "P9") == "FAIL" and "Reproducibility mismatch" in out.text


def test_missing_artifact_blocks_with_the_install_remedy(tmp_path):
    root = tmp_path / "repo"
    make_repo(root)
    code, out = run(root)
    assert code == EXIT_FAIL and status_of(out, "P2") == "FAIL"
    assert "ABSENT" in out.text and "install_artifacts --source-ref refs/tags/research-artifact/anomaly-benchmark/v1" in out.text
    assert "status=BLOCKED" in out.text


@pytest.mark.parametrize("files, state", [
    (lambda f: {k: v for k, v in f.items() if k != "labels.json"}, "INCOMPLETE"),
    (lambda f: {**f, "observations.json": b"bad"}, "CORRUPTED"),
    (lambda f: artifact_files(2.0), "CORRUPTED"),                       # self-consistent, untrusted
    (lambda f: {**f, "x.json": b"{}"}, "UNEXPECTED"),
])
def test_invalid_artifact_blocks(tmp_path, files, state):
    root = tmp_path / "repo"
    trusted = make_repo(root)
    write_dir(root / SPEC.target, files(trusted))
    code, out = run(root)
    assert code == EXIT_FAIL and status_of(out, "P2") == "FAIL" and state in out.text


def test_runtime_serving_an_untrusted_manifest_blocks(installed):
    code, out = run(installed, manifest="f" * 64)
    assert code == EXIT_FAIL and status_of(out, "P4") == "FAIL" and "self-consistent but untrusted" in out.text


def test_tracked_change_in_protected_folder_blocks(installed):
    (installed / SPEC.anchor).write_bytes((installed / SPEC.anchor).read_bytes() + b" ")
    code, out = run(installed)
    assert code == EXIT_FAIL and status_of(out, "P1") == "FAIL"


def test_untracked_file_in_pinned_folder_blocks_but_not_elsewhere(installed):
    (installed / "backend/repositories/new_module.py").write_text("")
    assert run(installed)[0] == EXIT_OK
    (installed / "docs/surveillance/phase-5.4/stray.json").write_text("{}")
    code, out = run(installed)
    assert code == EXIT_FAIL and status_of(out, "P1") == "FAIL" and "stray.json" in out.text


def test_not_a_git_checkout_blocks(tmp_path):
    root = tmp_path / "plain"
    make_repo(root)
    git(root, "rm", "-q", "--cached", SPEC.anchor)
    code, out = run(root)
    assert code == EXIT_FAIL and "not tracked" in out.text


@pytest.mark.parametrize("change", ["edit", "add"])
def test_generator_change_is_incompatible(installed, change):
    folder = installed / "backend/research/anomalies"
    if change == "edit":
        (folder / "freeze.py").write_text("# changed\n")
    else:
        (folder / "extra.py").write_text("")
    code, out = run(installed)
    assert code == EXIT_FAIL and status_of(out, "P3") == "FAIL"


def test_a_failing_check_is_isolated_and_reported(installed):
    code, out = run(installed, startup=ValueError("knowledge file invalid"))
    assert code == EXIT_FAIL and status_of(out, "P5") == "FAIL" and "ValueError: knowledge file invalid" in out.text
    assert status_of(out, "P6") == "PASS"          # later checks still ran


@pytest.mark.parametrize("content, expected", [
    ("HISTORY_ENABLED=true\n", "FAIL"),
    ("HISTORY_ENABLED=1\n", "FAIL"),
    ("HISTORY_ENABLED=false\n", "PASS"),
    ("", "PASS"),
    ("HISTORY_ENABLED=perhaps\n", "FAIL"),
])
def test_history_from_env_file(installed, content, expected):
    env = installed / "backend/.env"
    env.write_text(content)
    env.chmod(0o600)
    code, out = run(installed, env_file=env)
    assert status_of(out, "P6") == expected and (code == EXIT_FAIL) == (expected == "FAIL")


def test_process_environment_wins_like_uvicorn(installed, monkeypatch):
    env = installed / "backend/.env"
    env.write_text("HISTORY_ENABLED=false\n")
    env.chmod(0o600)
    monkeypatch.setenv("HISTORY_ENABLED", "true")
    code, out = run(installed, env_file=env)
    assert code == EXIT_FAIL and status_of(out, "P6") == "FAIL"


def test_secret_values_are_never_printed(installed):
    env = installed / "backend/.env"
    env.write_text("HISTORY_ENABLED=sentinel-history-value\nHISTORY_PEPPER=sentinel-pepper-value\n")
    _, out = run(installed, env_file=env)
    assert "sentinel" not in out.text


def test_insecure_env_permissions_warn_without_blocking(installed):
    env = installed / "backend/.env"
    env.write_text("")
    env.chmod(0o644)
    code, out = run(installed, env_file=env)
    assert code == EXIT_OK and status_of(out, "P8") == "WARN" and "warnings=1" in out.text
    env.chmod(0o600)
    assert status_of(run(installed, env_file=env)[1], "P8") == "PASS"


def test_leftover_staging_warns_without_blocking(installed):
    (installed / SPEC.target).parent.joinpath(SPEC.staging_prefix + "abc").mkdir()
    code, out = run(installed)
    assert code == EXIT_OK and status_of(out, "P7") == "WARN"


def test_preflight_is_read_only(installed):
    env = installed / "backend/.env"
    env.write_text("HISTORY_ENABLED=false\n")
    before = snapshot(installed)
    run(installed, env_file=env, full=True)
    assert snapshot(installed) == before


def test_no_absolute_paths_in_output(installed):
    _, out = run(installed)
    assert str(installed) not in out.text and str(installed.resolve()) not in out.text


# --- the real loaders on this checkout (requires the trusted benchmark, like the existing suite) ----

def test_real_probe_matches_the_anchor():
    probe = preflight.RuntimeProbe()
    assert probe.benchmark_manifest_sha256() == expected_hashes(REPO_ROOT, ANOMALY_BENCHMARK_V1)["manifest.json"]
    assert len(probe.tracked_artifact_keys()) == 10
    probe.generator_load()
    assert probe.startup_data() == ["knowledge", "model_registry", "covidpred_metrics", "surveillance"]


def test_real_checks_on_this_checkout():
    assert preflight.check_artifacts(REPO_ROOT)[0].status == preflight.PASS
    assert preflight.check_generator_sources(REPO_ROOT, preflight.RuntimeProbe()).status == preflight.PASS
    assert preflight.check_runtime_load(REPO_ROOT, preflight.RuntimeProbe()).status == preflight.PASS
