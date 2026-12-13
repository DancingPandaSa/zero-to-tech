# Reproducible deployment proposal: Germ Lab on Alibaba Cloud

Date: 2026-12-13. Status: **proposal only.** The Phase 0 commands (section 4) and the smoke test (section 6) were rehearsed locally in a fresh clone, with the paths substituted and `python3` = 3.12.14; both behaved as documented. They have not been run on the server. Every server command is for you to run after you approve the relevant phase. History stays disabled throughout.

Evidence and reasoning are in the [audit](research-artifact-deployment-audit.md); per-artifact data is in the [inventory](research-artifact-inventory.json).

## Status after Phase 0 (added 2026-12-13)

This box was added after the production recovery. The proposal below is the original, kept unchanged as the historical record, except that server identifiers are replaced with placeholders (`$REPO` is the production checkout, `$LOCAL_REPO` the local one, `<deploy-user>`, `<server-public-ip>`, `<public-domain>`). Evidence: [Phase 0 execution record](phase-0-recovery-runbook.md#production-execution-record-2026-12-13-alibaba-cloud).

| Original proposal | Phase 0 finding | Status |
|---|---|---|
| Section 2 (benchmark row), section 3 (Phase 1), section 5.5: generate deterministically on the server, then verify | Regeneration on the server (Ubuntu 24.04, Python 3.12.3, glibc 2.39, x86_64) differed in 18 of 7,854 values by 1 ULP; the anchor check rejected it | **Superseded**: install and verify a trusted copy (option 2 or 3) against the same Git anchor; regeneration stays research-only |
| Section 4: Phase 0 commands | Executed in revised form through the [Phase 0 runbook](phase-0-recovery-runbook.md), using the fallback transfer | **Superseded** by the runbook |
| Section 5.6 and section 6: build and test with the domain origin | The deployed JavaScript contains three references to the server's IP origin; actual browser API requests are unverified | **Open**: Phase 3 |
| Section 6: `history disabled` expects `200` on the public path | The production Nginx answers `/api/history` with `403` before the backend | **Corrected**: separate direct (`200`, `disabled`) and public (`403`) expectations, as in the runbook's `smoke_v2.py` |
| Section 7, criterion 3: browser checks on the public origin | External access is blocked by the hosting provider's ICP filing restriction; server-originated domain tests do not prove external access | **Blocked** |

### Revised roadmap after Phase 0

This supersedes section 3 for Phases 1-5. Phase 0 is closed (CONDITIONAL PASS).

| Phase | Scope | Approval gates |
|---|---|---|
| 1. Preparation and preflight | Define a trusted artifact distribution and version-management strategy (for example a versioned, checksummed release asset or a verified operator transfer; a new benchmark version gets a new directory and its own Git anchor, and v1 is never replaced). Production initialization **installs and verifies a trusted benchmark copy**; it never regenerates the benchmark on the target server. Preflight **fails** when a required artifact is missing, incomplete or inconsistent with the trusted Git hashes. Smoke tests keep separate direct (History `200`, `status: disabled`) and public (History `403`) expectations. | Design approval, then code and tests approval, then a separately approved server run |
| 2. Runtime integrity | The runtime verifies **both** the benchmark manifest against the trusted Git anchor **and** each required benchmark file against its expected checksum. A self-consistent but altered manifest and dataset (audit fault scenario 7) must not be accepted. | Approval of code and tests |
| 3. Same-origin API | `NEXT_PUBLIC_API_URL=/` is a **candidate** configuration, not an approved implementation. The design review must establish URL construction: relative API paths; no duplicate slashes; no hard-coded localhost or production IP; Next.js static-export compatibility; local development compatibility; HTTP and HTTPS compatibility; correct `X-Request-ID` behaviour; and regression tests. It also removes the IP origin currently compiled into the export. | Design approval; the implementation, the production rebuild and the deployment each need separate approval |
| 4. Runtime requirements (optional) | A minimal server requirements file, verified by the full test suite | Approval |
| 5. Nginx hardening and HTTPS | Hide the version banner, deny hidden files, confirm the static root, `www` redirect, trusted certificate with renewal. The provider's ICP filing restriction is the **current** deployment blocker for the present hosting. ICP filing is not assumed for every future hosting architecture: if a compliant overseas hosting solution is selected later, the regulatory and infrastructure prerequisites are reassessed. | Hosting and regulatory decision first; each server configuration change approved separately |
| External browser acceptance | Runbook Step 11 on the public domain | The domain must be reachable from outside under the chosen hosting |

## 1. Target architecture

```mermaid
flowchart LR
    subgraph Server["Ubuntu 24.04 (deploy user)"]
        N[Nginx :80, later :443] -->|static| OUT[frontend/out<br/>or a release directory]
        N -->|/api/ unchanged| U[germ-lab.service<br/>uvicorn 127.0.0.1:8000, 1 worker]
        U --> T[Tracked data:<br/>backend/data, backend/models,<br/>docs/surveillance/phase-5.x]
        U --> BM[(Prepared artifact:<br/>anomaly_benchmark/v1<br/>verified against Git anchor)]
        P[prepare + preflight<br/>run before restart] --> BM
        P --> T
    end
    B[Browser] --> N
```

Principles:
1. **Git is the source of truth.** It holds code, tracked data, and the SHA-256 anchors for anything ignored.
2. **Generated, ignored artifacts are prepared on the server.** They are verified against the Git anchors before the service uses them, and they never overwrite an existing copy.
3. **Preflight fails closed.** No restart happens while any required artifact is missing, corrupt or different from its anchor.
4. **Release checks read response content.** A 200 status alone never passes.
5. **One small server.** The backend runs one worker (about 174 MB warm). The frontend is built only where memory allows (about 805 MB peak).

## 2. Per-artifact strategy

| Artifact | Strategy | Verification |
|---|---|---|
| Anomaly benchmark v1 | **Generate deterministically** with the existing freeze code into a staging folder. Move it into place only after all four files match the Git anchor. Fallback: copy the verified local files. | Hashes in `docs/surveillance/phase-5.4/manifest.json` → `inputs_sha256`, then `python -m research.anomalies --check` |
| Phase 5.1–5.4 outputs | Tracked in Git (unchanged) | Runtime manifest checks plus the optional `--check` runs |
| Knowledge, registry, surveillance and coverage data, `metrics.json` | Tracked in Git (unchanged) | Startup validation and preflight load |
| COVID source zips | Not deployed | n/a |
| History database | Not created (History disabled) | Preflight asserts `HISTORY_ENABLED` is not true |
| `backend/.env` | Manual, mode 0600 | Preflight checks mode and values without printing them |
| Frontend export | Built per release with an explicit `NEXT_PUBLIC_API_URL` | Route files exist; the built origin is the expected one |

Not recommended:
- tracking the benchmark in Git, which would weaken `.gitignore:33` and needs your explicit decision;
- relocating it, which changes the pinned `freeze.py` and would require regenerating frozen outputs;
- placeholder manifests;
- regenerating anything under `docs/surveillance`.

## 3. Implementation phases

Each phase needs your approval before it starts. Phase 0 needs no code change.

| Phase | Content | Changes code | Who runs it |
|---|---|---|---|
| **0. Immediate repair** | Recreate the benchmark on the server with the existing code, verified against the anchor (section 4) | No | You, on the server |
| 1. Preparation and preflight | New `backend/scripts/prepare_research_artifacts.py` and `backend/scripts/check_deployment.py`, with tests | Yes (new files only) | Claude locally, then you on the server |
| 2. Runtime anchor check | `research_lab_repository._benchmark_snapshot` also requires the manifest hash from the Phase 5.4 anchor; regression test for fault scenario 7 | Yes (one repository function plus tests) | Claude |
| 3. Same-origin API base | `frontend/lib/api.js` accepts `NEXT_PUBLIC_API_URL=/`; unit test plus a browser check through a proxy | Yes | Claude |
| 4. Runtime requirements (optional) | A minimal `backend/requirements-runtime.txt` for the server, verified by the full test suite | Yes | Claude, then you |
| 5. Nginx hardening and HTTPS | Dotfile deny rule, static-root check, `www` redirect, certificate and renewal | Server config | You, after a separate review |

Design constraints for phases 1–2:
- **Placement.** Code must not be added to or edited in `backend/research/anomalies/`, `backend/data/surveillance*` or the benchmark folder. Those folders are hashed by the Phase 5.x manifests, so new files there break `--check`.
- **Reuse.** The preparation script reuses the existing `freeze()` by pointing the module-level `DIRECTORY` at a staging path, rather than copying its file-building logic. This keeps one generation code path. `freeze.py` itself cannot take a new parameter, because it is pinned.
- **Idempotency.** Rules for the preparation script:
  - target exists and verifies → exit 0 and change nothing;
  - target exists but differs → exit 1 and change nothing;
  - target absent → generate into staging and verify. If every file matches, `rename` the staging folder into place. If not, delete *only* the staging folder it created and exit 1.
- **Logging.** One line per stage, for example `stage=prepare_benchmark status=verified files=4`. No paths outside the repository, no environment values.
- **Resources.** Preparation takes about 0.1 s and 26 MB. Preflight loads every artifact once, at about 200 MB, so it should not run alongside `next build` on a small server.

## 4. Phase 0: immediate repair with existing code (no code change)

> **Superseded after Phase 0:** the procedure actually executed, including the fallback transfer, is the [Phase 0 runbook](phase-0-recovery-runbook.md). On the production server, regeneration does not reproduce the trusted bytes.

This runs on the server as `<deploy-user>`. It builds the benchmark in a temporary clone, so the live checkout is untouched until the files are proven identical to the Git anchor. The system `python3` (3.12) is enough because generation uses only the standard library.

```bash
# Working directory: $REPO  (read-only checks first)
cd "$REPO"
git status --short
git log -1 --oneline
test -e backend/research/data/anomaly_benchmark/v1 && echo "STOP: benchmark directory already exists" || echo "absent: continue"
grep -c anomaly_benchmark docs/surveillance/phase-5.4/manifest.json    # expect 4

# Generate in a throwaway clone (does not touch the live checkout)
WORK=$(mktemp -d)
git clone --quiet --no-hardlinks "$REPO" "$WORK/clone"
cd "$WORK/clone/backend"
python3 -I -c "import sys; sys.path.insert(0, '.'); from research.anomalies.freeze import freeze; freeze()"

# Verify all four files against the hashes tracked in Git
cd "$WORK/clone"
python3 -I - <<'EOF'
import hashlib, json, pathlib, sys
anchor = json.loads(pathlib.Path("docs/surveillance/phase-5.4/manifest.json").read_text())["inputs_sha256"]
paths = [p for p in anchor if p.startswith("backend/research/data/anomaly_benchmark/v1/")]
bad = [p for p in paths if hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest() != anchor[p]]
print(f"checked={len(paths)} mismatched={bad}")
sys.exit(1 if bad or len(paths) != 4 else 0)
EOF
```

**Fallback.** If the check prints `mismatched=[...]`, the server platform does not reproduce the bytes. Stop: do not copy. Instead, copy the verified local copy from the Mac and repeat the same verification on the server before installing it:

```bash
# Working directory on the Mac: $LOCAL_REPO
scp -r backend/research/data/anomaly_benchmark/v1 <deploy-user>@<server-public-ip>:/tmp/anomaly_benchmark_v1_candidate
```

Install the verified copy only when the check above exits 0:

```bash
# Working directory: $REPO
cd "$REPO"
mkdir -p backend/research/data/anomaly_benchmark
cp -a "$WORK/clone/backend/research/data/anomaly_benchmark/v1" backend/research/data/anomaly_benchmark/.v1.staging
test ! -e backend/research/data/anomaly_benchmark/v1 && \
  mv backend/research/data/anomaly_benchmark/.v1.staging backend/research/data/anomaly_benchmark/v1
ls -l backend/research/data/anomaly_benchmark/v1      # four files, owned by <deploy-user>
```

Then verify with the full reproducibility check, which writes nothing. Use the service's virtual environment (`VENV` is the directory named in `systemctl cat germ-lab.service`; it is not assumed here):

```bash
# Working directory: $REPO/backend
cd "$REPO/backend"
"$VENV/bin/python" -m research.anomalies --check      # expect: PASS: 94 controlled-benchmark artifacts; mode=check
```

No restart is required, because failed loads are not cached. The next catalog request picks up the files. Run the smoke checks in section 6, then delete only the temporary clone: `rm -rf "$WORK"`. Note that deleting even a temporary folder is a deletion; confirm the path first.

## 5. Release workflow (after phases 1–2)

The commands assume `REPO=<production-repo-path>` (the production checkout), the existing `germ-lab.service`, and Nginx serving `frontend/out`. Set `VENV` from the unit file.

### 5.1 Server capacity (read-only, once)

```bash
free -h; swapon --show; df -h /home /var; uname -m; nproc
python3 --version; node --version; npm --version
systemctl cat germ-lab.service          # note ExecStart, WorkingDirectory, EnvironmentFile/--env-file, User
journalctl --disk-usage
```

Decision rule for the frontend build:
- **On the server**, if available memory plus swap is at least 1.5 GB.
- **Otherwise on the Mac**, then copy `out/` with `rsync`. A static export does not depend on the build platform.
- Adding swap is a server configuration change and needs separate approval.

### 5.2 Synchronize

```bash
# Working directory: $REPO
cd "$REPO"
git status --short                      # must be empty; stop otherwise
PREV=$(git rev-parse HEAD); echo "$PREV" > ~/germ-lab-previous-release
git fetch origin main
git log --oneline HEAD..origin/main
git diff --name-only HEAD..origin/main
git pull --ff-only origin main
git log -1 --oneline
```

### 5.3 Dependencies (only when the lock files changed)

```bash
# Working directory: $REPO
git diff --name-only "$PREV" HEAD -- backend/requirements.txt frontend/package-lock.json
# If backend/requirements.txt changed:
"$VENV/bin/python" -m pip install -r backend/requirements.txt --timeout 120 --retries 10
# If frontend/package-lock.json changed (stop germ-lab.service first only if memory is tight):
cd frontend && npm ci && cd ..
```

### 5.4 Environment check (prints no values)

```bash
# Working directory: $REPO/backend
stat -c '%a %U %n' .env                                   # expect 600 <deploy-user>
grep -qiE '^HISTORY_ENABLED=(true|1|yes|on)' .env && echo "STOP: History enabled" || echo "History not enabled"
```

### 5.5 Prepare and verify artifacts (Phase 1 scripts)

```bash
# Working directory: $REPO/backend
"$VENV/bin/python" -m scripts.prepare_research_artifacts          # idempotent; never overwrites
"$VENV/bin/python" -m scripts.check_deployment                    # exit 1 blocks the release
"$VENV/bin/python" -m research.anomalies --check                  # 1 s, about 107 MB
```

The other three `--check` runs (`research.surveillance`, `research.baselines`, `research.leadlag`) together take about 12 s at about 107 MB each. Run them after research-code changes, or on every release if time allows.

### 5.6 Build the frontend

```bash
# Working directory: $REPO/frontend
mkdir -p ~/germ-lab-releases
cp -a out ~/germ-lab-releases/out-"$PREV"                        # rollback copy, outside the repository
NEXT_PUBLIC_API_URL='http://<public-domain>' NEXT_TELEMETRY_DISABLED=1 npm run build
ls out/index.html out/research.html out/surveillance.html out/detective.html out/dashboard.html out/map.html
grep -rl "<public-domain>" out/_next/static/chunks | head -1          # the intended origin is compiled in
```

- `next build` replaces `out/` while Nginx serves it, so expect a few seconds of incomplete files.
- **Atomic alternative** (needs a one-time Nginx root change, Phase 5): build, copy `out/` into `~/releases/<commit>/`, and switch a `current` symlink with `ln -sfn`.
- After Phase 3, `NEXT_PUBLIC_API_URL=/` replaces the hostname, so one build works for HTTP, HTTPS and `www`.

### 5.7 Restart the backend

Restart only when backend code, `backend/.env` or dependencies changed. Artifact preparation alone does not need it.

```bash
sudo systemctl restart germ-lab.service
systemctl is-active germ-lab.service
journalctl -u germ-lab.service --since "-2 min" --no-pager | grep -E "ERROR|Traceback" && echo "STOP: errors" || echo "journal clean"
```

## 6. Smoke tests (content, not status)

> **Corrected after Phase 0:** on the public path, the production Nginx returns `403` for `/api/history`, so the `history disabled` expectation below holds only for direct backend requests. Use separate direct and public expectations (the runbook's `smoke_v2.py`). A test run from the server itself does not prove external accessibility.

```bash
# Working directory: any; uses only the Python standard library
python3 -I - http://<public-domain> <<'EOF'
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
sys.exit(0 if all(ok for _, ok in checks) else 1)
EOF
```

Then repeat the browser checks from the [cloud deployment guide](cloud-deployment-guide.md#7-verify-in-chrome-devtools-on-the-actual-cloud-origin). Every Research Lab tab, including Anomaly Lab, must render its figures and tables. Every request must carry a 32-character `X-Request-ID` that appears in the journal.

## 7. Acceptance criteria

1. The benchmark on the server matches all four anchor hashes, and `research.anomalies --check` passes.
2. The catalog reports `availability: available` with all four sections, 22 scenarios, 8 configurations and the manifest `cbcdf7a0…` in its provenance.
3. All smoke checks in section 6 pass, and the browser checks pass on the public origin.
4. The journal shows no `ERROR` or `Traceback` after a full Research Lab browse.
5. History reports `disabled`; `/api/history` returns 503 `HISTORY_DISABLED`.
6. `backend/.env` is mode 0600. The static root contains only the export, and `/.env` and `/.git/config` return 404 or 403 from Nginx.
7. No file under `docs/surveillance/`, `backend/data/` or `backend/research/anomalies/` differs from Git (`git status --short` is empty).
8. Phases 1–2: preparation is idempotent (a second run reports `verified` and changes nothing). Preflight fails on each audit fault scenario 2–9, including scenario 7. The full backend test suite passes in a clean clone after preparation.
9. A rollback (section 8) has been rehearsed once.

## 8. Rollback

```bash
# Working directory: $REPO
PREV=$(cat ~/germ-lab-previous-release)
git checkout "$PREV"                       # detached HEAD on the previous release; no reset, no force
rm -rf frontend/out && cp -a ~/germ-lab-releases/out-"$PREV" frontend/out    # deletes the failed export; confirm first
sudo systemctl restart germ-lab.service
# re-run section 6, then return to the branch later with: git checkout main
```

The benchmark needs no rollback. It is ignored by Git, the same for every release, and `prepare` never rewrites it. If a future benchmark version is introduced, it gets a new directory (`v2`) and its own anchor; v1 is never replaced.

## 9. Proposed Nginx and systemd hardening (review separately; not applied)

Inspect the current configuration first (`sudo nginx -T`, kept private). Candidate additions:

```nginx
# Inside the existing server block, before the static location
location ~ /\.(?!well-known/) { deny all; }                # .env, .git, editor files
location ~* \.(py|db|sqlite3?|bak|orig|swp|log)$ { deny all; }
location = /docs { return 404; }                          # only if / is ever proxied to FastAPI
```

Other items for the same review:
- confirm that `root` points at the export, not the repository;
- add `server_tokens off;`;
- redirect `www.<public-domain>` to the apex;
- set up HTTPS with a trusted certificate and automatic renewal, then rebuild for `https://`;
- keep request-body logging off.

For `germ-lab.service`, consider:
- `User=<deploy-user>`, `--workers 1`, `--host 127.0.0.1`;
- `--no-proxy-headers` while History is disabled (no client-address logic is needed);
- `NoNewPrivileges=true`, `PrivateTmp=true`, `ProtectSystem=full`;
- `Restart=on-failure`.

Each is a configuration change requiring your approval.

## 10. Open questions for you

1. The server's RAM, swap, disk and CPU architecture (section 5.1), which decide where the frontend is built.
2. Whether the server is in a mainland-China region, and if so the ICP filing status for `<public-domain>`, a prerequisite for public HTTPS on that domain.
3. Whether you prefer the Phase 0 manual repair now, or waiting for the Phase 1 scripts.
4. Whether `www.<public-domain>` should exist.
