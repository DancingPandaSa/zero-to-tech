"""Read-only deployment gate: run before a release or a restart; exit 1 blocks it.

Input:   the repository this module belongs to; optional --env-file (default backend/.env); optional --full.
Process: checks P1-P9 (design section 4.2). Each check is isolated: an exception inside one check is
         reported as that check's FAIL with its type and message, never swallowed.
Output:  one log line per check (PASS, WARN, FAIL or NOT_RUN) and a RESULT line.
         Exit 0 when no check FAILs (warnings do not block), 1 when any check FAILs.

Writes nothing, does not contact the running service, and never prints environment values.
Peak memory is about 200 MB; do not run it alongside `next build` on a small server.
"""
import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

from deployment._common import EXIT_FAIL, EXIT_OK, REPO_ROOT, StageLog, UsageError, anchor_trust_problems, git, \
    head_revision, new_run_id
from repositories.research_artifact_registry import ARTIFACTS, ANOMALY_BENCHMARK_V1, State, expected_hashes, \
    inspect_directory

# Tracked changes here block a release: these folders hold the anchors, the frozen research inputs and
# outputs, and the code that loads them.
TRACKED_CLEAN = ("docs/surveillance", "backend/data", "backend/research/anomalies", "backend/repositories")
# Untracked files also block here, because the Phase 5.x manifests hash every file in these folders.
PINNED = ("docs/surveillance", "backend/data", "backend/research/anomalies")
GENERATOR_PREFIX = "backend/research/anomalies/"
FULL_CHECK_TIMEOUT_SECONDS = 600

PASS, WARN, FAIL, NOT_RUN = "PASS", "WARN", "FAIL", "NOT_RUN"


@dataclass(frozen=True)
class Result:
    check: str
    status: str
    detail: str


