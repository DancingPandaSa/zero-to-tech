# Germ Lab

An English-only portfolio project combining healthcare data engineering, full-stack development and reproducible respiratory-surveillance research. Synthetic examples support learning; this is not a diagnostic tool, a validated prediction system or medical advice.

## 1. Project Overview

### Pages and data sources

| Route | Module | Data and purpose |
|---|---|---|
| `/` | Home | Static project introduction and navigation |
| `/dashboard` | Virus Tracker | Local synthetic laboratory-result items; testing, positivity and first-observed positive counts |
| `/detective` | Germ Detective | FastAPI rule-based English symptom extraction, follow-up questions and cited educational information |
| `/map` | Infection Map | Three hypothetical ward layouts and local synthetic bed-status examples; not actual hospital geography or an infection feed |
| `/surveillance` | Symptom Watch | Linked synthetic encounters, symptoms and laboratory results through validated surveillance APIs |
| `/research` | Research Lab | Read-only, precomputed, versioned synthetic research artifacts, methods and provenance |

Analysis History is part of Germ Detective, not another navigation page. **History development Phases 1–6 are completed for the local prototype and deployment rehearsal.** This is distinct from the earlier visual-design Phase 6. Saving is voluntary, original text requires separate consent, and nothing is saved automatically by analysis. History remains disabled on the cloud server. Completion of the local phases does not establish public-production security acceptance.

- [History design, contracts and public-release blockers](docs/germ-detective/history-design.md)
- [History operations, backup/restore and local rehearsal evidence](docs/germ-detective/history-operations.md)
- [Deployment verification and UUID implementation report](docs/deployment/uuid-compatibility-report.md)
- [Cloud comparison, troubleshooting and manual update guide](docs/deployment/cloud-deployment-guide.md)
- [Post-Phase 6 security proposal — planning only](docs/deployment/post-phase-6-security-roadmap.md)

### Validated meanings and limitations

Virus Tracker uses one laboratory **result item** per target, not one unique patient per test. Positivity is positive items divided by positive-or-negative items; repeat tests count. Pooled influenza sums A/B numerators and denominators rather than averaging percentages. New cases mean the earliest observed positive collection date per patient and pathogen across the full dataset, before date filtering. Dates are inclusive in the source UTC+08:00 timezone. This is not lifetime incidence, reinfection classification or proof of hospital acquisition. Zero denominators remain unavailable.

Symptom Watch counts distinct patients using approved encounter and symptom eligibility rules; symptoms overlap. Symptoms use visit dates, laboratory positives use specimen collection dates, and historical `as_of` controls available revisions. Independent feed coverage can be complete, partial, missing or unknown. Observed evidence, complete counts, unavailable values and genuine zero are distinct. Cohort outcomes require explicit encounter links and use an experimental seven-day window, not a clinical standard. [Surveillance documentation](docs/surveillance/phase-4.1-definitions.md) defines the complete cohort contract.

Germ Detective preserves the frozen v4 rules. Unknown symptoms are not absent. Person and time annotations do not establish a clinical diagnosis; current safety-rule limitations are documented in [medical safety](docs/germ-detective/medical-safety.md). No model is approved for individual probabilities: predictions remain unavailable. Research findings are synthetic or explicitly identified public-source reproductions, never clinical validation. [Architecture](docs/germ-detective/architecture-v4.md), [testing](docs/germ-detective/testing.md) and the [Germ Detective index](docs/germ-detective/README.md) retain detailed learning material.

## 2. Technology Stack

| Layer | Technologies and responsibilities |
|---|---|
| Frontend | Next.js 16 App Router, React 19, JavaScript, CSS tokens, native SVG charts; existing Anime.js motion respects reduced-motion preferences |
| API | Python, FastAPI, Uvicorn, Pydantic; routers → services → repositories |
| Data | JSON/JSONL synthetic datasets and frozen research artifacts; SQLite for optional, consent-based History |
| Research | Isolated Python research modules; pinned dependencies include numerical/statistical and experimental ML tools, not a deployed validated predictor |
| Verification | pytest, Node's built-in test runner, static production builds and real browser integration checks |
| Deployment | Git/GitHub, Ubuntu 24.04 LTS, Nginx static hosting and same-origin reverse proxy; Uvicorn loopback binding |

