# UUID compatibility fix: implementation and verification report

Date: 2026-12-12 (Asia/Taipei). Status: **locally verified; ready for review, not deployed**. Cloud and HTTPS acceptance remain pending. The user explicitly authorized this targeted fix as an exception to the documentation-only task. No additional History security implementation was authorized or performed.

## Confirmed failure

Before the change, `frontend/lib/api.js:newRequestId()` unconditionally invoked `crypto.randomUUID()` before `fetch()`. In a real Brave/Chromium browser at an ordinary non-loopback HTTP origin, the capability probe returned:

```json
{"secureContext":false,"randomUUID":"undefined","getRandomValues":"function"}
```

The production-export Symptom Watch and Research Lab pages displayed the original runtime error; Research Lab showed an unavailable request ID. The data request was never reached. A successful production build, static navigation and Nginx API response could not detect this browser-side pre-fetch failure.

The second direct call was `GermDetective.jsx:newKey()`. It runs after analysis when dispatching `RESULT_SHOWN`, including when History is disabled, as well as for existing draft/save/delete keys. Fixing only the request helper would leave that path broken. No other direct production frontend calls were found outside the shared utility after the change.

Localhost HTTP was different: the browser reported `secureContext: true` with both cryptographic methods available. The observed non-loopback HTTP reproduction directly supports the root cause; no HTTPS test or cloud connection is implied.

## Minimal implementation

- `createUuidV4()` in `frontend/lib/uuid.js` prefers native `randomUUID()` with its original provider binding. Otherwise it obtains 16 bytes from `getRandomValues()`, sets version 4 and RFC variant bits, and returns canonical hyphenated UUID text.
- `api.js:newRequestId()` uses it and removes hyphens, preserving the existing 32-character lowercase hex `X-Request-ID`. If cryptographic generation fails, it returns the existing `ApiError` shape with explicit `CRYPTO_UNAVAILABLE`, no fabricated ID and no fetch.
- `GermDetective.jsx:newKey()` uses the same utility, preserving the existing hyphenated UUID contract.
- No `Math.random()`, new library, analytical change, server-token change or API response change was introduced. HTTP still lacks transport protection.

The shared request module remains responsible for origin configuration, JSON requests, request tracing and error translation. The utility only supplies IDs. Page components retain their existing data/render responsibilities. The backend remains responsible for medical rules, counting and cohort classification.

## Actual test results

| Run | Command and working directory | Actual result |
|---|---|---|
| Backend baseline | `../.venv/bin/python -m pytest -q`, `backend/` | 725 passed, one telemetry deprecation warning, 40.33 s |
| Frontend baseline | `npm test`, `frontend/` | 105 passed, no skipped tests |
| Regression red run before fix | `node --test tests/uuid.test.js`, `frontend/` | First five targeted caller/error regressions failed, 0 passed; verifies original defect was exercised |
| Frontend after fix | `npm test`, `frontend/` | 114 passed, 0 failed, 0 skipped, 0 cancelled |
| Backend after fix | `../.venv/bin/python -m pytest -q`, `backend/` | 725 passed, one existing FastAPI/OpenTelemetry deprecation warning, 45.55 s |
| Non-loopback export build | `NEXT_PUBLIC_API_URL=http://NON_LOOPBACK_TEST_HOST:3023 npm run build`, `frontend/` | Exit 0; all six application routes exported |
| Localhost export build | `NEXT_PUBLIC_API_URL=http://localhost:3023 npm run build`, `frontend/` | Exit 0; all six application routes exported |
| Real browser, non-loopback HTTP | Temporary same-origin proxy, real production export + browser harness | 23/23 passed; fallback exercised; 15 directly instrumented API responses plus iframe app traffic |
| Real browser, localhost HTTP | Same-origin proxy and matching localhost export | 23/23 passed; native path exercised; 15 directly instrumented API responses plus iframe app traffic |
| Historical History proxy rehearsal | `history-operations.md` section 10 | Reported prior 7/7; not rerun as seven History mutation checks in this task |
| HTTPS browser | Not run | Pending: user has no trusted local certificate; no certificate/trust installation or warning bypass |
| Actual Alibaba Cloud | Not run | User deployment/reverification required; no remote commands performed |

