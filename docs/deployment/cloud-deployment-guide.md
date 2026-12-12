# Cloud deployment comparison and manual learning guide

Date: 2026-12-12 (Asia/Taipei). No remote commands, Nginx changes or deployments were performed for this update. Use synthetic examples only. History remains disabled on the cloud server.

## Two different rehearsals

| Requirement | Local History Phase 6 rehearsal | Existing Alibaba Cloud rehearsal | Remaining verification |
|---|---|---|---|
| Platform | macOS, Apache proxy, isolated local ports | User reports Ubuntu 24.04 LTS, Python 3.12.3, Nginx port 80 | Record target package versions and release ID |
| Static frontend | Next.js export through Apache | User reports successful production build and HTTP navigation | Check every direct route, assets and route data after update |
| API | Loopback Uvicorn, same-origin `/api` proxy | User reports Uvicorn `127.0.0.1:8000`, Nginx API response | Full browser API/filters/tabs, not just a curl 200 |
| History | Enabled only in isolated synthetic local lifecycle exercises | Disabled | Keep disabled until History security gates pass |
| Persistence | Local restart, backup and restore exercises recorded | Not established | Reboot/process supervision and persistent volume checks |
| HTTPS | Historical isolated local exercise; not a current trusted-certificate browser check | Not verified | Valid trusted certificate, renewal, browser checks; no bypass |
| Client address trust | Local rehearsal only | Actual forwarding policy not independently inspected | Trusted proxy allowlist and forged-header tests |
| Security acceptance | Local prototype only, documented blockers | Not established | Complete the [security roadmap](post-phase-6-security-roadmap.md) |
| UUID browser behavior | Fresh local production-export tests: localhost and LAN HTTP passed | Old export showed runtime failures in two pages | User must deploy reviewed fix and repeat browser acceptance |

Apache is a historical reference, not a proposed cloud replacement. Preserve Nginx. Both proxies must preserve `/api/*` paths, serve exported routes and assets, protect private files and forward only reviewed metadata. Nginx `proxy_pass` URI/trailing-slash choices affect paths; inspect the actual configuration before proposing any change. Do not paste private `nginx -T` output into public tickets.

## Root cause and compatibility fix

`frontend/lib/api.js` generated `X-Request-ID` before invoking `fetch`. It called `crypto.randomUUID()` unconditionally. Ordinary non-localhost HTTP is not a secure context, so that method can be absent even though `crypto.getRandomValues()` exists. The displayed failure occurred before the data request. A second direct call in `GermDetective.jsx` generated result/draft/idempotency keys after analysis and could fail too, even with History disabled.