The user reports Python 3.12.3 on Alibaba Cloud. The current local backend suite runs in the existing Python 3.14 environment; this is not proof of identical cloud dependency behavior. Check the target interpreter and `pip check` there. Keep the existing requirement files and lockfile; no dependencies were added for the UUID fix.

### Repository structure and boundaries

```text
frontend/
  app/                 Routes and shared layout
  components/          Page and feature UI components
  css/                 Shared tokens and feature styles
  data/                Page copy, local synthetic Tracker and ward-map examples
  lib/api.js           Shared API requests, configuration, tracing and errors
  lib/uuid.js          Browser cryptographic UUID compatibility
  lib/                 Display helpers, chart utilities and Tracker statistics
  tests/               Node tests and isolated browser harnesses
  out/                 Generated static export, ignored by Git
backend/
  main.py              Application assembly, middleware and routers
  config.py            Environment settings
  routers/             HTTP interfaces
  schemas/             Validated request/response contracts
  services/            Analysis, surveillance, research and History behavior
  repositories/        Data access, validation and SQLite connections
  data/                Approved datasets and knowledge sources
  research/            Offline, reproducible experiments
  models/              Model registry and research documentation
  scripts/             Evaluation and operational command-line tools
  tests/               API, service, data-integrity and regression tests
  practice*.py         Independent practice files; not production entry points
docs/                  Design, research, deployment and learning guides
```

Research code stays separate from production aggregation; the Research Lab serves validated artifact selections instead of rerunning experiments in the browser. The frozen extractor, datasets, coverage metadata, research outputs and practice files remain unchanged by this fix. Shared UI tokens, headings, state panels, chart conventions, legends and table alternatives remain in place; no UI redesign was performed.

## 3. Local Development

### Backend

Commands below are instructions for a new setup, not installations performed by this task. Run only the command text, without your terminal prompt or previous output.

```bash
git clone https://github.com/DancingPandaSa/zero-to-tech.git
cd zero-to-tech
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-dev.txt
python -m pip check
cd backend
cp -n .env.example .env
python -m uvicorn main:app --env-file .env --no-proxy-headers --host 127.0.0.1 --port 8000 --reload
```

Skip cloning, environment creation or installation when already set up. `main:app` means the `app` object in `backend/main.py`. It is not `main:spp`, `fast dev`, or the package-extra string `fastapi[standard]`. Without a `pyproject.toml`, `uv add` is not the project's setup path; use the existing requirements. Swagger UI is at `http://localhost:8000/docs`.

In another terminal, verify a real endpoint:

```bash
curl -i http://localhost:8000/api/knowledge/tests
curl -i http://localhost:8000/api/symptoms/analyze \
  -H 'Content-Type: application/json' \
  -d '{"message":"I have a cough for two days.","answers":{},"context":{"duration_days":null}}'
```

`/profile` and `/analyze` are practice routes, not the official application API. A trailing backslash must be the last character on a continued shell line. A Chrome DevTools metadata 404 is separate from application endpoint failures; Ctrl+C's `KeyboardInterrupt` normally means you stopped the server.

### Frontend

Open another terminal from the repository root:

```bash
cd frontend
npm ci
cp -n .env.example .env.local
npm run dev
```

Open `http://localhost:3000`. The template sets `NEXT_PUBLIC_API_URL=http://localhost:8000`; local API CORS defaults allow the documented frontend origins. The browser makes the API call directly; the Next.js development server is not the backend.

`npm run build` writes `frontend/out/`. **Do not use `npm run start` for this project's `output: "export"` configuration.** Static hosting serves the export; clean route handling must map `/research` to `research.html` and serve Next.js assets/route data. A basic file server may require explicit `.html` when opening a route directly.

### Tests and research reproduction

```bash
# Repository root
cd backend
../.venv/bin/python -m pytest -q
# Return to root, then frontend
cd ../frontend
npm test
npm run build
```

Use your actual interpreter path if your environment lives under `backend/.venv`. `requirements.txt` is the existing pinned application environment; `requirements-dev.txt` includes it plus test tools. `requirements-research.txt` documents offline research requirements and the separate Python 3.12 medspaCy environment. Do not assume all research dependencies are absent from the current runtime requirements.

