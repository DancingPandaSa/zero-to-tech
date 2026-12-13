# Germ Lab research artifact and cloud deployment audit

Date: 2026-12-13 (Asia/Taipei). Repository commit: `8d28c34`. Audit and proposal only: no application code, research data, production server, Nginx, systemd or cloud resource was changed. History stays disabled.

Companion files: [machine-readable inventory](research-artifact-inventory.json) and [reproducible deployment proposal](reproducible-deployment-proposal.md).

## Status after Phase 0 (added 2026-12-13)

This box was added after the production recovery. Everything below it is the original audit, kept unchanged as the historical record; server identifiers are replaced with placeholders. Evidence: [Phase 0 execution record](phase-0-recovery-runbook.md#production-execution-record-2026-12-13-alibaba-cloud).

| Category | Finding |
|---|---|
| **Original assumptions** | Regeneration is deterministic, so deploy-time generation (option 1) is recommended (sections 1, 7). The deployed frontend uses the domain origin (section 8). History is protected at the application layer (section 9). Server size, Nginx and systemd details unknown (section 10). |
| **Confirmed in Phase 0** | Root cause: the ignored, never-committed benchmark (section 2). The production symptom: catalog `partial`, anomaly `503`, a missing-manifest traceback per request. The platform float risk (section 10, item 1) occurred. The ICP question (section 10, item 5) is a real blocker. Failed loads are not cached, so recovery needed no restart. |
| **Disproved in Phase 0** | Deploy-time regeneration is **not** byte-reproducible on the server (Ubuntu 24.04, Python 3.12.3, glibc 2.39, x86_64): 18 of 7,854 values differ by 1 ULP. Option 1 is therefore withdrawn for this server. The section 8 table assumed a domain-origin build; the deployed JavaScript instead contains three references to the server's IP origin (actual browser API requests unverified). |
| **Separate positive finding** | With the trusted benchmark installed, all 94 published Phase 5.4 outputs reproduce byte for byte on the server, and the API returns results identical to the published research. Benchmark *generation* is platform-dependent; analysis *from trusted inputs* is not. |
| **Newly discovered limitations** | External access to the public domain is blocked by the hosting provider's ICP filing restriction. The production Nginx already returns `403` for `/api/history`, a second History layer the audit did not know about. The service is a single uvicorn process on loopback, run by the deploy user. |
| **Readiness** | The section 11 **FAIL** was the verdict at audit time. After Phase 0 the Anomaly Lab is restored (Phase 0: **CONDITIONAL PASS**), but overall deployment readiness is **still not met**: a clean clone still lacks the benchmark, there is no preflight, the runtime check is not anchored to Git, external access is blocked, and HTTPS is absent. |
| **Remaining gates** | The [revised roadmap](reproducible-deployment-proposal.md#revised-roadmap-after-phase-0) (Phases 1-5, then external browser acceptance), each phase approved separately. |

## 1. Executive summary

**Assessment: FAIL for current deployment readiness** (details in section 11).

- **Root cause.** The production error is a missing *generated* artifact, not a code fault. The frozen anomaly benchmark `backend/research/data/anomaly_benchmark/v1/` was created locally by an explicit one-time step (`python -m research.anomalies --freeze`). It sits under the ignore rule `backend/research/data/`. That rule was written a day earlier for downloaded COVID datasets. The benchmark was never committed, and no deployment step recreates it.
- **Scope.** It is the **only** runtime artifact that a clean clone lacks. Every other runtime file is tracked, and a clean clone reproduces the production symptom exactly:
  - the catalog returns HTTP 200 with `availability: "partial"` and an empty Anomaly Lab menu;
  - `GET /api/research/lab/anomaly` returns 503;
  - every catalog request logs the same `FileNotFoundError` traceback;
  - 7 of 725 backend tests fail.
- **The fix is safe and cheap.**
  - Regenerating the benchmark is deterministic: Python 3.12.14 and 3.14.2 both produced **byte-identical** files that match the hashes already recorded in Git (`docs/surveillance/phase-5.4/manifest.json`).
  - It takes 0.09 s and 26 MB, using only the standard library.
  - All 94 committed Phase 5.4 outputs reproduce byte for byte from the regenerated benchmark.
- **Weaker integrity check than it appears.** At runtime the server checks only that the benchmark agrees with its own manifest. A benchmark that was altered, but whose manifest was updated to match, is served as "available" with no error (fault scenario 7). The Git-tracked hash is never consulted.
- **Same-origin API is not supported yet.** An empty `NEXT_PUBLIC_API_URL` builds successfully but makes every API call fail in the browser (`CONFIG_MISSING`). The current workable configuration is the absolute public origin.
- **Server resources.**
  - `next build` peaks at about 805 MB of memory.
  - `requirements.txt` is a full `pip freeze` with about 200 MB of packages the API never imports.
  - Both matter on a small server.

## 2. Confirmed root cause

| # | Evidence | Location |
|---|---|---|
| 1 | The benchmark lives at a fixed path inside the ignored directory | `backend/research/anomalies/freeze.py:9`, `backend/repositories/research_lab_repository.py:32` |
| 2 | Ignore rule; its comment describes only datasets "downloaded by backend/research/download_data.py" | `.gitignore:32-33` |
| 3 | The rule predates the benchmark: added in `383a57a` (2026-12-05). The local benchmark was written 2026-12-06 18:05. `freeze.py` and the Phase 5.4 outputs were committed in `b369053` (2026-12-06 21:26). | `git log -S`, file mtime |
| 4 | The benchmark was never committed in any branch | `git log --all -- 'backend/research/data/*'` returns nothing |
| 5 | Freezing is an explicit, separate CLI step that nothing in deployment runs | `backend/research/anomalies/__main__.py:44-46`; docs/surveillance/phase-5.4-review.md:55 |
| 6 | Runtime reads the manifest first; a missing file raises `FileNotFoundError` | `research_lab_repository.py:33` |
| 7 | The catalog catches it per section, logs a full traceback at ERROR, and still returns 200 | `backend/services/research_lab_service.py:54-56, 141` |
| 8 | The anomaly endpoint converts it to 503 `RESEARCH_ARTIFACT_UNAVAILABLE` | `research_lab_service.py:147-149` |

The design intent is clear from the code. The benchmark is a *generated, frozen, synthetic* artifact. It is not a downloaded dataset, and it is anchored by hashes that are tracked in Git. It was simply filed under the wrong ignore rule.

### What `freeze.py` does

| Function | Lines | Behaviour |
|---|---|---|
| `freeze()` | 22-38 | **Generates only.** It refuses if the v1 directory exists (`:23-24`). It writes the three data files and then the manifest. It is not atomic: it creates the directory, then writes the files. It does not compare its output with any reference. |
| `load()` | 41-48 | **Verifies only.** It checks the generator sources against `configuration_source_sha256`, then each data file against `files_sha256`. The Phase 5.4 build uses it (`__main__.py:15`). |
| `generate()` | `benchmark.py:10-47` | Seeded `random.Random(540100+n)` and `random.Random(540900+n)` generate 22 scenarios × 180 days. Uses the standard library only. |

So `--freeze` generates and never verifies. `load()` and `--check` verify and never generate. Nothing generates *and* checks the result against the Git anchor; the proposal adds that step outside the pinned code.

## 3. Dependency inventory (summary)

The full per-artifact detail (paths, consumers, hashes, sizes, licensing, distribution) is in [research-artifact-inventory.json](research-artifact-inventory.json).

| Artifact | Requirement | In Git | Clean clone | Origin | Missing behaviour |
|---|---|---|---|---|---|
| **Anomaly benchmark v1** (4 files, 806 KB) | Feature-required | **No (ignored)** | **Missing** | Generated (`--freeze`) | Catalog 200 partial; `/anomaly` 503; ERROR traceback per catalog request |
| Phase 5.1–5.4 outputs under `docs/surveillance/` (24 MB runtime) | Feature-required | Yes | Present | Generated, committed | Section unavailable; others stay up |
| `backend/data/medical_knowledge.json` | Startup-fatal | Yes | Present | Authored | API does not start |
| `backend/models/registry.json` (`[]`) | Startup-fatal | Yes | Present | Authored | API does not start |
| `backend/models/covidpred-repro-v1/metrics.json` | Optional | Yes | Present | Generated, committed | `/api/research/covidpred` 404 |
| Surveillance dataset v1 (5 files, 3.8 MB) | Feature-required | Yes | Present | Generated, committed | Symptom Watch 503 |
| Lab coverage v1 (2 files) | Optional | Yes | Present | Generated, committed | Coverage silently becomes "unknown" |
| COVID source zips (3 MB) | Research-only | No (ignored) | Missing | Downloaded, SHA-256 pinned | No runtime effect |
| covidpred model `.txt` files | Research-only | Yes | Present | Generated | None (no model adapters) |
| History SQLite database and backups | Disabled | No (ignored) | Missing | Runtime-created | Session 200 `disabled`; others 503 `HISTORY_DISABLED` |
| `backend/.env` | Optional (defaults) | No (ignored) | Missing | Manual | Defaults apply |
| `NEXT_PUBLIC_API_URL` | Build-time | No | Missing | Manual | Build passes; browser `CONFIG_MISSING` |
| `frontend/data/*` | Build-time | Yes | Present | Authored/generated | Build fails |
| `frontend/out/` | Required | No (ignored) | Missing | Build output | Site down |
| `backend/data/mockInfections.json` (0 bytes) | Unused | Yes | Present | Authored | None; `/api/infections` is an in-code list and no page calls it |

Two structural observations:
- **The runtime depends on `docs/`.** `research_lab_repository.py:21` reads `docs/surveillance/phase-5.x`. A deployment that strips documentation to save space breaks the Research Lab.
- **The research code pins its own folders.** The Phase 5.4 manifest records SHA-256 for every `backend/research/anomalies/*.py` (including `freeze.py` and `__main__.py`) and every `*.json` in the benchmark directory (`__main__.py:33`). The Phase 5.1–5.3 manifests likewise glob `backend/data/surveillance*`. Any edit or **new file** in those folders makes `--check` fail. Fixes must therefore live elsewhere, for example `backend/scripts/`.

## 4. Feature impact matrix

These are the clean-clone results (the same state as production), with History disabled.

| Page | Feature | API | Clean clone result | Content check |
|---|---|---|---|---|
| `/` | Home | none | Works | Static |
| `/dashboard` | Virus Tracker | none (build-time JSON) | Works | Built from `frontend/data/mockInfections.json` |
| `/map` | Infection Map | none | Works | Built from `frontend/data/*.js` |
| `/detective` | Germ Detective analysis | `POST /api/symptoms/analyze` | 200 | Full result keys (`follow_up_questions`, `limitations`, `model_status`…) |
| `/detective` | Knowledge panels | `/api/knowledge/tests`, `/prevention` | 200 | `items`, `reviewed_at` present |
| `/detective` | Research notes | `/api/research/covidpred` | 200 | AUROC, calibration, operating points |
| `/detective` | History | `/api/history/*` | Disabled as required | Session `status: disabled`; save 503 `HISTORY_DISABLED` |
| `/surveillance` | Symptom Watch | `/api/surveillance/{summary,trends,symptoms}` | 200 | `snapshot`, `points`, `distribution` |
| `/surveillance` | Cohort outcomes | `/api/surveillance/outcomes?selection=fever` | 200 | Cohort and outcome accounting keys |
| `/research` | Data Explorer | `/api/research/lab/explorer` | 200 available | 31 series, 3 provenance entries |
| `/research` | Baseline Lab | `/api/research/lab/baseline` | 200 available | points + comparison |
| `/research` | Time Machine | `/api/research/lab/time-machine` | 200 available | curve, heatmap, delays |
| `/research` | **Anomaly Lab** | `/api/research/lab/anomaly` | **503** | `RESEARCH_ARTIFACT_UNAVAILABLE` |
| `/research` | Catalog | `/api/research/lab/catalog` | **200 but `partial`** | `anomaly: unavailable`, 0 scenarios, 0 configurations, 8 provenance entries instead of 14 |

When the benchmark copy is in place, the catalog is `available`, with 22 scenarios, 8 configurations and 14 provenance entries, and `/anomaly` returns 200 (80 KB). The UI degrades honestly: `frontend/components/research/Shared.jsx:72-73` renders "This research section is unavailable … Other research sections remain accessible."

## 5. Clean-clone reproduction

Everything ran in an isolated scratch directory created by `git clone --no-hardlinks` of `8d28c34`. The working repository was not touched. Port 8003 was used; the user's servers were not touched.

| Check | Result |
|---|---|
| Ignored artifacts in the clone | `backend/research/data/`, `backend/.env` and `frontend/.env.local` are all absent, matching production |
| Backend tests (Python 3.14.2) | **718 passed, 7 failed**. The failures are `test_research_lab_api.py` (3), `test_research_lab_hardening.py` (2) and `test_surveillance_anomalies.py` (2), all caused by the missing manifest. The working repository passes 725/725. |
| API probe (24 requests, content-level) | See section 4 |
| Backend log | The exact production traceback, `FileNotFoundError: …/anomaly_benchmark/v1/manifest.json`, at `stage=catalog section=anomaly` |
| Recovery without restart | After a verified copy was placed, the next catalog request returned `available`. Failed loads are not cached; successful loads are (`lru_cache`). |
| Frontend build, `NEXT_PUBLIC_API_URL` empty | Build succeeds (7 static routes, 1.9 MB). The bundle's `request()` compiles to an unconditional `throw new ApiError("NEXT_PUBLIC_API_URL is not set…")`. |
| Benchmark regeneration, Python 3.12.14 | Byte-identical to the local copy and the Git anchor; 0.09 s; 26 MB peak RSS |
| Benchmark regeneration, Python 3.14.2 | Byte-identical |
| Second `--freeze` | `ValueError: Benchmark already frozen; will not overwrite.` |
| `--check` from a regenerated benchmark | 5.1 PASS (15 files), 5.2 PASS (18), 5.3 PASS (18), 5.4 PASS (94); about 107 MB peak each |
| Backend memory | 68 MB idle, 174 MB after every Research Lab section is cached (per worker) |
| Proposal rehearsal | The Phase 0 commands from the proposal (section 4), with `python3` = 3.12.14, ran in a fresh clone: anchor check `checked=4 mismatched=[]`, 5.4 `--check` PASS, `git status` clean. The section 6 smoke test passed 12/12 with a clean log, and exited 1 with three FAILs once the benchmark was removed. |

**Interpreter limitation.** The API and tests ran on Python 3.14.2 because no local Python 3.12 environment has FastAPI installed. Installing one needs approval. Benchmark generation, the part that matters for byte reproducibility, was verified on 3.12.14. It was **not** verified on the production machine (Ubuntu 24.04, Python 3.12.3, unknown CPU architecture); see section 10.

### Fault injection (scratch clone, fresh process per case)

| # | Fault | Catalog | `/anomaly` | Log | Verdict |
|---|---|---|---|---|---|
| 1 | Verified copy | 200 available, 22 scenarios | 200 | none | OK |
| 2 | One byte appended to `observations.json` | 200 partial | 503 | `ValueError: Frozen benchmark integrity check failed` | Fails closed |
| 3 | Truncated `manifest.json` | 200 partial | 503 | `JSONDecodeError` | Fails closed |
| 4 | `labels.json` deleted | 200 partial | 503 | `FileNotFoundError` | Fails closed |
| 5 | Empty v1 directory | 200 partial | 503 | `FileNotFoundError` | Fails closed; `--freeze` would also refuse to repair it |
| 6 | Incompatible schema, manifest hash recomputed | 200 partial | 503 | `KeyError: 'scenarios'` | Fails closed, but only by accident of structure |
| 7 | **One value altered, manifest hash recomputed** | **200 available** | **200** | **none** | **Accepted silently.** Provenance shows manifest `8acdaa97…` instead of `cbcdf7a0…`. The displayed series no longer matches the committed Phase 5.4 results. |
| 8 | One byte appended to tracked `phase-5.4/traces.json` | 200 partial | 503 | `Research artifact integrity check failed` | Fails closed (tracked manifest) |
| 9 | Benchmark and `phase-5.3/results.json` both missing | 200 partial | 503 | `FileNotFoundError` | Sections isolated |

The tracked Phase 5.1–5.4 artifacts are protected by manifests that are themselves in Git. The ignored benchmark is protected only by a manifest stored alongside it. Scenario 7 is the gap: the runtime should also require the manifest hash `cbcdf7a0…` recorded in `docs/surveillance/phase-5.4/manifest.json`.

## 6. Artifact generation dependency graph

```mermaid
flowchart TD
    G[scripts.generate_surveillance<br/>seed 20261206] -->|committed| SD[backend/data/surveillance/*]
    G2[coverage generator] -->|committed| CV[backend/data/surveillance_coverage/v1/*]
    SD --> P51[research.surveillance<br/>docs/surveillance/phase-5.1]
    CV --> P51
    SD --> P52[research.baselines<br/>phase-5.2]
    CV --> P52
    P52 -->|comparison.json| P53[research.leadlag<br/>phase-5.3]
    SD --> P53
    CV --> P53
    SRC[anomalies algorithms, benchmark,<br/>configuration, labels .py] -->|--freeze once| BM[(anomaly_benchmark/v1<br/>IGNORED, not in clone)]
    BM --> P54[research.anomalies<br/>phase-5.4]
    P52 --> P54
    P53 --> P54
    P54 -->|inputs_sha256 anchors BM| BM
    P51 & P52 & P53 & P54 --> API[/api/research/lab/*]
    BM --> API
    DL[research.download_data<br/>network, pinned SHA-256] --> ZIP[(COVID zips<br/>IGNORED, research-only)]
    ZIP --> CP[research.covidpred_reproduction<br/>lightgbm, sklearn] -->|committed| MET[models/covidpred-repro-v1/metrics.json]
    MET --> API2[/api/research/covidpred]
```

Correct execution order on a research workstation is 5.1 → 5.2 → 5.3 → `--freeze` (once, ever) → 5.4. On a deployment server, the only allowed step is **recreating the missing benchmark** (generation verified against the anchor) followed by `--check` runs. Nothing under `docs/surveillance` is rewritten.

## 7. Distribution strategy per artifact

| Approach | Anomaly benchmark | Phase outputs | COVID zips | metrics.json, datasets, knowledge |
|---|---|---|---|---|
| 1. Deterministic generation at deploy | **Recommended.** Stdlib only, 0.09 s, byte-identical on two interpreters, verifiable against the Git anchor. Risk: floating-point platform differences, which the anchor check turns into a safe failure. | Not appropriate (rewrites committed outputs) | n/a | n/a |
| 2. Versioned distribution of verified synthetic artifacts | Workable fallback (for example `scp` of the verified local copy), but manual and untracked | n/a | Not allowed (real data, licence) | n/a |
| 3. Immutable download with checksum | **Fallback** if the production platform does not reproduce the bytes: a release asset verified against the same anchor | n/a | **Keep as is** (already implemented); research workstations only | n/a |
| 4. Selective Git tracking | Possible, but requires narrowing `.gitignore:33` to `backend/research/data/*` plus a negation, because Git cannot re-include files under an excluded directory. That weakens the existing protection, so it needs your explicit decision. | **Already in place** | Never | **Already in place** |

Relocating the benchmark to a tracked folder is **not recommended**. `freeze.py:9` and the repository path would change, and `freeze.py` is pinned in the Phase 5.4 manifest, so the frozen outputs would have to be regenerated.

## 8. Frontend API configuration

- **Single entry point.** `frontend/lib/api.js:3` reads `process.env.NEXT_PUBLIC_API_URL` once. Every call (symptoms, knowledge, research, surveillance, research lab, history) goes through `request()` (`:27-58`).
- **Empty base rejected.** An empty or unset value throws `CONFIG_MISSING` (`:28-31`).
- **Absolute URL required.** `new URL(path, API_URL)` (`:33`) needs an absolute base. `"/"` or `"/api"` would throw `TypeError: Invalid base URL` in the browser.
- **No fallbacks.** No localhost, IP or port fallback exists in `app/`, `components/`, `lib/` or `next.config.mjs`. The only `localhost` in the built bundle is inside a bundled URL-parsing library.
- **Template value.** `frontend/.env.example:2` sets `http://localhost:8000` for local development only.
- **Backend defaults.** `CORS_ORIGINS` defaults to `http://localhost:3000,http://localhost:3005` (`backend/config.py:18`). `PUBLIC_ORIGIN` defaults to `http://localhost:3000` (`:55`), but only History uses it.

| Environment | Works today | Recommended |
|---|---|---|
| Local development (`next dev` on 3000, API on 8000) | `NEXT_PUBLIC_API_URL=http://localhost:8000`, default CORS | Unchanged |
| Public HTTP behind Nginx | `NEXT_PUBLIC_API_URL=http://<public-domain>` (exact browser origin, no `/api`, no port), `CORS_ORIGINS=` empty | Same, until the same-origin option exists |
| Future HTTPS | Rebuild with `https://<public-domain>`. Mixed origins (`www`, IP access) would be cross-origin and fail without CORS. | Same-origin relative mode, so one build serves any origin |
| `<public-domain>` with `www` | Only one origin works per build | Redirect `www` → apex in Nginx, or use same-origin mode |

Proposed change (not implemented): keep `CONFIG_MISSING` for an unset value, so local mistakes stay loud. Also accept the explicit value `NEXT_PUBLIC_API_URL=/`, meaning "same origin". It would resolve against `window.location.origin`, so the built URL is `/api/...` on whatever host served the page. This needs one small change in `api.js`, a unit test, and a browser check through the proxy.

## 9. Security and privacy review

| Topic | Finding | Recommendation (not applied) |
|---|---|---|
| `GET /api/.env` → 404 | The 404 came from FastAPI, not Nginx (the clean clone returns the same JSON `{"detail":"Not Found"}`). The request was proxied to the backend, which serves no files. No leak. | It is internet background scanning. Add defence in depth: an Nginx rule denying dotfiles (`/.env`, `/.git`) and backup/source extensions on the static server. Confirm the static `root` is `frontend/out`, never the repository root. |
| FastAPI `/docs`, `/openapi.json` | Served at the backend root, outside `/api/`. They are reachable through Nginx only if `/` is proxied, which is unverified. | Confirm with `curl -I http://<public-domain>/docs` that it returns 404. |
| Error logging | Each catalog request with a missing benchmark logs a full traceback at ERROR. The traceback holds server paths and request IDs, but no user text. That creates noise and journal growth. | The fix removes the cause. Preflight blocks deploys with missing artifacts. |
| User-text privacy | The access log records method and path only. Symptom text travels in POST bodies, which are not logged. History is disabled. | Keep it so; do not enable request-body logging in Nginx. |
| File permissions | Local `backend/.env` is 0644. It is empty, so no risk locally. | On the server: `backend/.env` 0600, owned by `<deploy-user>`. Nginx (`www-data`) needs read access to `frontend/out` only. |
| Log rotation | journald and Nginx logrotate defaults are unverified | Check `journalctl --disk-usage` and `/etc/logrotate.d/nginx`; set `SystemMaxUse` if the disk is small |
| HTTPS | Not configured. Plain HTTP exposes typed symptom text in transit, even with History off. | Prerequisites: DNS A record for `<public-domain>`; ports 80/443 open in the security group; a trusted certificate with renewal; then rebuild the frontend for `https://`. If the server is in a mainland-China region, domain service needs an ICP filing first (unverified, section 10). |
| COVID source zips | Real (de-identified) records; licence forbids privacy-harming use | Never deploy them; they are research-only |
| History | Disabled by default and verified | Preflight must fail if `HISTORY_ENABLED` is true |

## 10. Remaining uncertainties and blockers

1. **Production float reproducibility is unverified.** `random.gauss` uses `math.log`, `cos` and `sqrt` from the platform's math library. Results were identical on macOS arm64 for 3.12 and 3.14. Ubuntu x86-64 or aarch64 with glibc can, in rare cases, differ in the last bit and therefore in the JSON bytes. The proposed preparation step verifies against the Git anchor and fails closed. If it fails, use the fallback (copy the verified local files and verify them on the server).
2. **Server size is unknown.** Total RAM, swap, free disk and CPU architecture are not known, and `next build` needs about 805 MB. Read-only commands for checking them are in the proposal.
3. **Nginx and systemd configuration were not inspected.** The real `root`, `location` blocks and `germ-lab.service` unit (user, working directory, `--env-file`, proxy-header flags, workers) are unknown.
4. **Python 3.12 API run.** It was not performed locally, because it needs an approved environment installation.
5. **Region and ICP status.** These determine whether `<public-domain>` can serve HTTPS from this server at all.
6. **No timestamp for the original freeze.** It cannot be independently proven to predate scoring; this is already noted in `docs/surveillance/phase-5.5-final-independent-review.md:129`. This audit does not change that conclusion.

## 11. Readiness assessment

**FAIL** for current deployment readiness, for three reasons:
- One public feature, the Anomaly Lab, is unavailable in production.
- A clean clone cannot reproduce a complete deployment.
- No preflight step detects either problem before release, and HTTP 200 responses hide the partial state.

The conditions for **CONDITIONAL PASS** (public synthetic HTTP demo, History disabled) are listed as acceptance criteria in the [proposal](reproducible-deployment-proposal.md#7-acceptance-criteria):
- recreate and verify the benchmark against the Git anchor;
- add the preflight checks;
- pass the content-level smoke tests;
- show a clean journal.

A full **PASS** for public production also needs trusted HTTPS and the open security-roadmap items.

## 12. Changes made by this audit

- Added: `docs/deployment/research-artifact-deployment-audit.md`, `docs/deployment/research-artifact-inventory.json`, `docs/deployment/reproducible-deployment-proposal.md`.
- Not modified: application code, tests, `.gitignore`, research data, frozen outputs, environment files, production resources.
- Scratch work (clones, probes, logs) lives only in the session scratch directory.