class RuntimeProbe:
    """Loads through the application's own code, so preflight sees what the service will see.

    Bound to the checkout this module belongs to. Tests replace it with a fake.
    """

    def benchmark_manifest_sha256(self) -> str:
        from repositories import research_lab_repository as repository
        repository.clear_cache()
        provenance = repository.benchmark_provenance()
        return next(item["sha256"] for item in provenance if item["artifact"].endswith("/manifest.json"))

    def tracked_artifact_keys(self) -> list[str]:
        from repositories import research_lab_repository as repository
        for key in repository.FILES:
            repository.artifact(key)
        return sorted(repository.FILES)

    def generator_load(self) -> None:
        from research.anomalies.freeze import load
        load()   # checks the generator sources against the benchmark's recorded hashes

    def startup_data(self) -> list[str]:
        from dependencies import get_analysis_service
        from repositories.research_repository import load_covidpred_metrics
        from repositories.surveillance_repository import SurveillanceRepository
        get_analysis_service()   # the same validation main.py runs at start-up: knowledge and registry
        load_covidpred_metrics()
        SurveillanceRepository.load()
        return ["knowledge", "model_registry", "covidpred_metrics", "surveillance"]

    def full_check(self, root: Path) -> tuple[bool, str]:
        try:
            completed = subprocess.run([sys.executable, "-m", "research.anomalies", "--check"],
                                       cwd=Path(root) / "backend", capture_output=True, text=True,
                                       timeout=FULL_CHECK_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            return False, f"research.anomalies --check timed out after {FULL_CHECK_TIMEOUT_SECONDS} s"
        match = re.search(r"PASS: (\d+) controlled-benchmark artifacts; mode=check", completed.stdout)
        if completed.returncode == 0 and match:
            return True, f"research.anomalies --check reproduced {match.group(1)} outputs byte for byte"
        last = (completed.stderr.strip().splitlines() or ["no output"])[-1]
        return False, f"research.anomalies --check exit={completed.returncode}: {last}"


def check_git(root: Path) -> Result:
    problems = anchor_trust_problems(root, ANOMALY_BENCHMARK_V1.anchor)
    if problems:
        return Result("P1", FAIL, "; ".join(problems))
    status = git(root, "status", "--porcelain", "--untracked-files=all", "--", *TRACKED_CLEAN)
    if status.returncode != 0:
        return Result("P1", FAIL, "git status failed")
    blocking = []
    for line in filter(None, status.stdout.splitlines()):
        path = line[3:]
        if not line.startswith("??") or path.startswith(tuple(p + "/" for p in PINNED)):
            blocking.append(path)
    if blocking:
        return Result("P1", FAIL, f"changes in protected folders: {sorted(blocking)[:10]}")
    return Result("P1", PASS, f"HEAD {head_revision(root)[:12]}; anchor tracked and unmodified; protected folders clean")


def check_artifacts(root: Path) -> list[Result]:
    results = []
    for spec in ARTIFACTS:
        try:
            expected = expected_hashes(root, spec)
        except ValueError as error:
            results.append(Result("P2", FAIL, f"{spec.label}: {error}"))
            continue
        inspection = inspect_directory(Path(root) / spec.target, expected)
        if inspection.state is State.VERIFIED:
            results.append(Result("P2", PASS, f"{spec.label}: VERIFIED, {len(inspection.files)} files match the anchor"))
            continue
        bad = [f"{c.name} expected={c.expected[:16]} actual={(c.actual or 'missing')[:16]}"
               for c in inspection.files if not c.ok]
        remedy = ("install it: python -m deployment.install_artifacts --source-ref " + spec.source_ref
                  if inspection.state is State.ABSENT else "review the directory; the installer never replaces it")
        results.append(Result("P2", FAIL, f"{spec.label}: {inspection.state.value}; "
                              f"{'; '.join(inspection.problems + tuple(bad)) or 'not present'}; {remedy}"))
    return results


def check_generator_sources(root: Path, probe: RuntimeProbe) -> Result:
    anchor = json.loads((Path(root) / ANOMALY_BENCHMARK_V1.anchor).read_text(encoding="utf-8"))["inputs_sha256"]
    pinned = {path: digest for path, digest in anchor.items() if path.startswith(GENERATOR_PREFIX)}
    folder = Path(root) / GENERATOR_PREFIX
    actual = {f"{GENERATOR_PREFIX}{p.name}": hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.glob("*.py"))}
    if sorted(actual) != sorted(pinned):
        return Result("P3", FAIL, f"generator file set differs from the anchor: added "
                      f"{sorted(set(actual) - set(pinned))}, missing {sorted(set(pinned) - set(actual))}")
    changed = sorted(path for path in pinned if actual[path] != pinned[path])
    if changed:
        return Result("P3", FAIL, f"generator sources differ from the anchor (incompatible with the frozen artifact): {changed}")
    probe.generator_load()
    return Result("P3", PASS, f"{len(pinned)} generator sources match the anchor; freeze.load() accepted the benchmark")


def check_runtime_load(root: Path, probe: RuntimeProbe) -> Result:
    expected = expected_hashes(root, ANOMALY_BENCHMARK_V1)["manifest.json"]
    loaded = probe.benchmark_manifest_sha256()
    if loaded != expected:
        return Result("P4", FAIL, f"runtime loaded benchmark manifest {loaded[:16]}, anchor requires {expected[:16]} "
                      "(a self-consistent but untrusted benchmark)")
    keys = probe.tracked_artifact_keys()
    return Result("P4", PASS, f"runtime loader accepted the benchmark (manifest {loaded[:16]}) and {len(keys)} tracked artifacts")


def check_startup_data(probe: RuntimeProbe) -> Result:
    return Result("P5", PASS, "loaded: " + ", ".join(probe.startup_data()))


def effective_environment(env_file: Path) -> dict[str, str]:
    """What uvicorn --env-file would give the app: file values, with the process environment winning."""
    from dotenv import dotenv_values
    environment = {key: value for key, value in dotenv_values(env_file).items() if value is not None} \
        if env_file.is_file() else {}
    environment.update(os.environ)
    return environment