Optional learning commands from `backend/`:

```bash
python -m scripts.evaluate_extractor
python -m scripts.evaluate_extractor tests/fixtures/symptom_context_dev.jsonl
python -m scripts.benchmark_extractor --versions v2 v3 v4 --details
python -m research.surveillance --check
python -m research.baselines --check
python -m research.leadlag --check
python -m research.anomalies --check
```

The `--check` research modes reproduce and compare without replacing approved outputs. Do not regenerate frozen datasets to improve correlations. Tracker's `npm run mock:infections` writes its synthetic file; use it only for a separately approved data change, not routine deployment. Existing fixture hashes and regression tests protect version boundaries. Independent v4 blind validation remains pending; earlier sets were used in development.

### Verification status

| Evidence | Result | Meaning |
|---|---|---|
| Reported History Phase 6 baseline | 725 backend tests, 105 frontend tests, 7/7 browser proxy checks | Prior local Apache History rehearsal; not cloud security acceptance |
| Fresh UUID verification | 725 backend tests, 114 frontend tests | Nine added frontend regressions; one existing backend telemetry deprecation warning |
| Fresh real-browser checks | 23/23 localhost HTTP and 23/23 non-localhost HTTP | Production export, same-origin temporary proxy, History disabled |
| Fresh production builds | Localhost and non-localhost build origins passed | Build success alone does not prove browser integration |
| HTTPS browser check | Pending | No trusted local certificate; no trust changes or warning bypass |
| Updated Alibaba Cloud browser check | Pending | No remote modification or deployment performed |

See the [implementation report](docs/deployment/uuid-compatibility-report.md) for commands, evidence, test scope and limitations.

## 4. Server Deployment

### Existing Alibaba Cloud rehearsal — user-reported

Ubuntu 24.04 LTS and Python 3.12.3 host a Next.js static export through **Nginx on port 80**. FastAPI/Uvicorn listens on `127.0.0.1:8000`; Nginx proxies `/api/*` to it without dropping the prefix. Environment-specific configuration, a frontend build, HTTP page navigation and an API response through Nginx have succeeded. **History remains disabled.** HTTPS, background-process persistence, complete browser API integration and public-production security acceptance are not established.

```mermaid
flowchart LR
    B[Browser] --> N[Nginx: HTTP rehearsal]
    N -->|pages and assets| F[frontend/out]
    N -->|unchanged /api path| A[Uvicorn 127.0.0.1:8000]
    A --> S[Services and validated datasets]
    A -. disabled .-> H[Optional History SQLite]
```

The prior History rehearsal used Apache **locally**, including database lifecycle checks. It does not require replacing Nginx. The [comparison and update guide](docs/deployment/cloud-deployment-guide.md) maps satisfied requirements, unknowns and next verification steps. That guide also preserves course troubleshooting for virtual environments, package timeouts, Git branches, static routes and proxy errors.

### UUID runtime error discovered after the cloud build

Symptom Watch and Research Lab showed `crypto.randomUUID is not a function`; Research Lab had no request ID. The shared client generated the ID before `fetch()`, so the request never reached FastAPI. Browser evidence reproduced this on non-localhost HTTP: insecure context, no `randomUUID`, but `getRandomValues` available. Localhost can be treated as trustworthy even over HTTP, explaining why local development missed it. [MDN documents this distinction](https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Secure_Contexts).

The shared utility now prefers native `randomUUID()` and securely constructs UUID v4 using `getRandomValues()` when necessary. No `Math.random()` is used. The API keeps its 32-character lowercase hexadecimal `X-Request-ID`; Detective uses the same utility for its existing UUID-shaped draft/idempotency keys. If neither cryptographic API exists, failure is explicit. Backend session and CSRF generation are unchanged.

