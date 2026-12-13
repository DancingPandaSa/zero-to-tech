# Phase 0 operator runbook: restore the anomaly benchmark

Date: 2026-12-13. Scope: **Phase 0 only.** This adds four generated, synthetic files to `backend/research/data/anomaly_benchmark/v1/` on the server. Nothing else changes:
- no application code, tracked file, `.gitignore`, History setting, frontend configuration, Nginx, systemd, firewall or DNS;
- no restart.

Background: [audit](research-artifact-deployment-audit.md), [proposal section 4](reproducible-deployment-proposal.md#4-phase-0-immediate-repair-with-existing-code-no-code-change).

Every block was rehearsed locally in a fresh clone of `8d28c34`, with `$REPO` replaced by a scratch path, `python3` = 3.12.14 and the API on a scratch port. On 2026-12-13 the procedure was executed on the production server. The deviations (fallback transfer, corrected smoke test, evidence retention) are in the [Production execution record](#production-execution-record-2026-12-13-alibaba-cloud).

For public documentation, infrastructure identifiers are replaced with placeholders: `$REPO` (production checkout), `$LOCAL_REPO` (local checkout), `<deploy-user>`, `<server-public-ip>` and `<public-domain>`.

## How to run it

- **One session.** Use a single SSH session as `<deploy-user>` (`ssh <deploy-user>@<server-public-ip>`). The steps share shell variables; if the session drops, re-run step 0 and set `WORK` again (step 4 shows how).
- **Copy whole blocks.** Paste each block in full, and compare the output with *Expected* before moving on.
- **Stopping is safe.** A `STOP` line means do not continue. Until step 6, nothing in the project directory has changed.
- **Sudo.** It is used only for read-only commands (`journalctl`). It is never used to change anything.

| Step | Changes files? |
|---|---|
| 0–3 | No |
| 4–5 | Only inside a new folder in `/tmp` |
| 6 | **Yes**: creates `backend/research/data/anomaly_benchmark/v1/` (four files) |
| 7–11 | No (`--check` writes nothing) |
| 12 | Deletes only the `/tmp` work folder |

---

## Step 0: session settings

Working directory: any.

```bash
umask 022
REPO=<production-repo-path>    # placeholder: set to the production checkout
TARGET=$REPO/backend/research/data/anomaly_benchmark/v1
VENV=$REPO/backend/.venv
cd "$REPO" && pwd
```

- **What it does:** `umask 022` makes new files 0644 and new folders 0755, matching the rest of the checkout. The other lines only set variables.
- **Expected:** the production checkout path you set as `REPO`.
- **Changes files:** no.
- **If it fails:** the path is wrong. Stop and check where the checkout really is.

## Step 1: deployed Git revision

Working directory: `$REPO`.

```bash
git rev-parse HEAD
git log -1 --format='%h %ad %s' --date=short
git status --short; echo "status-lines=$(git status --short | wc -l)"
git ls-files docs/surveillance/phase-5.4/manifest.json backend/research/anomalies/freeze.py
git diff --quiet HEAD -- backend/research/anomalies docs/surveillance backend/data && echo "pinned files match HEAD" || echo "STOP: local edits in pinned files"
```

- **What it does:** records the revision, confirms the checkout is clean, and confirms that the trust anchor (the Phase 5.4 manifest) and the generator are tracked and unmodified.
- **Expected:**
  - a 40-character commit ID; write it down as the deployed revision. Any revision since `b369053` contains the anchor, and step 5 proves the generator matches it.
  - `status-lines=0`;
  - both paths printed;
  - `pinned files match HEAD`.
- **Changes files:** no.
- **If it fails:** stop. Do not pull, reset or clean anything. Report the output; a dirty checkout needs review first.

## Step 2: Python versions

Working directory: `$REPO`.

```bash
python3 --version
"$VENV/bin/python" --version
"$VENV/bin/python" -c "import fastapi, pydantic; print('venv ok', fastapi.__version__, pydantic.__version__)"
```

- **What it does:** confirms the interpreters.
  - System `python3` generates the benchmark using only the standard library.
  - The virtual environment runs the read-only `--check`, which needs pydantic.
- **Expected:** `Python 3.12.3` twice, then `venv ok …`.
- **Changes files:** no.
- **If it fails:**
  - a different 3.12.x is fine, but record it;
  - if `python3` is missing, use `"$VENV/bin/python"` for step 4 instead;
  - if the venv import fails, stop: the running service may use a different environment. Run `systemctl show -p ExecStart germ-lab.service` and report the result.

## Step 3: target absent, service facts, failure baseline

Working directory: `$REPO`.

```bash
ls -ld backend/research/data 2>&1
test -e "$TARGET" && echo "STOP: target already exists - do not continue" || echo "target absent: continue"
ls -d /tmp/germlab-phase0.* 2>/dev/null || echo "no previous work folder"
systemctl show -p User -p WorkingDirectory -p ExecStart germ-lab.service
systemctl is-active germ-lab.service
curl -s http://127.0.0.1:8000/api/research/lab/catalog | python3 -c "import json,sys; d=json.load(sys.stdin); print('BEFORE availability=', d['metadata']['availability'], 'anomaly=', d['data']['section_availability']['anomaly']['status'], 'scenarios=', len(d['data']['scenarios']))"
curl -s -o /dev/null -w "BEFORE anomaly HTTP %{http_code}\n" http://127.0.0.1:8000/api/research/lab/anomaly
sudo journalctl -u germ-lab.service --since "-24 hours" --no-pager | grep -c "anomaly_benchmark/v1/manifest.json"
```

- **What it does:** confirms the production target does not exist, shows which user and folder the service runs from (read-only), and records the current failure as "before" evidence.
- **Expected:**
  - `ls: cannot access 'backend/research/data': No such file or directory`;
  - `target absent: continue`;
  - `no previous work folder`;
  - `WorkingDirectory=` inside `$REPO/backend`, and `User=<deploy-user>` (or empty, meaning root, which can also read the files);
  - `active`;
  - `BEFORE availability= partial anomaly= unavailable scenarios= 0`;
  - `BEFORE anomaly HTTP 503`;
  - a count above 0.
- **Changes files:** no.
- **If it fails:**
  - **target exists:** stop. Phase 0 never overwrites. Report `ls -la "$TARGET"`.
  - **`WorkingDirectory` points at another checkout:** stop. The files would be installed where the service does not read them.
  - **`BEFORE availability= available`:** someone has already restored the files. Stop and report.

## Step 4: generate in an isolated temporary clone

> **Production result (2026-12-13):** on Ubuntu 24.04, Python 3.12.3, glibc 2.39, x86_64, this step does **not** reproduce the trusted bytes (`observations.json` was 800999 bytes; 18 values differ by 1 ULP). Step 5 must reject them; the [fallback](#fallback-transfer-the-verified-local-copy) was used. See the execution record.

Working directory: a new `/tmp` folder.

```bash
WORK=$(mktemp -d /tmp/germlab-phase0.XXXXXX); echo "WORK=$WORK"
git clone --quiet --no-hardlinks "$REPO" "$WORK/clone"
test "$(git -C "$WORK/clone" rev-parse HEAD)" = "$(git -C "$REPO" rev-parse HEAD)" && echo "clone matches deployed revision" || echo "STOP: clone revision differs"
cd "$WORK/clone/backend"
python3 -I -c "import sys; sys.path.insert(0, '.'); from research.anomalies.freeze import freeze; freeze()"
ls -l "$WORK/clone/backend/research/data/anomaly_benchmark/v1"
cd "$REPO"
```

- **What it does:** clones the deployed revision into `/tmp` (about 165 MB), then runs the existing, unmodified `freeze()` inside the clone. `-I` keeps the clone isolated from user site-packages and environment variables. The production checkout is not touched.
- **Expected:**
  - `WORK=/tmp/germlab-phase0.xxxxxx`;
  - `clone matches deployed revision`;
  - `PASS: benchmark, labels and 8 configurations frozen; no scoring performed.`;
  - four files: `configurations.json` 819, `labels.json` 3018, `manifest.json` 1017, `observations.json` 800989 bytes.
- **Changes files:** only inside `$WORK`.
- **If it fails:** stop. Report the error; `$WORK` can be deleted in step 12. If the session dropped, recover the folder with `WORK=$(ls -d /tmp/germlab-phase0.* | tail -1)`.

## Step 5: verify every file against the hashes tracked in Git

Working directory: `$REPO`. The anchor is read from the production checkout, not from the clone.

```bash
cat > "$WORK/verify_benchmark.py" <<'EOF'
"""Exit 0 only if DIR holds exactly the four benchmark files and each matches the Git-tracked anchor."""
import hashlib, json, pathlib, sys
repo, candidate = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
prefix = "backend/research/data/anomaly_benchmark/v1/"
anchor = json.loads((repo / "docs/surveillance/phase-5.4/manifest.json").read_text())["inputs_sha256"]
expected = {p[len(prefix):]: h for p, h in anchor.items() if p.startswith(prefix)}
present = sorted(p.name for p in candidate.iterdir()) if candidate.is_dir() else []
problems = [] if present == sorted(expected) else [f"file set {present} != {sorted(expected)}"]
for name, digest in sorted(expected.items()):
    path = candidate / name
    actual = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "missing"
    print(("OK      " if actual == digest else "MISMATCH"), name, actual[:16], "expected", digest[:16])
    if actual != digest:
        problems.append(name)
print("RESULT:", "PASS all 4 files match the Git anchor" if not problems else f"FAIL {problems}")
sys.exit(1 if problems else 0)
EOF
python3 -I "$WORK/verify_benchmark.py" "$REPO" "$WORK/clone/backend/research/data/anomaly_benchmark/v1"; echo "verify-exit=$?"
```

- **What it does:** writes a small verifier into `$WORK`, outside the repository. It compares the generated files with the four SHA-256 values recorded in `docs/surveillance/phase-5.4/manifest.json`, and requires exactly those four files.
- **Expected:**

```text
OK       configurations.json c1f5597452f6966f expected c1f5597452f6966f
OK       labels.json 9dd005f835648375 expected 9dd005f835648375
OK       manifest.json cbcdf7a0ff27b833 expected cbcdf7a0ff27b833
OK       observations.json a890aad33dee3f79 expected a890aad33dee3f79
RESULT: PASS all 4 files match the Git anchor
verify-exit=0
```

- **Changes files:** only `$WORK/verify_benchmark.py`.
- **If it fails** (`MISMATCH`, `verify-exit=1`): **stop.** Ubuntu did not regenerate the bytes, so do not install anything. Record which files differ, then use the [fallback](#fallback-transfer-the-verified-local-copy).

## Step 6: install (the only step that changes the project directory)

Working directory: `$REPO`.

```bash
test -e "$TARGET" && { echo "STOP: target appeared - not installing"; } || {
  mkdir -p "$REPO/backend/research/data/anomaly_benchmark" &&
  cp -a "$WORK/clone/backend/research/data/anomaly_benchmark/v1" "$REPO/backend/research/data/anomaly_benchmark/.v1.staging" &&
  python3 -I "$WORK/verify_benchmark.py" "$REPO" "$REPO/backend/research/data/anomaly_benchmark/.v1.staging" &&
  test ! -e "$TARGET" &&
  mv "$REPO/backend/research/data/anomaly_benchmark/.v1.staging" "$TARGET" &&
  echo "INSTALLED"
}
python3 -I "$WORK/verify_benchmark.py" "$REPO" "$TARGET"; echo "verify-exit=$?"
stat -c '%a %U:%G %n' "$REPO/backend/research/data" "$REPO/backend/research/data/anomaly_benchmark" "$TARGET" "$TARGET"/*
ls -A "$REPO/backend/research/data/anomaly_benchmark"
git status --short; echo "status-lines=$(git status --short | wc -l)"
```

- **What it does:**
  1. Creates the parent folders.
  2. Copies the verified files to a hidden staging folder on the same disk.
  3. Verifies the staging copy again.
  4. Renames it into place in one step, so the service never sees a partial folder.
  5. Verifies the installed files a third time.

  The chain stops at the first failure, and nothing existing is overwritten.
- **Expected:**
  - `RESULT: PASS …` (staging), `INSTALLED`, `RESULT: PASS …` (installed), `verify-exit=0`;
  - folders `755 <deploy-user>:<deploy-user>` and files `644 <deploy-user>:<deploy-user>`;
  - `ls -A` shows only `v1`;
  - `status-lines=0`, because the folder is ignored by Git, as designed.
- **Changes files:** yes, it creates `backend/research/data/anomaly_benchmark/v1/` with four files (787 KiB).
- **If it fails:**
  - **`.v1.staging` remains:** delete only it, with `rm -r "$REPO/backend/research/data/anomaly_benchmark/.v1.staging"`, and report.
  - **Ownership is not `<deploy-user>`, or the service `User` from step 3 cannot read 644/755:** report it. Do not run `chmod`/`chown` without review.

## Step 7: full reproducibility check (writes nothing)

Working directory: `$REPO/backend`.

```bash
cd "$REPO/backend"
/usr/bin/time -v "$VENV/bin/python" -m research.anomalies --check 2>&1 | grep -E "PASS|Error|Maximum resident|Elapsed"
cd "$REPO"; git status --short; echo "status-lines=$(git status --short | wc -l)"
```

- **What it does:** loads the installed benchmark through the existing `load()`. That checks the generator sources and file hashes. It then rebuilds all 94 Phase 5.4 outputs in memory and compares them byte for byte with the committed files. It takes about 1 s and about 110 MB, which fits in the 967 MiB available.
- **Expected:** `PASS: 94 controlled-benchmark artifacts; mode=check`, a resident size around 100–130 MB, and `status-lines=0`.
- **Changes files:** no.
- **If it fails:** a `Reproducibility mismatch: <file>` means the published outputs and this benchmark disagree. Use [rollback](#rollback) and report the output. If `/usr/bin/time` is missing, run the command without it.

## Step 8: record the time, then run the 12-check smoke test

> **Correction after the production run:** the public run below expects the backend's History answer (`200`, `status: disabled`). The production Nginx answers `/api/history` with `403` itself, so this script reports 11/12 on the public path. Use `smoke_v2.py` from the execution record, which takes a `direct|public` mode. A run from the server itself also does not prove external access (see Step 11).

Working directory: any. Run the same test twice: once against the backend directly, once through Nginx and the public domain.

```bash
T1=$(date '+%Y-%m-%d %H:%M:%S'); echo "T1=$T1"; sleep 1
cat > "$WORK/smoke.py" <<'EOF'
import json, sys, urllib.request, urllib.error
base = sys.argv[1]
def get(path):
    try:
        with urllib.request.urlopen(base + path, timeout=20) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, None
checks = []
s, cat = get("/api/research/lab/catalog")
checks.append(("catalog available", s == 200 and cat["metadata"]["availability"] == "available"
               and all(v["status"] == "available" for v in cat["data"]["section_availability"].values())
               and len(cat["data"]["scenarios"]) == 22 and len(cat["data"]["method_configurations"]) == 8))
checks.append(("benchmark anchor", any(p["sha256"].startswith("cbcdf7a0ff27") for p in cat["metadata"]["provenance"])))
for section in ("explorer", "baseline", "time-machine", "anomaly"):
    s, body = get(f"/api/research/lab/{section}")
    checks.append((section, s == 200 and body["metadata"]["availability"] == "available" and bool(body["data"])))
s, body = get("/api/surveillance/summary"); checks.append(("symptom watch", s == 200 and "snapshot" in body["data"]))
s, body = get("/api/surveillance/outcomes?selection=fever"); checks.append(("outcomes", s == 200 and "outcomes" in body["data"]))
s, body = get("/api/knowledge/tests"); checks.append(("knowledge", s == 200 and len(body["items"]) > 0))
s, body = get("/api/research/covidpred"); checks.append(("covidpred", s == 200 and "auroc" in body))
s, body = get("/api/history/session"); checks.append(("history disabled", s == 200 and body["status"] == "disabled"))
s, _ = get("/api/.env"); checks.append(("no .env", s == 404))
for name, ok in checks: print("PASS" if ok else "FAIL", name)
print(f"SUMMARY {sum(ok for _, ok in checks)}/{len(checks)}")
sys.exit(0 if all(ok for _, ok in checks) else 1)
EOF
python3 -I "$WORK/smoke.py" http://127.0.0.1:8000; echo "smoke-direct-exit=$?"
python3 -I "$WORK/smoke.py" http://<public-domain>;   echo "smoke-public-exit=$?"
```

- **What it does:** sends 13 GET requests (no POST, no user text) and checks response content. The checks: the catalog is fully available, with 22 scenarios, 8 configurations and the anchored manifest `cbcdf7a0…` in its provenance; all four Research Lab sections; Symptom Watch; outcomes; knowledge; research notes; History disabled; no `.env`.
- **Expected:** 12 `PASS` lines, `SUMMARY 12/12`, and exit code 0, for both runs.
- **Changes files:** only `$WORK/smoke.py`.
- **If it fails:**
  - **only `catalog available`, `benchmark anchor` and `anomaly` fail:** the service is not reading `$TARGET`. Compare `WorkingDirectory` from step 3. Do not restart; report.
  - **only the public run fails:** compare it with the direct run. This is an Nginx or DNS question outside Phase 0; report without changing anything.
  - **`history disabled` fails:** stop and report immediately.

## Step 9: anomaly results equal the published research

Working directory: `$REPO`.

```bash
cd "$REPO"
python3 -I - http://127.0.0.1:8000 <<'EOF'
import json, sys, urllib.request
base = sys.argv[1]
published = json.load(open("docs/surveillance/phase-5.4/results.json"))["results"]
traces = json.load(open("docs/surveillance/phase-5.4/traces.json"))["traces"]
observations = {s["scenario_id"]: s for s in json.load(open("backend/research/data/anomaly_benchmark/v1/observations.json"))["scenarios"]}
cases = [("evaluation-spike", "z_w14_h2"), ("evaluation-gradual", "ewma_w28_l02"), ("development-missing_period", "cusum_w28_k05_h4")]
catalog = json.loads(urllib.request.urlopen(base + "/api/research/lab/catalog").read())["data"]
ids = {s["id"] for s in catalog["scenarios"]}; configs = {c["id"] for c in catalog["method_configurations"]}
ok = True
for scenario, config in cases:
    if scenario not in ids or config not in configs:
        print("SKIP (not in catalog)", scenario, config); continue
    d = json.loads(urllib.request.urlopen(f"{base}/api/research/lab/anomaly?scenario_id={scenario}&configuration_id={config}").read())["data"]
    row = next(r for r in published if r["scenario_id"] == scenario and r["configuration"]["id"] == config)
    result = {"evaluation": d["evaluation"] == row, "trace": d["trace"] == traces[scenario][config],
              "observations": d["scenario"] == observations[scenario], "days": len(d["scenario"]["days"]) == 180,
              "comparisons": len(d["comparisons"]) == 8 and all(c in published for c in d["comparisons"])}
    ok &= all(result.values())
    print("PASS" if all(result.values()) else "FAIL", scenario, config, result)
print("ANOMALY CONTENT:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
EOF
echo "content-exit=$?"
```

- **What it does:** for three scenario/configuration pairs, it confirms that what the API returns is identical to the committed published results, the committed traces and the installed observations. That proves the Anomaly Lab shows the original frozen research, not merely *some* data. Any pair missing from the catalog is reported as `SKIP` instead of failing.
- **Expected:** `PASS` for every pair, with all five values `True`; then `ANOMALY CONTENT: PASS` and `content-exit=0`. Occasional `SKIP` lines are acceptable as long as at least `evaluation-spike z_w14_h2` passes.
- **Changes files:** no.
- **If it fails:** use [rollback](#rollback) and report the output.

## Step 10: backend logs since the installation

Working directory: any.

```bash
sudo journalctl -u germ-lab.service --since "$T1" --no-pager | grep -cE "FileNotFoundError|Traceback|ERROR|stage=catalog section=anomaly status=unavailable"
sudo journalctl -u germ-lab.service --since "$T1" --no-pager | grep -E "GET /api/research/lab/(catalog|anomaly)" | tail -5
systemctl show -p ActiveEnterTimestamp -p NRestarts germ-lab.service
```

- **What it does:** counts error lines written since `T1` (read-only), shows the new Research Lab access lines, and confirms the service was not restarted.
- **Expected:**
  - `0`;
  - access lines ending in `200 OK` for both catalog and anomaly;
  - `ActiveEnterTimestamp` earlier than `T1`, and `NRestarts` unchanged from before.
- **Changes files:** no.
- **If it fails:**
  - **a count above 0:** show the lines with `… | grep -B2 -A8 Traceback | head -60` and report. Do not restart.
  - **no access lines:** the service may log elsewhere. Check `systemctl show -p StandardOutput germ-lab.service`.

## Step 11: browser check

> **Production result (2026-12-13): BLOCKED.** External access to the public domain is blocked by the hosting provider's ICP filing restriction. The operator chose to defer this step, with no IP browsing and no tunnel. See the execution record.

On your Mac, open `http://<public-domain>/research` (use a fresh tab and a hard reload):
- The Anomaly Lab tab shows its scenario and configuration menus, the cards, the charts and all four tables.
- The *This research section is unavailable* panel no longer appears.
- The Data Explorer, Baseline Lab and Time Machine tabs still render.
- In DevTools → Network, `catalog` and `anomaly` return 200, with `metadata.availability: "available"`.

Changes files: no.

## Step 12: remove the temporary folder

> **As executed:** the operator first retained selected evidence in `$HOME/germlab-phase0-evidence/` with a SHA-256 inventory, then removed the work folder (execution record, 12a-12d).

Working directory: any.

```bash
case "$WORK" in /tmp/germlab-phase0.*) ls "$WORK"; rm -rf "$WORK"; echo "removed $WORK";; *) echo "STOP: WORK is not the Phase 0 folder: '$WORK'";; esac
```

- **What it does:** deletes only the `/tmp` work folder, after a path guard. Production files are untouched.
- **Expected:** `clone  smoke.py  verify_benchmark.py`, then `removed /tmp/germlab-phase0.xxxxxx`.
- **Changes files:** deletes `$WORK` only. Before step 12 finishes, save the step 5–10 output you want as evidence, because the scripts in `$WORK` disappear.

---

## Fallback: transfer the verified local copy

Use this only if step 5 reports `MISMATCH`, and only after removing nothing from production (none was installed).

> **As executed:** the trusted copy was sent to `$WORK/candidate`, inside the work folder, instead of a separate `/tmp` folder, so Step 12 removed it too (execution record, F1-F4).

Set `LOCAL_REPO` to the local checkout first.

**1. On your Mac**, from `$LOCAL_REPO`, verify the local copy against the anchor and send it to a new `/tmp` folder on the server:

```bash
cd "$LOCAL_REPO"
python3 -I - <<'EOF'
import hashlib, json, pathlib
anchor = json.loads(pathlib.Path("docs/surveillance/phase-5.4/manifest.json").read_text())["inputs_sha256"]
rows = [(p, hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest() == h) for p, h in anchor.items() if "anomaly_benchmark/v1/" in p]
[print("OK" if ok else "MISMATCH", p) for p, ok in rows]; print("LOCAL:", "PASS" if len(rows) == 4 and all(ok for _, ok in rows) else "FAIL")
EOF
scp -r backend/research/data/anomaly_benchmark/v1 <deploy-user>@<server-public-ip>:/tmp/germlab-phase0-candidate
```

- **Expected:** four `OK` lines and `LOCAL: PASS`; `scp` lists four files.
- **Changes files:** only the new server folder `/tmp/germlab-phase0-candidate`.
- **If it fails:** a local `MISMATCH` means stop; the local copy must not be used.

**2. On the server**, in the same session (with `$WORK` still present):

```bash
python3 -I "$WORK/verify_benchmark.py" "$REPO" /tmp/germlab-phase0-candidate; echo "verify-exit=$?"
```

If that passes, run step 6 with one substitution: replace `"$WORK/clone/backend/research/data/anomaly_benchmark/v1"` in the `cp -a` line with `/tmp/germlab-phase0-candidate`. Then continue with steps 7–12, and afterwards delete `/tmp/germlab-phase0-candidate`.

A fallback install is valid: the bytes are proven identical to the anchor. But record it as **CONDITIONAL PASS**, because a later Phase 1 preparation script would need the fallback on this platform too.

## Rollback

Phase 0 only adds files, so rollback means removing them, which returns the service to the previous partial state. Use it only if step 7, 9 or 10 fails.

Working directory: `$REPO`.

```bash
cd "$REPO"
find backend/research/data -print                 # must list only: data, data/anomaly_benchmark, …/v1 and its four files (plus .v1.staging if step 6 stopped midway)
rm -r backend/research/data/anomaly_benchmark/v1  # only after the listing above matches
rm -rf backend/research/data/anomaly_benchmark/.v1.staging
rmdir backend/research/data/anomaly_benchmark backend/research/data
git status --short; echo "status-lines=$(git status --short | wc -l)"
```

- **Restart:** removing the files alone does **not** stop the service from serving the benchmark. A successful load is cached in process memory (`lru_cache`). The cached copy is the verified one, so that is harmless. If you need the running service to reflect the rollback, a restart is the one demonstrated requirement: `sudo systemctl restart germ-lab.service`.
- **Expected:** `status-lines=0`. After a restart, the catalog is `partial` again and `/anomaly` returns 503, exactly the step 3 baseline.
- **Failure handling:** `rmdir` refuses non-empty folders by design. If it complains, list the contents and report; do not force it.

## Acceptance checklist

| # | Criterion | Evidence | Result |
|---|---|---|---|
| 1 | Deployed revision recorded; checkout clean; pinned files unmodified | Step 1 | |
| 2 | `python3` 3.12.3; venv imports fastapi and pydantic | Step 2 | |
| 3 | Target absent before install; baseline `partial` / 503 / journal count > 0 | Step 3 | |
| 4 | Regenerated on Ubuntu; all 4 hashes match the Git anchor (or fallback used and verified) | Step 5 / fallback | |
| 5 | Installed atomically; 644/755, owned by `<deploy-user>`; `git status` clean | Step 6 | |
| 6 | `research.anomalies --check` PASS (94 artifacts) | Step 7 | |
| 7 | Smoke test 12/12 direct **and** 12/12 public | Step 8 | |
| 8 | Anomaly output identical to the published results, traces and observations | Step 9 | |
| 9 | No missing-manifest exception or other error since T1; no restart | Step 10 | |
| 10 | Anomaly Lab renders in a browser; the other tabs are unaffected | Step 11 | |
| 11 | History disabled; no tracked file, Nginx, systemd, firewall or DNS change | Steps 1, 6, 8, 10 | |
| 12 | Temporary folders removed | Step 12 | |

## Conclusion rule

The conclusion depends on server evidence, which only your run can produce.

| Result | Condition |
|---|---|
| **PASS** | Criteria 1–12 all met, with the bytes regenerated on Ubuntu (no fallback) |
| **CONDITIONAL PASS** | Every criterion met, but either the fallback transfer was needed, or only the public smoke run or the browser check could not be completed for a reason outside Phase 0 (for example DNS), with the direct run at 12/12 |
| **FAIL** | Any of criteria 4, 6, 7 (direct), 8 or 9 not met, or History not disabled. Roll back if anything was installed. |

> **Applied on 2026-12-13:** both CONDITIONAL PASS conditions occurred. The fallback transfer was required, and external browser acceptance was blocked by the ICP filing restriction (with the direct run at 12/12). Either alone gives CONDITIONAL PASS; together they still do.

Even a Phase 0 PASS restores the Anomaly Lab only. The overall deployment-readiness items in the [audit](research-artifact-deployment-audit.md#11-readiness-assessment) remain open: the runtime anchor check, preflight, HTTPS and the security roadmap.

---

## Production execution record (2026-12-13, Alibaba Cloud)

The operator ran these steps manually over SSH (`<deploy-user>@<server-public-ip>`) on 2026-12-13. Steps 0-12 are recorded below. Actual terminal output, with infrastructure identifiers redacted for public documentation. The evidence retained on the server (`$HOME/germlab-phase0-evidence/`) is not altered.

| Step | Server evidence | Result |
|---|---|---|
| 1 | HEAD `8d28c34186ff85b4d2ac3b11fcc09e2892b1297f`; `status-lines=0`; anchor and `freeze.py` tracked; pinned files match HEAD | Pass |
| 2 | `python3` 3.12.3; venv 3.12.3 with fastapi 0.165.1 and pydantic 2.14.4 | Pass |
| 3 | `backend/research/data` absent; no work folder; `User=<deploy-user>`, `WorkingDirectory=$REPO/backend`, uvicorn on `127.0.0.1:8000` with `--no-proxy-headers` and one process; `active`; baseline `partial` / `anomaly= unavailable` / `scenarios= 0` / anomaly HTTP 503; 6, then 8, missing-manifest journal lines (two per repeated check) | Pass (baseline confirmed) |
| 4 | `freeze()` in `/tmp/germlab-phase0.cksjS6/clone` printed PASS, but `observations.json` was 800999 bytes (trusted: 800989) | **Stopped** before Step 5 |
| D1 | `configurations.json` and `labels.json` OK; `manifest.json` `583b6970c99b5e07` and `observations.json` `fa30ade8e1d65850` MISMATCH; `verify-exit=1` | Ubuntu bytes rejected |
| D2 | Python 3.12.3, x86_64, glibc 2.39 (Ubuntu GLIBC 2.39-0ubuntu8.13). Random stream `a43f2ee7f4dd5b1d` matches the Mac. `cos`, `log`, the combined `sqrt` and `gauss` fingerprints differ. 16 of 22 scenarios byte-identical; 6 differ | Cause isolated |
| F1 | Mac: revision `8d28c34`; four files, all OK against the anchor; `LOCAL: PASS` | Pass |
| F2 | `candidate absent: ready to receive`; production target absent | Pass |
| F3 | `scp -r` run once; four files at 100%; on the server, all `<deploy-user>:<deploy-user>` 0644, `observations.json` 800989 bytes | Pass |
| F4a | All four files in `candidate/` OK; `verify-exit=0` | Pass |
| F4b | Structure identical; 7,854 numeric values compared; 18 differ (9 scenario-days) in `development-gradual` (8), `evaluation-level_shift`, `evaluation-normal`, `evaluation-partial_coverage`, `evaluation-persistent_small`, `evaluation-weekday` (2 each); all exactly 1 ULP; max absolute difference 3.552713678800501e-15 | Numeric-only, last-bit differences |
| 6a | `WORK`/`TARGET` set; gate 1 target absent; gate 2 no staging folder; gate 3 candidate OK for all four files against the anchor | Pass |
| 6b | Operator-strengthened install (below): staging verified, `INSTALLED`, installed copy verified (`verify-exit=0`). Folders 755, files 644, all `<deploy-user>:<deploy-user>`; only `v1` present (no staging folder). Evidence kept: candidate 800989 bytes, Ubuntu-generated 800999 bytes. `status-lines=0` | Pass |
| 7 | `research.anomalies --check` with the service venv: `PASS: 94 controlled-benchmark artifacts; mode=check`; wall clock 0:03.28; peak RSS 136680 KiB (about 133.5 MiB); `status-lines=0`. The trusted benchmark reproduces every published Phase 5.4 output byte for byte on Ubuntu; only benchmark *generation* is platform-dependent | Pass |
| 8a | `T1=2026-12-13 21:29:48`. Direct backend `http://127.0.0.1:8000`: 12 PASS, `SUMMARY 12/12`, `smoke-direct-exit=0`. Catalog fully available (22 scenarios, 8 configurations, provenance includes manifest `cbcdf7a0…`); anomaly 200 (was 503); History `disabled`; `/api/.env` 404. Recovered without a service restart | Pass |
| 8b (original) | `getent`: `<server-public-ip> <public-domain>`; `public root HTTP 200`; 11 PASS, **FAIL history disabled**, `SUMMARY 11/12`, `smoke-public-exit=1` | Test expectation wrong (see below) |
| 8b diag 1 | `curl -i http://<public-domain>/api/history/session` → `HTTP/1.1 403 Forbidden`, `Server:` Nginx on Ubuntu (version redacted), Nginx HTML body | History blocked at the proxy |
| 8b diag 2 | `sudo nginx -T` shows `location ^~ /api/history { return 403; }` | Existing policy, not changed |
| 8b (corrected) | `smoke_v2.py`, `T1` unchanged. Public `http://<public-domain>`: 12 PASS incl. `history blocked (proxy 403)`, `SUMMARY 12/12 mode=public`, exit 0. Direct `http://127.0.0.1:8000`: 12 PASS incl. `history disabled (backend 200 status=disabled)`, `SUMMARY 12/12 mode=direct`, exit 0. The block was accidentally pasted twice; both rounds were identical 12/12 (read-only GETs; the script file was rewritten with the same content) | Pass |
| 8 overall | Direct backend 12/12 (8a and 8b v2). Server-originated domain path 12/12 (8b v2): `<public-domain>` resolved to the server's own address, and the request went through the server's Nginx. History blocked at both layers; no restart, no configuration change | Pass: server-side Nginx path only. This does **not** establish external accessibility (see Step 11) |
| 9 | `content_check.py` for `evaluation-spike/z_w14_h2`, `evaluation-gradual/ewma_w28_l02`, `development-missing_period/cusum_w28_k05_h4`: evaluation, trace, observations, 180 days and 8 comparisons all `True`. `ANOMALY CONTENT: PASS` on `http://127.0.0.1:8000` (15/15) and `http://<public-domain>` (15/15); both exits 0; no SKIP | Pass |
| 10 | Since T1: 0 error lines, no warnings, 0 responses 5xx. Backend responses: catalog 8, anomaly 12, explorer/baseline/time-machine/summary/outcomes/knowledge/covidpred 6 each (all 200), `/api/history/session` 3 (200), `/api/.env` 6 (404, expected). The counts match exactly what was run: 6 smoke runs plus 2 content runs; the 3 public History requests were answered by Nginx (403) and never reached the backend. Last missing-manifest error `Dec 13 20:53:29`, PID 263074, before recovery. Service `active/running`, `MainPID=263074`, `NRestarts=0`, started `Sat 2026-12-12 22:26:02 CST`; no start events during Phase 0 | Pass: in-place recovery, same process, no restart |
| 11.1 | Mac, Google Chrome Incognito, `http://<public-domain>/research`, 2026-12-13 21:43:08 CST: an Alibaba Cloud domain access restriction page (ICP filing) was shown instead of Germ Lab; the Network tab lists only restriction-page resources. Evidence is the operator's screenshot and description; the screenshot is kept by the operator and is not attached to this record | **BLOCKED** (external, ICP filing) |
| B1 | Mac: `dig +short <public-domain>` → `<server-public-ip>`; `http://<public-domain>/research` → `HTTP/1.1 403 Forbidden`, `Server: Beaver`, title `Non-compliance ICP Filing` | Block confirmed at the provider edge; DNS correct |
| B2 | Live export `frontend/out/_next/static/chunks` contains `http://<server-public-ip>` (3 occurrences) and no `<public-domain>` or `localhost`. Consistent with an earlier build using `NEXT_PUBLIC_API_URL=http://<server-public-ip>` | Configuration debt (below); not changed |
| 11 decision | Operator chose option A: record BLOCKED and defer external browser acceptance until the ICP restriction is resolved. No IP browsing, no SSH tunnel | Deferred |
| 12a | `work path ok`; evidence folder outside the repository and absent; 8 source files present (Ubuntu `observations.json` 800999 bytes, `manifest.json` 1017 bytes, six scripts); hash prefixes `fa30ade8e1d65850` and `583b6970c99b5e07`, matching D1 | Pass |
| 12b | Operator-strengthened block (subshell with `set -e`; the script comparison loop exits 1 on any difference). Created `$HOME/germlab-phase0-evidence` (0700). Copies byte-identical; `sha256sum -c` 9/9 OK, `sums-exit=0`; 10 files, all 0600 `<deploy-user>:<deploy-user>`. Three `cp -n` portability warnings from coreutils, harmless (fresh folder, no collisions). The evidence `README.txt` was worded by the operator (math-library differences described as consistent with the evidence; full record kept in the local repository), so it differs from a template | Pass |
| 12c | Production benchmark verified against the anchor (`production-verify-exit=0`); only `v1` present; `status-lines=0`; `MainPID=263074`, `NRestarts=0`, `active/running`, started `Sat 2026-12-12 22:26:02 CST`; `FINAL availability= available anomaly= available scenarios= 22`; 0 error lines since T1 | Pass |
| 12d | Evidence re-verified; `/tmp/germlab-phase0.cksjS6` (163M) removed with an exact-path guard and `rm -rf -- "$WORK"`; no Phase 0 work folder remains; evidence folder holds 10 files; production benchmark present | Pass |

### Installation command as executed (Step 6b)

The operator added two guards to the runbook block. The first, `test ! -e "$STAGE"` before copying, stops `cp -a` from nesting into a leftover staging folder. The second is `mv -nT` followed by `test ! -e "$STAGE"`: `-T` and `-n` stop the move from nesting into or overwriting an existing target, and the final check catches a silent no-op move.

```bash
test -e "$TARGET" && { echo "STOP: target appeared - not installing"; } || {
  test ! -e "$STAGE" &&
  mkdir -p "$REPO/backend/research/data/anomaly_benchmark" &&
  cp -a "$SRC" "$STAGE" &&
  python3 -I "$WORK/verify_benchmark.py" "$REPO" "$STAGE" &&
  test ! -e "$TARGET" &&
  mv -nT "$STAGE" "$TARGET" &&
  test ! -e "$STAGE" &&
  echo "INSTALLED"
}
```

with `SRC=/tmp/germlab-phase0.cksjS6/candidate` and `STAGE=$REPO/backend/research/data/anomaly_benchmark/.v1.staging`. No service restart and no change to code, trusted hashes, Nginx or environment configuration.

### Step 8b: History is blocked at two layers

The original smoke script expected FastAPI's direct answer (`200`, `status: disabled`) on the public path too. But the existing Nginx configuration answers `/api/history` itself with 403, so the request never reaches the backend. The 11/12 result is kept above as it happened; it was a wrong test expectation, not an application failure.

History is therefore off at two independent layers:
- the backend reports `disabled` (Step 8a);
- the proxy refuses the path (diagnostics 1–2).

The audit, which did not inspect Nginx, had not known about the second layer. The corrected script (`smoke_v2.py`) takes a `direct|public` mode. Public mode requires HTTP 403 for `/api/history/session`; all 11 other checks are byte-identical to the original. Locally it gave 12/12 in direct mode, and in public mode against a backend with no proxy it correctly failed the History check.

Informational, not changed: the Nginx `Server` header shows its exact version (redacted here). `server_tokens off;` remains a Phase 5 hardening candidate.

### Step 11: external browser access is blocked by the ICP filing restriction

Two kinds of "public" test must be kept apart:

| Test | Route | What it proves | Result |
|---|---|---|---|
| Server-originated domain test (Steps 8b, 9) | From the server to `<public-domain>` = its own public address, then the server's Nginx, then the backend | The Nginx static/proxy configuration, `/api` path preservation and the History 403 rule work | Pass |
| External browser test (Step 11) | Mac, the internet, Alibaba Cloud's network edge, then the server | That visitors can reach the site | **Blocked**: the provider shows its ICP-filing restriction page for the domain |

The block happens before traffic reaches the application. Nothing in it indicates an application or research-artifact fault. All earlier results stand.

External browser acceptance stays blocked until the domain's ICP filing is complete, or the site is served from a setup the provider permits. That is a business and regulatory step outside Phase 0. No DNS, Nginx or provider setting was changed, and no attempt was made to route around the restriction.

### Configuration debt found in Phase 0 (not changed)

The deployed JavaScript contains three references to the server's IP origin (`http://<server-public-ip>`) and none to the domain. That is consistent with an earlier build using the IP origin as `NEXT_PUBLIC_API_URL`. Actual browser API requests were not observed and remain unverified, because the page is blocked externally. If the compiled API base is the IP origin, a page loaded from the domain would call a different origin: those calls would be cross-origin and depend on `CORS_ORIGINS`.

This is recorded for the future same-origin API phase (proposal Phase 3, `NEXT_PUBLIC_API_URL=/`), together with a rebuild. Phase 0 did not change the frontend environment or rebuild anything.

### Diagnosis

- **Not the generator.** The Mersenne Twister stream is identical on both machines, and the JSON writing and generator logic are unaffected.
- **Not the Python version.** The Mac produces identical bytes on Python 3.12.14 and 3.14.2.
- **The math library is the most likely cause.** The evidence is consistent with it and strongly supports it, although this was not proven value by value. `random.gauss` calls the platform's `cos` and `log`, which are not required to be correctly rounded. The `cos` and `log` fingerprints differ between glibc 2.39 on x86_64 and Apple's library on arm64, while the random stream is identical.
- **Effect:** in 18 values the difference survives the generator's arithmetic and changes the shortest decimal form of the number, adding 10 bytes in total.
- **Consequence:** the trusted benchmark and every published result built from it are unchanged and valid. Regenerating at deploy time (proposal option 1) is **not** byte-reproducible on this server. Distributing the verified trusted copy is the recovery path.

### Recovery path

Runbook fallback: install the trusted copy transferred from the Mac, verified on Ubuntu against the Git anchor. The Ubuntu-generated files stay in `/tmp/germlab-phase0.cksjS6/clone/…` as evidence and are never installed. Maximum outcome under the conclusion rule: **CONDITIONAL PASS**.

## Final Phase 0 acceptance report

**Verdict: CONDITIONAL PASS.** Recorded 2026-12-13, from server evidence only. Phase 0 is closed.

| Item | Value |
|---|---|
| Deployed revision | `8d28c34186ff85b4d2ac3b11fcc09e2892b1297f` (unchanged; working tree clean) |
| Installed | `$REPO/backend/research/data/anomaly_benchmark/v1/`: the four trusted files, verified against `docs/surveillance/phase-5.4/manifest.json` |
| Install source | Fallback: the verified local copy, transferred by `scp`. The Ubuntu-generated files were rejected |
| Recovery time | T1 = 2026-12-13 21:29:48 CST |
| Service | `germ-lab.service`, PID 263074, `NRestarts=0`: no restart |
| Evidence | Server: `$HOME/germlab-phase0-evidence/` (10 files, `SHA256SUMS`). Local: this record |

### Acceptance checklist results

| # | Criterion | Result |
|---|---|---|
| 1 | Revision recorded; checkout clean; pinned files unmodified | Pass |
| 2 | Python 3.12.3; venv has fastapi and pydantic | Pass |
| 3 | Target absent before install; failure baseline recorded | Pass |
| 4 | Benchmark bytes match the Git anchor | **Pass via fallback**: Ubuntu regeneration differed (18 values, 1 ULP); the trusted copy was verified on Ubuntu |
| 5 | Atomic install; 644/755 `<deploy-user>:<deploy-user>`; `git status` clean | Pass |
| 6 | `research.anomalies --check`: 94 artifacts | Pass |
| 7 | Smoke test, direct and domain path | Pass: direct 12/12. Server-originated domain path 12/12 with the corrected History expectation; the original 11/12 is kept in the record |
| 8 | Anomaly output identical to the published results, traces and observations | Pass (30/30 assertions) |
| 9 | No missing-manifest or other errors since T1; no restart | Pass |
| 10 | Anomaly Lab renders in an external browser | **BLOCKED**: Alibaba Cloud ICP filing restriction (`403`, `Server: Beaver`, "Non-compliance ICP Filing") |
| 11 | History disabled; no tracked file, Nginx, systemd, firewall, DNS or environment change | Pass: disabled in the backend and blocked by Nginx (403) |
| 12 | Temporary folders removed; evidence retained and verified | Pass |

### Why the verdict is CONDITIONAL PASS

Limitations:
1. **Cross-platform benchmark generation is not byte-identical.** On the server, regeneration differed in 18 of 7,854 numeric values by 1 ULP (6 scenarios), so the fallback transfer of the trusted copy was required.
2. **External browser acceptance is blocked** by the provider's ICP filing restriction. Server-originated domain tests (Steps 8b and 9) do not prove external accessibility.
3. **The deployed JavaScript contains three references to the server's IP origin.** Actual browser API requests remain unverified.
4. Full external UI acceptance, HTTPS and the remaining security-roadmap gates are outside Phase 0.

Separate finding (positive, and not a condition): **reproducibility from trusted inputs holds on the server.** With the trusted benchmark installed, `research.anomalies --check` reproduced all 94 published Phase 5.4 outputs byte for byte, and the API returned results identical to the published research (30/30 assertions).

### Effect on the earlier audit documents (original text kept; status boxes added)

- **Proposal section 2 and option 1** ("generate deterministically during deployment") are not reproducible on this server. Phase 1 planning must use verified distribution of the trusted copy (option 2 or 3), checked against the same Git anchor.
- **Audit section 8 and proposal section 5.6** expected the export to use the domain origin. The deployed JavaScript contains IP-origin references instead (browser requests unverified). This should be resolved in the same-origin phase, not in place.
- **History:** the audit did not know Nginx already blocks `/api/history` (403). Future smoke tests must use `smoke_v2.py`-style direct and public expectations.

### Revised roadmap and approval gates

The same table appears in the [proposal](reproducible-deployment-proposal.md#revised-roadmap-after-phase-0).

| Phase | Scope | Approval gates |
|---|---|---|
| 1. Preparation and preflight | Define a trusted artifact distribution and version-management strategy (for example a versioned, checksummed release asset or a verified operator transfer; a new benchmark version gets a new directory and its own Git anchor, and v1 is never replaced). Production initialization **installs and verifies a trusted benchmark copy**; it never regenerates the benchmark on the target server. Preflight **fails** when a required artifact is missing, incomplete or inconsistent with the trusted Git hashes. Smoke tests keep separate direct (History `200`, `status: disabled`) and public (History `403`) expectations. | Design approval, then code and tests approval, then a separately approved server run |
| 2. Runtime integrity | The runtime verifies **both** the benchmark manifest against the trusted Git anchor **and** each required benchmark file against its expected checksum. A self-consistent but altered manifest and dataset (audit fault scenario 7) must not be accepted. | Approval of code and tests |
| 3. Same-origin API | `NEXT_PUBLIC_API_URL=/` is a **candidate** configuration, not an approved implementation. The design review must establish URL construction: relative API paths; no duplicate slashes; no hard-coded localhost or production IP; Next.js static-export compatibility; local development compatibility; HTTP and HTTPS compatibility; correct `X-Request-ID` behaviour; and regression tests. It also removes the IP origin currently compiled into the export. | Design approval; the implementation, the production rebuild and the deployment each need separate approval |
| 4. Runtime requirements (optional) | A minimal server requirements file, verified by the full test suite | Approval |
| 5. Nginx hardening and HTTPS | Hide the version banner, deny hidden files, confirm the static root, `www` redirect, trusted certificate with renewal. The provider's ICP filing restriction is the **current** deployment blocker for the present hosting. ICP filing is not assumed for every future hosting architecture: if a compliant overseas hosting solution is selected later, the regulatory and infrastructure prerequisites are reassessed. | Hosting and regulatory decision first; each server configuration change approved separately |
| External browser acceptance | Runbook Step 11 on the public domain | The domain must be reachable from outside under the chosen hosting |

Approval gates before any of these phases: review of these four documents, then separately approved Git operations (branch, commit, push, pull request). Each phase above then needs its own approval; none starts automatically.