def check_history(env_file: Path) -> Result:
    from config import ConfigError, history_enabled
    try:
        enabled = history_enabled(effective_environment(env_file))
    except ConfigError:
        return Result("P6", FAIL, "HISTORY_ENABLED has an invalid value; History cannot be confirmed disabled (value not shown)")
    if enabled:
        return Result("P6", FAIL, "History is enabled in the effective environment; it must stay disabled")
    source = "env file and process environment" if env_file.is_file() else "process environment (no env file; defaults apply)"
    return Result("P6", PASS, f"History disabled ({source}); systemd Environment= lines are not visible here, "
                  "the direct smoke test confirms the running service")


def check_leftover_staging(root: Path) -> Result:
    leftovers = []
    for spec in ARTIFACTS:
        parent = (Path(root) / spec.target).parent
        if parent.is_dir():
            leftovers += [p.name for p in parent.iterdir() if p.name.startswith(spec.staging_prefix)]
    if leftovers:
        return Result("P7", WARN, f"leftover staging directories {sorted(leftovers)} (runtime unaffected); "
                      "remove them after review")
    return Result("P7", PASS, "no leftover staging directories")


def check_env_permissions(env_file: Path) -> Result:
    if not env_file.is_file():
        return Result("P8", PASS, "no env file")
    mode = stat.S_IMODE(env_file.stat().st_mode)
    if mode & 0o077:
        return Result("P8", WARN, f"env file mode {oct(mode)} is readable by group or others; 0600 recommended")
    return Result("P8", PASS, f"env file mode {oct(mode)}")


def check_full(root: Path, probe: RuntimeProbe, full: bool) -> Result:
    if not full:
        return Result("P9", NOT_RUN, "optional; --full (research.anomalies --check) is recommended on every release")
    ok, detail = probe.full_check(root)
    return Result("P9", PASS if ok else FAIL, detail)


def _isolated(check_id: str, function, *args) -> list[Result]:
    try:
        result = function(*args)
    except UsageError as error:
        return [Result(check_id, FAIL, str(error))]
    except Exception as error:   # reported as this check's FAIL; the remaining checks still run
        return [Result(check_id, FAIL, f"{type(error).__name__}: {error}")]
    return result if isinstance(result, list) else [result]


def run(root: Path, env_file: Path, full: bool, probe: RuntimeProbe, log: StageLog) -> int:
    root = Path(root)
    log(stage="start", revision=head_revision(root)[:12], full=str(full).lower())
    results = []
    results += _isolated("P1", check_git, root)
    results += _isolated("P2", check_artifacts, root)
    results += _isolated("P3", check_generator_sources, root, probe)
    results += _isolated("P4", check_runtime_load, root, probe)
    results += _isolated("P5", check_startup_data, probe)
    results += _isolated("P6", check_history, env_file)
    results += _isolated("P7", check_leftover_staging, root)
    results += _isolated("P8", check_env_permissions, env_file)
    results += _isolated("P9", check_full, root, probe, full)
    for result in results:
        log(stage="check", check=result.check, status=result.status, detail=result.detail)
    counts = {status: sum(r.status == status for r in results) for status in (PASS, WARN, FAIL, NOT_RUN)}
    verdict = "BLOCKED" if counts[FAIL] else "PASS"
    log(stage="result", status=verdict, passed=counts[PASS], warnings=counts[WARN], failed=counts[FAIL],
        not_run=counts[NOT_RUN])
    return EXIT_FAIL if counts[FAIL] else EXIT_OK


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--env-file", type=Path, default=REPO_ROOT / "backend/.env",
                        help="the file uvicorn loads with --env-file (default: backend/.env)")
    parser.add_argument("--full", action="store_true",
                        help="also run research.anomalies --check (about 3 s, 135 MB; recommended every release)")
    args = parser.parse_args(argv)
    return run(REPO_ROOT, args.env_file, args.full, RuntimeProbe(), StageLog("preflight", new_run_id()))


if __name__ == "__main__":
    sys.exit(main())