This compatibility fix supports synthetic HTTP testing; it does not encrypt HTTP or make a public health-text application production-ready. **The cloud defect is not yet declared resolved**: you must review, deploy and verify the updated export yourself. Exact review/commit/push/SSH/pull/build and DevTools instructions are in the [manual guide](docs/deployment/cloud-deployment-guide.md#manual-update-after-review-and-approval). No commit, push, remote command, Nginx modification or deployment was performed here.

### Operational gate

Keep History disabled until the approved security work and cloud acceptance are complete. `nohup` alone is not verified boot supervision. Persistent storage, scheduled purges/backups, encrypted off-site copies, deletion-safe disaster recovery, trusted forwarding, HTTPS and cookie checks require a separate operational phase. The [security proposal](docs/deployment/post-phase-6-security-roadmap.md) identifies site-wide versus History-specific public-release blockers and a learning sequence. It is planning only.

## 5. Environment Configuration

### Example files versus private files

`.env.example` is a committed template with safe defaults. `.env.local`, `.env.production` and `backend/.env` are environment-specific configuration, not interchangeable copies with automatic synchronization. Keep real values out of Git and documentation. Never put secrets in `NEXT_PUBLIC_*`: they are visible in browser assets.

| Setting | Local development | Same-origin cloud rehearsal |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Public frontend origin, e.g. `http://example.test`; no `/api` suffix or backend port |
| `CORS_ORIGINS` | Exact local frontend origins | Empty for same-origin use; cross-origin access is unnecessary |
| `PUBLIC_ORIGIN` | `http://localhost:3000` | Exact public origin; future production must use HTTPS |
| `HISTORY_ENABLED` | `false` unless explicitly testing History | `false` |
| Proxy trust | `--no-proxy-headers` for direct local use | Must be reviewed for the actual Nginx boundary; never trust `*` |

### Frontend build-time settings

`NEXT_PUBLIC_API_URL` currently requires an **absolute origin**. `/api` alone is not a supported base URL. The client appends endpoint paths. Build with the intended browser-facing origin, not `127.0.0.1:8000` on a visitor's machine.

For a production build, lookup order is process environment → `.env.production.local` → `.env.local` → `.env.production` → `.env`. A leftover `.env.local` can override `.env.production`. An explicit process variable makes a reviewed build unambiguous:

```bash
cd frontend
NEXT_PUBLIC_API_URL='http://example.test' npm run build
```

Changing an environment file after export does not update JavaScript already built or cached. Rebuild and publish the export using your reviewed workflow. [Next.js environment documentation](https://nextjs.org/docs/app/guides/environment-variables) explains build-time substitution and precedence.

### Backend startup settings

The application reads process environment. Uvicorn `--env-file .env` loads the private file before importing the app; pre-existing shell variables win. Defaults apply when unset. Most empty values mean default; **empty `CORS_ORIGINS` means no cross-origin origins**, and **empty `FORWARDED_ALLOW_IPS` means trust none**. Restart after an environment change; file reload does not watch `.env`.

All values and ranges are documented in [backend/.env.example](backend/.env.example):

| Group | Variables |
|---|---|
| Storage | `GERM_LAB_DB_PATH`, `GERM_LAB_BACKUP_DIR` — relative paths resolve from `backend/`; keep outside static roots |
| Session/privacy | `SESSION_TTL_DAYS`, `HISTORY_RETENTION_DAYS`, `BACKUP_RETENTION_DAYS`, `PURGE_INTERVAL_MINUTES` |
| Cookie/CSRF | `GERM_LAB_SECRET_KEY`, `COOKIE_SECURE`, `COOKIE_SAMESITE`, `PUBLIC_ORIGIN` |
| Limits | `HISTORY_MAX_RECORDS_PER_SESSION`, `HISTORY_MAX_SESSIONS`, `HISTORY_MAX_BODY_BYTES`, `HISTORY_SAVES_PER_HOUR`, `HISTORY_NEW_SESSIONS_PER_HOUR`, `HISTORY_RATE_LIMIT_MAX_KEYS` |
| Release tracing | `GERM_LAB_RELEASE` |

History defaults are disabled, 30-day sessions and record retention, backups at most seven days and a 60-minute purge interval. Session TTL must cover record retention. Production History requires HTTPS, secure cookies, a stable private secret and reviewed persistent storage, but these settings alone do not clear the public-release blockers. When disabled, History opens no database; analysis remains usable. Configuration changes, enabling History and production operations require your separate approval.
