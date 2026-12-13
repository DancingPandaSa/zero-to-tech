"""Content-level HTTP smoke test with explicit direct and public expectations (GET only, no user text).

Input:   BASE_URL (origin only, e.g. http://127.0.0.1:8000), --mode direct|public, optional --content.
Process: 12 checks (catalog, anchor, four Research Lab sections, Symptom Watch, outcomes, knowledge,
         research notes, History, no .env); --content adds 3 anomaly comparisons against the committed
         research (5 assertions each). There is no SKIP: every check passes or fails with a reason.
Output:  one line per check and a RESULT line. Exit 0 only when every planned check passed.

History is checked at the layer each mode reaches:
  direct  the backend itself answers 200 with status=disabled;
  public  Nginx answers 403 before the backend. A 200 here means the proxy rule is gone and FAILS.
A public-mode run from the server is a server-originated domain test, never external browser acceptance.
"""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import socket
import sys
from urllib import error as urlerror, parse, request as urlrequest

from deployment._common import EXIT_FAIL, EXIT_OK, EXIT_USAGE, REPO_ROOT, StageLog, UsageError, new_run_id
from repositories.research_artifact_registry import ANOMALY_BENCHMARK_V1, expected_hashes

EXPECTED_SCENARIOS = 22
EXPECTED_CONFIGURATIONS = 8
SECTIONS = ("explorer", "baseline", "time-machine", "anomaly")
CONTENT_CASES = (("evaluation-spike", "z_w14_h2"), ("evaluation-gradual", "ewma_w28_l02"),
                 ("development-missing_period", "cusum_w28_k05_h4"))
MODES = ("direct", "public")
BASE_CHECKS = 12


@dataclass(frozen=True)
class Response:
    status: int | None
    body: object = None
    error: str | None = None      # connection-level failure; status is None
    malformed: bool = False       # the body was not valid JSON


class CheckFailure(Exception):
    pass


def validate_base(base: str) -> str:
    parts = parse.urlsplit(base)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username or parts.password \
            or parts.path not in ("", "/") or parts.query or parts.fragment:
        raise UsageError("BASE_URL must be an origin such as http://127.0.0.1:8000 (no path, query or credentials)")
    return f"{parts.scheme}://{parts.netloc}"


def http_get(base: str, path: str, timeout: float, request_id: str) -> Response:
    req = urlrequest.Request(base + path, method="GET",
                             headers={"Accept": "application/json", "X-Request-ID": request_id})
    try:
        with urlrequest.urlopen(req, timeout=timeout) as reply:
            status, raw = reply.status, reply.read()
    except urlerror.HTTPError as reply:
        status, raw = reply.code, reply.read()
    except (urlerror.URLError, TimeoutError, socket.timeout, ConnectionError, OSError) as failure:
        reason = getattr(failure, "reason", failure)
        return Response(None, error=f"connection failed ({type(reason).__name__}: {reason})")
    try:
        return Response(status, json.loads(raw) if raw else None)
    except ValueError:
        return Response(status, malformed=True)


def _json_ok(response: Response, path: str) -> object:
    if response.error:
        raise CheckFailure(f"{path}: {response.error}")
    if response.status != 200:
        raise CheckFailure(f"{path}: HTTP {response.status}, expected 200")
    if response.malformed or response.body is None:
        raise CheckFailure(f"{path}: response is not valid JSON")
    return response.body


def build_checks(fetch, mode: str, root: Path, content: bool) -> list:
    """Return [(name, function)]; each function returns a detail string or raises CheckFailure."""
    cache = {}

    def catalog():
        if "catalog" not in cache:
            cache["catalog"] = _json_ok(fetch("/api/research/lab/catalog"), "/api/research/lab/catalog")
        return cache["catalog"]

    def catalog_available():
        body = catalog()
        sections = body["data"]["section_availability"]
        unavailable = sorted(name for name, value in sections.items() if value["status"] != "available")
        scenarios, configurations = len(body["data"]["scenarios"]), len(body["data"]["method_configurations"])
        if body["metadata"]["availability"] != "available" or unavailable:
            raise CheckFailure(f"availability={body['metadata']['availability']} unavailable sections={unavailable}")
        if (scenarios, configurations) != (EXPECTED_SCENARIOS, EXPECTED_CONFIGURATIONS):
            raise CheckFailure(f"{scenarios} scenarios and {configurations} configurations, expected "
                               f"{EXPECTED_SCENARIOS} and {EXPECTED_CONFIGURATIONS}")
        return f"available; {scenarios} scenarios; {configurations} configurations"

    def benchmark_anchor():
        anchor = expected_hashes(root, ANOMALY_BENCHMARK_V1)["manifest.json"]
        served = [p["sha256"] for p in catalog()["metadata"]["provenance"] if p["artifact"].endswith("benchmark-v1/manifest.json")]
        if served != [anchor]:
            raise CheckFailure(f"served benchmark manifest {[s[:16] for s in served]}, anchor {anchor[:16]}")
        return f"provenance manifest {anchor[:16]} matches the Git anchor"

    def section(name):
        def check():
            path = f"/api/research/lab/{name}"
            body = _json_ok(fetch(path), path)
            if body["metadata"]["availability"] != "available" or not body["data"]:
                raise CheckFailure(f"availability={body['metadata']['availability']}")
            return "available"
        return check

    def keyed(path, test, label):
        def check():
            body = _json_ok(fetch(path), path)
            if not test(body):
                raise CheckFailure(f"{path}: {label} missing")
            return f"{label} present"
        return check

    def history():
        path = "/api/history/session"
        response = fetch(path)
        if response.error:
            raise CheckFailure(f"{path}: {response.error}")
        if mode == "direct":
            if response.status == 200 and isinstance(response.body, dict) and response.body.get("status") == "disabled":
                return "backend 200 status=disabled"
            raise CheckFailure(f"expected backend 200 status=disabled, got HTTP {response.status}")
        if response.status == 403:
            return "proxy 403 (History blocked before the backend)"
        if response.status == 200:
            raise CheckFailure("HTTP 200 reached the backend: the Nginx /api/history rule appears to be missing")
        raise CheckFailure(f"expected proxy 403, got HTTP {response.status}")

    def no_env():
        response = fetch("/api/.env")
        if response.error:
            raise CheckFailure(f"/api/.env: {response.error}")
        if response.status != 404:
            raise CheckFailure(f"/api/.env returned HTTP {response.status}, expected 404")
        return "404"

    checks = [("catalog available", catalog_available), ("benchmark anchor", benchmark_anchor)]
    checks += [(name, section(name)) for name in SECTIONS]
    checks += [
        ("symptom watch", keyed("/api/surveillance/summary", lambda b: "snapshot" in b["data"], "data.snapshot")),
        ("outcomes", keyed("/api/surveillance/outcomes?selection=fever", lambda b: "outcomes" in b["data"], "data.outcomes")),
        ("knowledge", keyed("/api/knowledge/tests", lambda b: len(b["items"]) > 0, "items")),
        ("covidpred", keyed("/api/research/covidpred", lambda b: "auroc" in b, "auroc")),
        ("history " + ("disabled" if mode == "direct" else "blocked"), history),
        ("no .env", no_env),
    ]
    if content:
        checks += [(f"content {scenario}/{config}", _content_check(fetch, root, catalog, scenario, config))
                   for scenario, config in CONTENT_CASES]
    return checks