Builds used explicit process variables; private environment files and Next.js configuration were not edited. The non-loopback host above is deliberately redacted. Machine-readable results, log digests and source-integrity evidence are in [uuid-compatibility-evidence.json](uuid-compatibility-evidence.json).

The nine added Node tests cover secure fallback/header formatting and unchanged credential options, explicit no-crypto/no-request failure, network error identity, backend error preservation, shared Detective call site, native provider binding, exact version/variant bits, canonical unique IDs with `Math.random` forbidden, and explicit utility failure. They do not merely increase test totals. The first five were observed failing before implementation; the four utility-focused cases were added after implementation.

## Browser verification scope

The browser harness calls real APIs and loads the built pages in a same-origin iframe. It does not mock backend payloads. A temporary static/API proxy preserves `/api` paths to the History-disabled local backend. Tests cover:

- Home and five navigation destinations on each exported page; Tracker SVG figures and local synthetic ward examples.
- Synthetic Detective analysis with rendered extracted clues and History disabled, including the post-result UUID call site.
- Knowledge/test/prevention and research-note APIs.
- Surveillance summary, symptoms, trends, outcomes, rendered snapshot and both trend charts; 7D display selection and an outpatient filter confirmed by three successful filtered API responses.
- Research catalog and all four data APIs; Data Explorer, Baseline Lab, Time Machine and Anomaly Lab rendered figures.
- An intentionally invalid research series receives 422 with the existing `ApiError` code/status/request ID contract.
- All observed direct API trace headers retain their required format. The temporary proxy also recorded 64 requests across the two original complete runs: 62 successful 200 responses and two intentionally triggered 422 responses; every request ID was valid.
- Temporary copies of exported HTML were instrumented to collect uncaught exceptions, unhandled rejections and `console.error` without suppressing them. Checks inspect the previous page before switching and the final page at completion. No captured errors occurred in those runs. This is not a claim that all possible browser errors, browser extensions, access-log warnings or every interaction were audited.

The same tests were subsequently rerun on localhost using the saved reusable test server. The 64-request count above refers specifically to the original paired run's log, not cumulative reruns.

## Reproduce the browser checks without new dependencies

Use isolated temporary copies only; never publish the test page or test server. These are local development tools, not production infrastructure. Synthetic test requests include a symptom-analysis POST but no History save/delete. The saved server refuses startup if the upstream History session is not disabled. Its default listener is loopback; exposing it to a LAN requires explicit operator approval and synthetic data only.

Terminal 1, from `backend/` with the existing environment:

```bash
HISTORY_ENABLED=false CORS_ORIGINS= ../.venv/bin/python -m uvicorn main:app \
  --host 127.0.0.1 --port 8029 --no-proxy-headers
```

Terminal 2, from the repository root; choose a fresh temporary directory rather than an application/static deployment directory:

```bash
cd frontend
NEXT_PUBLIC_API_URL='http://localhost:3023' npm run build
cd ..
python3 - <<'PY'
import shutil
from pathlib import Path
site = Path('/tmp/germ-lab-uuid-check/site')
site.mkdir(parents=True, exist_ok=True)
shutil.copytree('frontend/out', site, dirs_exist_ok=True)
PY
node frontend/tests/browser/deployment-build.cjs /tmp/germ-lab-uuid-check/site
python3 frontend/tests/browser/deployment-server.py \
  --site /tmp/germ-lab-uuid-check/site --port 3023 --backend-port 8029 \
  --evidence /tmp/germ-lab-uuid-check/requests.jsonl
```

Open `http://localhost:3023/deployment-test.html` in a real browser and wait for the final 23/23 result. The builder uses the already-installed Next.js webpack package; no package installation is needed. The HTML instrumentation exists only in the temporary copy, not source app pages or `frontend/out/`.

For the separately authorized non-localhost HTTP check, use your actual LAN HTTP origin in the build variable, recopy/rebuild the temporary test site, start the test proxy with `--host 0.0.0.0`, and open that exact non-loopback origin's test page. Do not substitute localhost, an insecure-origin browser exception, a mocked crypto object or a bypass flag for this check. Rebuild again for localhost if switching back, since the iframe uses the real app's baked origin. Stop only the processes you started with Ctrl+C. No browser trust or server configuration changes are needed.

## Source integrity and scope evidence