`frontend/lib/uuid.js` now prefers native UUIDs and otherwise uses 16 cryptographically random bytes with UUID v4 version/variant bits. The shared request helper strips hyphens exactly as before. No noncryptographic fallback is used; unavailable cryptographic randomness produces an explicit failure. Session and CSRF secrets remain server-generated and unchanged. Native [randomUUID](https://developer.mozilla.org/en-US/docs/Web/API/Crypto/randomUUID) is restricted to secure contexts; [getRandomValues](https://developer.mozilla.org/en-US/docs/Web/API/Crypto/getRandomValues) is also available in insecure contexts. HTTP compatibility is for synthetic rehearsal, not public health-data security.

## Manual update after review and approval

These are **commands for you to execute after approving the diff**, not actions already performed. Substitute your reviewed branch, server account, repository path and public origin. No real server address or private value is included. Stop if the working tree is dirty or the branch/upstream is unexpected; do not force-reset, delete, or overwrite it.

### 1. Review locally

From the repository root:

```bash
git status --short
git branch --show-current
git diff --check
git diff -- README.MD frontend/lib/api.js frontend/components/GermDetective.jsx
git diff -- docs/germ-detective/history-design.md docs/germ-detective/history-operations.md
cat frontend/lib/uuid.js
cat frontend/tests/uuid.test.js
ls docs/deployment
```

`git diff` does not show untracked files; open every new file listed by `git status`, including the browser harness, server, report and evidence. Inspect them before staging. Then run the verification commands from the report. Do not stage `.env`, build output, database files or temporary evidence containing addresses.

### 2. Commit and push the approved change

```bash
git add README.MD frontend/lib/api.js frontend/lib/uuid.js frontend/components/GermDetective.jsx
git add frontend/tests/uuid.test.js frontend/tests/browser/deployment.js frontend/tests/browser/deployment-build.cjs frontend/tests/browser/deployment-server.py
git add docs/germ-detective/history-design.md docs/germ-detective/history-operations.md
git add docs/deployment/cloud-deployment-guide.md docs/deployment/post-phase-6-security-roadmap.md docs/deployment/uuid-compatibility-report.md docs/deployment/uuid-compatibility-evidence.json
git diff --cached --check
git diff --cached --stat
git diff --cached
git commit -m "Fix browser UUID compatibility and document deployment gates"
git push origin YOUR_REVIEWED_BRANCH
```

Explicit paths limit the commit to reviewed work. Use the actual branch; this guide does not authorize merging unrelated work or force-pushing. If the cloud follows `main`, first use your normal reviewed merge process, then update that branch on the server.

### 3. Connect and inspect the server

```bash
ssh YOUR_USER@YOUR_SERVER
cd /path/to/zero-to-tech
git status --short
git branch -vv
git log -1 --oneline
```

Confirm the correct checkout and expected clean state. Keep History disabled in the existing private backend configuration; do not print its secrets. Do not change Nginx or its root for this fix.

### 4. Pull the reviewed release

```bash
git fetch origin YOUR_DEPLOYMENT_BRANCH
git log --oneline HEAD..origin/YOUR_DEPLOYMENT_BRANCH
git diff --name-only HEAD..origin/YOUR_DEPLOYMENT_BRANCH
git pull --ff-only origin YOUR_DEPLOYMENT_BRANCH
git log -1 --oneline
```

The first commands preview incoming commits and paths. Pull only if they match the approved scope. `--ff-only` refuses an unexpected merge. Record the previous and new release IDs and preserve your existing known-good export through your normal release/rollback process before rebuilding. A production build writes `out/`; if Nginx serves that directory directly, files become visible during rebuilding. Use a separate approved staged-release workflow before production use rather than claiming this in-place rehearsal is atomic.

### 5. Install only if needed and build

```bash
cd frontend
node --version
npm --version
```

No package or lockfile change is needed for this fix. If `node_modules` is already intact, skip installation. If absent, or an independently reviewed lockfile change requires it, run `npm ci` yourself. No backend dependency installation is required here.

```bash
NEXT_PUBLIC_API_URL='http://YOUR_TEST_HOST' npm run build
ls -lh out/index.html out/surveillance.html out/research.html
```

Use the exact browser-facing origin, including a nondefault port if applicable. Do not append `/api` or `:8000`. The uppercase host above is a placeholder to replace before building. When trusted HTTPS is separately configured and accepted, build with that HTTPS origin. A process variable overrides leftover `.env.local` configuration without editing it.

Serve the new `out/` through the **existing** static-root publishing arrangement. If it already points at this directory, no Nginx reload is required for new static files. Do not publish test harness files from `/tmp`. Verify new assets after a hard reload; cached old JavaScript can reproduce the old error.

### 6. Backend restart decision

**This frontend-only source fix does not require restarting FastAPI.** Existing backend source/configuration and API contracts are unchanged. Avoid starting a second process on port 8000. Read-only checks:

```bash
ss -lntp | rg ':8000'   # use grep if rg is not installed
curl -i http://127.0.0.1:8000/api/knowledge/tests
curl -i http://127.0.0.1/api/knowledge/tests
```

Use the public origin rather than loopback for the final external check, especially with name-based virtual hosting. If future approved backend work needs a restart, first identify whether it uses systemd or a manually managed process; use that owner's documented restart procedure. A command such as `sudo systemctl restart germ-lab` is valid **only if that exact unit was independently created and approved**. No such unit or background persistence has been verified here; do not invent one or use `killall`.

### 7. Verify in Chrome DevTools on the actual cloud origin

Open DevTools → Network, preserve the log, disable cache while DevTools is open and hard-reload. In Console inspect:

```js
window.isSecureContext
typeof globalThis.crypto?.randomUUID
typeof globalThis.crypto?.getRandomValues
```

Non-localhost HTTP should use the fallback when `randomUUID` is absent. Trusted HTTPS should expose the native path in supported browsers; HTTPS testing is still pending. Never change trust settings or bypass certificate warnings to make a check pass.

| Page | Required real-browser check |
|---|---|
| Home | Navigation and direct routes; correct release's assets |
| Virus Tracker | Local cards, date filters, charts and tables |
| Infection Map | Three hypothetical ward examples, bed-status labels and tables; no remote map feed is expected |
| Germ Detective | Submit synthetic English text, follow-up/result rendering, knowledge panels; History controls stay disabled |
| Symptom Watch | Summary, symptoms, trends and cohort outcomes JSON; snapshot/chart data; apply visit filter and date changes |
| Research Lab | Data Explorer, Baseline Lab, Time Machine and Anomaly Lab; verify each selected API response and figure |

For each API request inspect the URL, status, response JSON, and `X-Request-ID`: 32 lowercase hexadecimal characters. Response IDs should be traceable in backend logs. Confirm no original UUID error or new exception, and no misleading conversion of null to zero. A successful page shell or curl result alone is insufficient. Expected validation failures should retain their error code/status/request ID. Keep History disabled and do not save real text. Record results before declaring the cloud defect resolved.

## Troubleshooting retained from the deployment course

| Symptom | Read-only diagnosis | Next action for the learner |
|---|---|---|
| Git pull names a removed branch | `git status`; `git branch -vv` | Select the intended existing deployment branch after reviewing local changes; use explicit `--ff-only`, never a forced reset |
| Python `ensurepip` unavailable | `python3 --version`; check installed matching venv support | If needed, separately approve/install Ubuntu's matching `python3.12-venv`, then create the intended environment; do not overwrite a working one |
| pip download timeout | Check network, index and interpreter | Retry existing requirements with `python -m pip install -r requirements.txt --timeout 120 --retries 10`; do not substitute unreviewed packages |
| npm `EJSONPARSE` | From `frontend/`, inspect `package.json` and `package-lock.json`; `node --version` | Restore valid reviewed files if actually damaged; wrong directory is not fixed by repeatedly reinstalling |
| `next start` fails with export | Check `next.config.mjs` | Serve `out/`; no Next.js runtime server is needed |
| Direct page 404 or route-data error | Inspect generated `.html`, `.txt` route data and `_next` assets in Network | Compare with existing Nginx static mapping; propose configuration changes separately, do not blindly add redirects |
| API 404 through proxy | Compare direct `/api/knowledge/tests` with same-origin proxy response | Check URI preservation, host and active root; do not remove `/api` inadvertently |
| API unreachable / 502 | `ss -lntp`; loopback curl; read relevant Uvicorn/Nginx error logs privately | Identify stopped upstream or port mismatch before changing configuration |
| Browser calls localhost on cloud | Inspect Network request origin and built configuration | Rebuild with public frontend origin; `.env.local` can override `.env.production` |
| UUID error persists | Check actual served release/chunk and browser crypto capabilities | Hard-reload reviewed new export, verify request header, do not disable browser protections |

`sudo nginx -T` is an inspection command for the operator, but its output can expose private configuration. Use it locally only when needed and redact before sharing. No Nginx edits are part of this task.

## Learning: follow one request

```mermaid
sequenceDiagram
    participant UI as Symptom Watch / Research Lab
    participant API as lib/api.js
    participant UUID as lib/uuid.js
    participant Proxy as Existing Nginx
    participant Backend as FastAPI
    UI->>API: getSurveillanceDashboard / getResearchLab
    API->>UUID: createUuidV4()
    UUID-->>API: native UUID or secure random-byte UUID
    API->>Proxy: /api/... + X-Request-ID
    Proxy->>Backend: Same path to loopback upstream
    Backend-->>API: JSON + trace header
    API-->>UI: Response or ApiError
    UI->>UI: Existing rendering, tables and state panels
```

A static export can build successfully without executing browser-only request paths. A reverse-proxy 200 proves only that request, not that a browser can generate its trace ID. Capability detection checks a method's availability instead of assuming every browser origin has the same APIs. UUIDs here correlate requests or identify existing drafts; they are not authentication tokens. The secure byte fallback repairs compatibility without changing medical or analytical behavior.

Practise in order: identify the request in DevTools; find its client function in `api.js`; follow the corresponding FastAPI router/service/repository; compare JSON with the rendered figure; deliberately request an invalid synthetic parameter to inspect the standard error; then repeat after rebuilding for a different origin. Keep private configuration and real health information out of screenshots and logs.