def _content_check(fetch, root: Path, catalog, scenario: str, config: str):
    def check():
        data = catalog()["data"]
        if scenario not in {s["id"] for s in data["scenarios"]} or config not in {c["id"] for c in data["method_configurations"]}:
            raise CheckFailure("pair not in the catalog (a missing mandatory case is a failure, not a skip)")
        published = json.loads((root / "docs/surveillance/phase-5.4/results.json").read_text())["results"]
        traces = json.loads((root / "docs/surveillance/phase-5.4/traces.json").read_text())["traces"]
        observations = {s["scenario_id"]: s for s in json.loads(
            (root / ANOMALY_BENCHMARK_V1.target / "observations.json").read_text())["scenarios"]}
        path = f"/api/research/lab/anomaly?scenario_id={scenario}&configuration_id={config}"
        body = _json_ok(fetch(path), "/api/research/lab/anomaly")["data"]
        row = next(r for r in published if r["scenario_id"] == scenario and r["configuration"]["id"] == config)
        results = {"evaluation": body["evaluation"] == row, "trace": body["trace"] == traces[scenario][config],
                   "observations": body["scenario"] == observations[scenario],
                   "days": len(body["scenario"]["days"]) == 180,
                   "comparisons": len(body["comparisons"]) == 8 and all(c in published for c in body["comparisons"])}
        failed = sorted(name for name, ok in results.items() if not ok)
        if failed:
            raise CheckFailure(f"differs from the committed research: {failed}")
        return "5/5 assertions equal the committed results, traces and observations"
    return check


def run(base: str, mode: str, content: bool, root: Path, log: StageLog, fetch=None) -> int:
    base = validate_base(base)
    request_id = log.run_id
    fetch = fetch or (lambda path: http_get(base, path, 20, request_id))
    scope = "direct-backend" if mode == "direct" else "domain-path"
    log(stage="start", mode=mode, base=base, scope=scope, content=str(content).lower())
    if mode == "public":
        log(stage="note", detail="run from the server, this is a server-originated domain test; "
            "it is not external browser acceptance")
    checks = build_checks(fetch, mode, root, content)
    passed = 0
    for name, function in checks:
        try:
            detail, status = function(), "PASS"
        except CheckFailure as failure:
            detail, status = str(failure), "FAIL"
        except Exception as failure:   # unexpected shape: a FAIL with its reason, never a pass
            detail, status = f"unexpected response ({type(failure).__name__}: {failure})", "FAIL"
        passed += status == "PASS"
        log(stage="check", check=name, status=status, detail=detail)
    planned = BASE_CHECKS + (len(CONTENT_CASES) if content else 0)
    ok = passed == len(checks) == planned
    log(stage="result", status="PASS" if ok else "FAIL", passed=passed, total=len(checks), planned=planned,
        mode=mode, scope=scope)
    return EXIT_OK if ok else EXIT_FAIL


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("base", metavar="BASE_URL")
    parser.add_argument("--mode", required=True, choices=MODES)
    parser.add_argument("--content", action="store_true", help="also compare 3 anomaly results with the committed research")
    parser.add_argument("--timeout", type=float, default=20.0, help="seconds per request (default 20)")
    args = parser.parse_args(argv)
    log = StageLog("smoke", new_run_id())
    try:
        base = validate_base(args.base)
        return run(base, args.mode, args.content, REPO_ROOT, log,
                   fetch=lambda path: http_get(base, path, args.timeout, log.run_id))
    except UsageError as error:
        log(stage="error", status="usage", reason=str(error))
        return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main())