A pre-change SHA-256 snapshot contained 671 existing files across backend, frontend and docs, excluding generated/dependency/cache directories. Comparing it after implementation identified exactly five changed pre-existing files: the two frontend callers, root README and two History documentation files. All other captured originals matched. Added files are listed below. Git diff independently shows no backend source/data/configuration modifications.

All seven v4 rule files also match their declared hashes in `blind_v2/MANIFEST.json`, not merely the pre-change snapshot. Protected examples:

| Original file | SHA-256, unchanged |
|---|---|
| `backend/services/symptom_extractor.py` | `371df74805e82b04620362c859c0d2adccb8c36724f1a4d0a06d6c3985270b1e` |
| `backend/services/analysis_service.py` | `37e516f0676343c0fb2c4e89989cedaf26f40c37f0f515fa0f5442932d010673` |
| `backend/tests/fixtures/blind_v2/MANIFEST.json` | `b42ba4b8f93caa589e3e3013e23d471567860ebdcb0c9a911d26f14adbbf3a7f` |

Captured backend files (182), backend data (9), research code (43), NLP parts (5), fixtures (8), local frontend data (4), existing surveillance documentation/artifacts and captured practice files all remain unchanged. The snapshot is an integrity check of captured files, not a backup/erasure guarantee or a security audit of private settings. No real health data was introduced.

## Modified-file summary

| File | Purpose |
|---|---|
| `frontend/lib/uuid.js` (new) | One secure UUID implementation with native and compatible paths |
| `frontend/lib/api.js` | Reuse UUID and translate cryptographic failure into `ApiError` |
| `frontend/components/GermDetective.jsx` | Reuse UUID for existing draft/idempotency key generation |
| `frontend/tests/uuid.test.js` (new) | Nine regression/unit checks |
| `frontend/tests/browser/deployment.js` (new) | Real API and exported-page browser checks |
| `frontend/tests/browser/deployment-build.cjs` (new) | Bundle isolated test page and instrument temporary HTML only |
| `frontend/tests/browser/deployment-server.py` (new) | Reproducible synthetic-only static/API proxy, History-disabled guard |
| `README.MD` | Consolidate into instructor's five required sections, correct status/configuration, link detailed guides |
| `docs/germ-detective/history-design.md` | Update local completion/cloud distinction; correct permission-control claim |
| `docs/germ-detective/history-operations.md` | Replace stale deployment status, retain Apache historical record |
| `docs/deployment/cloud-deployment-guide.md` (new) | Nginx comparison, troubleshooting, manual deployment commands and request-flow learning guide |
| `docs/deployment/post-phase-6-security-roadmap.md` (new) | Prioritized risks, controls, criteria/dependencies and release blockers; planning only |
| `docs/deployment/uuid-compatibility-report.md` (new) | Implementation/test report and reproducible instructions |
| `docs/deployment/uuid-compatibility-evidence.json` (new) | Sanitized actual results and integrity evidence |

The consolidated README preserves useful setup, architecture, API, metric, safety, testing, research and troubleshooting information from the removed backend/frontend READMEs without restoring stale statements (for example, that the map is a placeholder or Phase 4.2 has not begun). Git still retains the earlier versions. The five instructor sections remain top-level; detail is linked instead of duplicated across many top-level sections.

## Remaining limitations and review stop

- No trusted HTTPS browser check; explicitly deferred by the user. Native UUID behavior on localhost is not proof of deployed TLS.
- No updated cloud deployment/browser result. Nginx configuration, target Python 3.12 dependencies, background persistence and production security were not independently verified remotely.
- Real browser coverage uses one desktop Brave/Chromium installation and a same-machine LAN-address HTTP origin, not a public Internet host, Chrome-specific certification, physical mobile device, exhaustive UI test or accessibility audit.
- Existing History session/CSRF/retention tests passed, but no new History mutation browser exercise or production security feature was added. The prior 7/7 proxy result remains historical evidence.
- A browser without both cryptographic capabilities fails explicitly. A browser lacking fundamental supported JavaScript/Web Crypto facilities is not made compatible through insecure randomness.
- Build output currently reflects the last local test origin. It is ignored/generated and must be rebuilt with the reviewed cloud origin before publishing.
- No new dependencies, source dataset/research changes, remote modifications, History enablement, commits, pushes or deployments. Review the diff and [manual guide](cloud-deployment-guide.md) before taking the next operational step. The security roadmap needs separate approval before implementation.
