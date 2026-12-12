# Germ Detective Analysis History: design (Phase 0)

Status: **History Phases 1–6 completed for the local prototype and rehearsal; Phase 6 approved by the user (2026-12-12).**
This is separate from the earlier visual-design Phase 6. History remains disabled on the user-reported Alibaba Cloud
Nginx HTTP deployment. Local completion is not public-production security acceptance; section 10.3 remains open.
See the [deployment comparison](../deployment/cloud-deployment-guide.md) and [security proposal](../deployment/post-phase-6-security-roadmap.md).
Date: 2026-12-12. Scope: the official Germ Lab application (`frontend/`, `backend/`).
The practice files (`backend/practice*.py`, `practice_storage.py`, `practice_history.db`) are references only and stay unchanged.

Related documents: [architecture-v4.md](architecture-v4.md) (current request flow), [medical-safety.md](medical-safety.md),
[testing.md](testing.md).

---

## Contents

1. [Decisions already approved](#1-decisions-already-approved)
2. [Current and proposed architecture](#2-current-and-proposed-architecture)
3. [Database: ER diagram and schema](#3-database-er-diagram-and-schema)
4. [API contracts](#4-api-contracts)
5. [Frontend interaction flow](#5-frontend-interaction-flow)
6. [File-by-file implementation plan](#6-file-by-file-implementation-plan)
7. [Security, privacy and data lifecycle](#7-security-privacy-and-data-lifecycle)
8. [Deployment architecture](#8-deployment-architecture)
9. [Phases, tests and acceptance criteria](#9-phases-tests-and-acceptance-criteria)
10. [Risks and unresolved decisions](#10-risks-and-unresolved-decisions)
11. [From practice3.py to the official design: a beginner's guide](#11-from-practice3py-to-the-official-design-a-beginners-guide)

---

## 1. Decisions already approved

| Topic | Decision |
|---|---|
| Persistence | Nothing is saved automatically. Saving needs an explicit **Save analysis** action. |
| Original text | Optional in version 1. It needs a **separate, unchecked** checkbox. Without it, no typed text is stored anywhere. |
| Structured results | Stored without any `evidence` field (the matched words from the user's text), and without demographic or contact context. |
| Clear history | Deletes the session and all its records, revokes the session and clears the cookie. |
| Deployment layout | **Same origin** for version 1 (one address serves the pages and `/api`). The design keeps same-site subdomains (`app.` and `api.`) possible later. At the original design stage no provider was chosen. Current cloud rehearsal: Alibaba Cloud/Nginx, History disabled (see status above). |
| Retention | 30-day session lifetime and 30-day record retention, both configurable through environment variables. |
| `.gitignore` | Approved in principle: database, WAL, SHM, journal and backup files, at every configurable location. The change is made in Phase 1, not now. |
| Frontend | An in-page History section, with **View history** next to **Analyse symptoms**, in the Scientific Minimalism style. |
| Scope | No change to the frozen v4 extractor, the behaviour of `AnalysisService`, medical knowledge, NLP logic, surveillance data, Virus Tracker, Symptom Watch, Research Lab, the practice files or unrelated redesign work. |
| Encryption | No `cryptography` dependency for now. Development and tests use synthetic data only. Application-level encryption and production storage protection **must be reviewed before health-related text may be stored on a public deployment** (section 10.3). |
| Analyze endpoint | Its own validation, rate limits and logging are a separate task. They must be reviewed before public deployment (section 10.3). |
| Privacy wording | Concise, clear English. Saving is voluntary; text needs separate consent; the interface explains retention, deletion and that history belongs to this browser only. |
| Limits | 30-day session lifetime, 30-day record retention, at most 7-day backup retention, 16 KB request bodies, 100 records per session, 10,000 sessions, hourly clean-up. All configurable (section 8.3). |
| Follow-up questions | Version 1 saves **completed** results only. While follow-up questions are open there is nothing to save. |
| Deployment layout (detail) | Same origin preferred. Proxy versus FastAPI static serving is decided after the deployment lessons. |
| Release tracking | `GERM_LAB_RELEASE` is supported and stored with the extractor, knowledge, model and result-schema versions. |

---

## 2. Current and proposed architecture

### 2.1 Current (verified by reading the code on 2026-12-12)

* `backend/main.py` assembles the app. It sets CORS from `CORS_ORIGINS` (GET and POST, no credentials) and adds the `X-Request-ID`
  middleware, the error handlers and seven routers.
* `POST /api/symptoms/analyze` goes `routers/symptoms.py` → `AnalysisService.analyze` → extractor (`RULES_VERSION = "v4"`),
  triage, follow-up and prediction. It is a **pure computation: nothing is stored, no cookie is read or set.**
* Every finding in the response includes `evidence`, the matched words from the user's text (`services/symptom_extractor.py:34`).
* All data is read-only JSON, checked with hashes where applicable. **There is no database and no session.**
* The frontend is a static export. `lib/api.js` is the only module that calls the backend; it sends no cookies.
  `GermDetective.jsx` drives the phases `idle → investigating → follow_up → result | error`.

### 2.2 Proposed

```mermaid
flowchart LR
    subgraph Browser
        GD[GermDetective.jsx] -->|analyzeSymptoms: no cookie| API1
        GD --> H[History section + Save panel]
        H -->|history*: credentials include + X-CSRF-Token| API2
    end
    subgraph "FastAPI (one instance)"
        API1["/api/symptoms/analyze (unchanged)"] --> AS[AnalysisService (unchanged)]
        API2["/api/history/*  (new router)"] --> HS[HistoryService]
        HS -->|re-runs analysis| AS
        HS --> SS[SessionService: tokens, CSRF, origin, limits]
        HS --> HR[HistoryRepository: SQL only]
        HR --> DB[(SQLite file at GERM_LAB_DB_PATH)]
        P[Purge task in lifespan] --> HR
    end
```

The guiding rules:

1. **History is an add-on.** The analyze path never touches the history code, the database or cookies. If history is
   disabled or its database fails, analysis works exactly as today (section 7.9).
2. **The server is the source of truth.** Saving does not send the result the browser saw. It sends the same *input* as
   analyze. The server re-runs `AnalysisService.analyze` (called, not modified) and stores what it computes, so a
   client cannot plant arbitrary "results" in the database.
3. **Layers stay as they are:** router (HTTP, cookies) → service (rules) → repository (SQL) → SQLite. That is the same
   router → service → repository pattern the app already uses.

---

## 3. Database: ER diagram and schema

### 3.1 ER diagram

```mermaid
erDiagram
    sessions ||--o{ analysis_records : "owns (ON DELETE CASCADE)"
    sessions {
        INTEGER id PK "internal only, never sent to the browser"
        TEXT token_hash UK "SHA-256 of the cookie token (hex)"
        TEXT created_at "UTC ISO-8601"
        TEXT last_seen_at "updated at most once an hour"
        TEXT expires_at "sliding: last_seen_at + SESSION_TTL_DAYS"
    }
    analysis_records {
        TEXT id PK "random public id, 22 chars"
        INTEGER session_id FK "sessions.id"
        TEXT idempotency_key "UUID from the client; UNIQUE with session_id"
        TEXT created_at
        TEXT expires_at "created_at + HISTORY_RETENTION_DAYS"
        INTEGER result_schema_version "history record format, starts at 1"
        TEXT extractor_rules_version "e.g. v4"
        TEXT knowledge_schema_version
        TEXT knowledge_reviewed_at
        TEXT model_status
        TEXT model_version "nullable"
        TEXT app_release "nullable, from GERM_LAB_RELEASE"
        TEXT triage_level "none | emergency"
        INTEGER present_count
        TEXT present_symptoms "JSON array of symptom ids, for the list view"
        TEXT result_json "structured result, no evidence"
        TEXT message_text "NULL unless the user ticked the text checkbox"
    }
    deletion_tombstones {
        TEXT kind PK "record | session"
        TEXT ref PK "record id, or the revoked session's token hash"
        TEXT deleted_at
        TEXT purge_after "deleted_at + BACKUP_RETENTION_DAYS + 1 day"
    }
```

`deletion_tombstones` holds **no health data**: only which record was deleted, or which session was revoked, and when.
It exists so that a restored backup cannot bring a deleted record back **or reactivate a revoked session**
(section 7.7). A session tombstone stores the token *hash*, which cannot be turned back into a usable cookie.

### 3.2 Schema (migrations 1 and 2, as implemented in `backend/repositories/history_db.py`)

Migration 2 (Phase 3) adds one column used by duplicate-save handling (section 7.6):

```sql
ALTER TABLE analysis_records ADD COLUMN request_fingerprint TEXT
    CHECK (request_fingerprint IS NULL OR length(request_fingerprint) = 64);   -- HMAC-SHA256 hex, never the text
```

Migration 1:

```sql
-- Per connection (set by connect()): SQLite does not store these in the file.
PRAGMA foreign_keys = ON;          -- foreign keys are ignored unless this is set
PRAGMA secure_delete = ON;         -- deleted content in the main database file is overwritten with zeros
PRAGMA busy_timeout = 5000;        -- wait up to 5 s for another writer instead of failing at once
-- Per file (set once by open_database()):
PRAGMA journal_mode = WAL;         -- readers are not blocked while one writer writes

CREATE TABLE sessions (
    id            INTEGER PRIMARY KEY,
    token_hash    TEXT    NOT NULL UNIQUE CHECK (length(token_hash) = 64),
    created_at    TEXT    NOT NULL,
    last_seen_at  TEXT    NOT NULL,
    expires_at    TEXT    NOT NULL
);
CREATE INDEX idx_sessions_expires ON sessions (expires_at);

CREATE TABLE analysis_records (
    id                        TEXT    PRIMARY KEY CHECK (length(id) = 22),
    session_id                INTEGER NOT NULL REFERENCES sessions (id) ON DELETE CASCADE,
    idempotency_key           TEXT    NOT NULL CHECK (length(idempotency_key) = 36),
    created_at                TEXT    NOT NULL,
    expires_at                TEXT    NOT NULL,
    result_schema_version     INTEGER NOT NULL CHECK (result_schema_version >= 1),
    extractor_rules_version   TEXT    NOT NULL,
    knowledge_schema_version  TEXT    NOT NULL,
    knowledge_reviewed_at     TEXT    NOT NULL,
    model_status              TEXT    NOT NULL,
    model_version             TEXT,
    app_release               TEXT,
    triage_level              TEXT    NOT NULL CHECK (triage_level IN ('none', 'emergency')),
    present_count             INTEGER NOT NULL CHECK (present_count >= 0),
    present_symptoms          TEXT    NOT NULL CHECK (json_valid(present_symptoms)
                                                      AND json_type(present_symptoms) = 'array'),
    result_json               TEXT    NOT NULL CHECK (json_valid(result_json)
                                                      AND json_type(result_json) = 'object'),
    message_text              TEXT    CHECK (message_text IS NULL OR length(message_text) <= 1000),
    UNIQUE (session_id, idempotency_key)
);
CREATE INDEX idx_records_session_created ON analysis_records (session_id, created_at DESC);
CREATE INDEX idx_records_expires         ON analysis_records (expires_at);

CREATE TABLE deletion_tombstones (
    kind         TEXT NOT NULL CHECK (kind IN ('record', 'session')),
    ref          TEXT NOT NULL,
    deleted_at   TEXT NOT NULL,
    purge_after  TEXT NOT NULL,
    PRIMARY KEY (kind, ref)
) WITHOUT ROWID;
CREATE INDEX idx_tombstones_purge ON deletion_tombstones (purge_after);
```

Lists are ordered by `created_at DESC, rowid DESC`. The index `(session_id, created_at DESC)` already carries the
rowid, so the tie-break needs no extra column.

Why these keys:

* `sessions.id` is a small internal integer, so joins are cheap. The browser only ever has the token, never this id.
* `analysis_records.id` is random (`secrets.token_urlsafe(16)`), so ids cannot be guessed or counted. Even so, every
  query also filters by `session_id` (section 7.3).
* `UNIQUE (session_id, idempotency_key)` makes a repeated Save return the existing record (section 7.6). The key is
  unique **per session**, never globally, so one visitor's key can never collide with or reveal another's.
* Timestamps are fixed-width UTC text (`2030-01-01T09:00:00.000000Z`). Because every value has the same width, text
  order is time order, so `expires_at > ?` comparisons and `ORDER BY created_at` work on plain text.
* CHECK constraints repeat the most important Python checks inside the database (JSON shape, text length, triage
  level), so a bug in a caller cannot store a malformed row.

### 3.3 `result_json` format (result_schema_version 1)

```jsonc
{
  "symptoms": {                       // only symptoms the analysis returned (not "unknown")
    "fever":  { "status": "present", "source": "text",   "label": null, "experiencer": "self", "temporality": "current" },
    "cough":  { "status": "absent",  "source": "answer", "label": null, "experiencer": null,   "temporality": null }
  },                                  // no "evidence" field, ever
  "duration_days": 3,
  "measured_temp_c": 38.4,
  "triage": { "level": "none", "matched_sign_ids": [] },
  "input_notice_shown": false
}
```

Not stored: `evidence`, `context.age_60_plus`, `sex`, `contact_with_confirmed`, test and prevention text (static, shown from
current knowledge), limitations, disclaimer, sources, IP address and user agent. As defence in depth, the repository
refuses any result containing the keys `evidence`, `age_60_plus`, `sex` or `contact_with_confirmed` at any depth,
whatever the service builds.

### 3.4 Migrations

* Migrations are an ordered Python list of SQL steps in `repositories/history_db.py`. The database's
  `PRAGMA user_version` records how many have run.
* At startup: open the file, read `user_version`, and apply each missing step **inside one transaction per step**.
  Each step also updates `user_version`, so a step is either fully applied or not at all.
* **Running it twice changes nothing**, and an empty file becomes the current schema. A `user_version` higher than the
  code knows (an older app pointed at a newer database) is refused, and history becomes unavailable.
* This replaces the practice approach (`PRAGMA table_info` + `ALTER TABLE` checks) with numbered, testable steps
  (section 11).
* Migrations must be numbered 1, 2, 3, … without gaps, and a shipped migration is never edited; changes are new
  steps. A test proves that a failing step leaves both the schema and `user_version` exactly as they were.

### 3.5 Configurable locations

| Variable | Default (development) | Production example |
|---|---|---|
| `GERM_LAB_DB_PATH` | `backend/var/germ_lab.db` | `/data/germ_lab.db` (persistent volume, outside the repository) |
| `GERM_LAB_BACKUP_DIR` | `backend/var/backups/` | `/data/backups/` or off-host storage |

`open_database()` creates a missing parent directory with mode `0700` and the database file with mode `0600`
(section 7.8). `GERM_LAB_DB_PATH` must end in `.db`, `.sqlite` or `.sqlite3`; relative paths are read from `backend/`.
Phase 1 provides `open_database()` but **nothing calls it at application start-up yet** (approved Phase 1 scope).

---

## 4. API contracts

All new endpoints live under `/api/history`. They use the existing `{"error": {code, message, stage, request_id, fields}}`
format; Phase 3 adds `/api/history` to `NEW_ERROR_FORMAT_PREFIXES`. **`/api/symptoms/analyze` does not change** in its
request, its response or its headers, and it never sets a cookie.

### 4.1 Endpoints

| Method and path | Needs | Success | Purpose |
|---|---|---|---|
| `GET /api/history/session` | Cookie optional | `200 SessionInfo` | Status, limits, and a CSRF token for an active session. **Never creates a session.** |
| `POST /api/history` | Allowed `Origin`; `X-CSRF-Token` if a session exists | `201 SaveResult` (new) or `200 SaveResult` (repeat) | Save an analysis. Creates the session on the first save. |
| `GET /api/history?limit=20` | Cookie | `200 HistoryList` | The caller's records, newest first. With no session it returns an empty list. |
| `GET /api/history/{id}` | Cookie | `200 HistoryRecord` | One of the caller's records. |
| `DELETE /api/history/{id}` | Cookie, allowed `Origin`, `X-CSRF-Token` | `204` | Delete one record and write its tombstone. |
| `DELETE /api/history` | Cookie, allowed `Origin`, `X-CSRF-Token` | `204` + cookie cleared | Clear all: delete the session and its records. |

### 4.2 Shapes

```jsonc
// GET /api/history/session → SessionInfo
{
  "status": "enabled",                 // "enabled" | "disabled" (by configuration) | "unavailable" (database failed)
  "active": true,                      // a valid, unexpired session cookie was sent
  "csrf_token": "b1c9…",               // only when active; see section 7.4
  "retention_days": 30,
  "deletion_days": 8,                  // Phase 5: deleted or expired data leaves all storage the service controls
                                       // (backups included) within this many days: BACKUP_RETENTION_DAYS + next purge
  "session_expires_at": "2027-01-11T09:30:00Z",
  "record_count": 3,
  "max_records": 100
}

// POST /api/history  (request)
{
  "analysis": { "message": "…", "answers": {"cough": "yes"}, "context": {"duration_days": 3} },  // AnalyzeRequest, unchanged
  "consent": true,                     // must be literally true
  "save_message": false,               // the separate checkbox; default false
  "idempotency_key": "6f1c2a8e-…",     // UUID created by the browser for this result
  "displayed": {                       // what the user saw; used only for comparison, never stored (section 7.13)
    "symptom_statuses": {"fever": "present", "cough": "present"},
    "triage_level": "none", "duration_days": 3, "measured_temp_c": null, "model_status": "no_validated_model"
  }
}

// POST /api/history → SaveResult (201 new, 200 when the same idempotency_key was saved before)
{ "record": HistoryRecord, "csrf_token": "b1c9…", "replayed": false }

// HistorySummary (list item)
{
  "id": "Q2b…", "created_at": "2026-12-12T09:30:00Z", "expires_at": "2027-01-11T09:30:00Z",
  "triage_level": "none", "present_symptoms": ["fever", "cough"], "has_message": false
}

// HistoryRecord = HistorySummary + details
{
  …HistorySummary,
  "message": null,                     // the typed text, only if it was saved
  "versions": { "result_schema": 1, "extractor_rules": "v4", "knowledge_schema": "…",
                "knowledge_reviewed_at": "2026-12-05", "model_status": "no_validated_model",
                "model_version": null, "app_release": null },
  "result": { …result_json (section 3.3) }
}

// GET /api/history → HistoryList
{ "items": [HistorySummary, …], "total": 3, "retention_days": 30 }
```

### 4.3 Validation and limits

| Item | Rule |
|---|---|
| Request body on `/api/history` | At most `HISTORY_MAX_BODY_BYTES` (default 16 KiB). The `Content-Length` header is checked and the stream is capped. Too large → `413`. |
| `analysis` | The existing `AnalyzeRequest` model, with no copy or change. `message` is at most 1000 characters, `extra="forbid"`. |
| `consent` | A strict JSON boolean. `false` → `422 CONSENT_REQUIRED`; a string, number or null (`"true"`, `1`) → `422 INVALID_REQUEST`. Checked before analysis runs or a session is created. |
| Unknown fields | Refused (`extra="forbid"`) at every level of the request → `422 INVALID_REQUEST`. |
| `idempotency_key` | A version-4 UUID (what `crypto.randomUUID()` produces). |
| `limit` | 1–100, default 20. |
| Records per session | At most `HISTORY_MAX_RECORDS_PER_SESSION` (default 100). A new save beyond that → `409 HISTORY_LIMIT_REACHED`. The oldest record is never deleted silently. |
| `{id}` | At most 64 characters at the HTTP layer; the repository requires `^[A-Za-z0-9_-]{22}$` and otherwise answers "not found" without a record query. A malformed id therefore gets the same `404` as a missing one, not a `422`. |
| Caching | Every `/api/history` response, errors and `413` included, carries `Cache-Control: no-store`. |
| Error `stage` | On history paths it names the route template (`api.history.{record_id}`), never the caller's raw path. |

### 4.4 Error codes

| Status | Code | When |
|---|---|---|
| 403 | `ORIGIN_NOT_ALLOWED` | A state-changing request whose `Origin` is missing or not allowed |
| 403 | `CSRF_FAILED` | Missing or wrong `X-CSRF-Token` while a session exists |
| 404 | `HISTORY_NOT_FOUND` | No such record **or another session's record**: the same answer for both |
| 409 | `HISTORY_LIMIT_REACHED` | Per-session record cap reached |
| 409 | `IDEMPOTENCY_KEY_REUSED` | The same `idempotency_key` was already saved in this session with different content (section 7.6) |
| 409 | `HISTORY_SESSION_ENDED` | The session was cleared or expired between the checks and the insert (another tab); nothing is stored |
| 409 | `RESULT_CHANGED` | The server's recomputed result differs from `displayed`; nothing is stored (section 7.13) |
| 409 | `FOLLOW_UP_PENDING` | The recomputed analysis still has open follow-up questions; only completed results are saved |
| 413 | `REQUEST_TOO_LARGE` | Body over the limit |
| 422 | `CONSENT_REQUIRED`, `INVALID_REQUEST` | Consent not given; validation failed |
| 429 | `RATE_LIMITED` | Too many saves or new sessions; includes a `Retry-After` header |
| 503 | `HISTORY_CAPACITY_REACHED` | `HISTORY_MAX_SESSIONS` live sessions exist; a first save cannot create another |
| 503 | `HISTORY_DISABLED`, `HISTORY_UNAVAILABLE` | Turned off by configuration; the database failed (analysis is unaffected) |

---

## 5. Frontend interaction flow

### 5.1 Layout

* **View history:** a secondary button directly after **Analyse symptoms** (`type="button"`, `aria-expanded`, `aria-controls`).
  It toggles an in-page `<section aria-labelledby="gd-history-heading">` under the results. The current analysis stays
  on screen.
* **Save panel:** shown only in phase `result`, the completed analysis. Version 1 does not save while follow-up
  questions are open. It is also hidden after a symptom correction until **Update analysis** has run, because the
  result on screen no longer matches the answers. It contains:
  * the **Save analysis** button;
  * an **unchecked** checkbox: "Also save the text I typed";
  * one line of text: "Saved for 30 days in this browser only. Only structured results are kept unless you tick the
    box. You can delete it at any time."
* Styling lives in a new `css/history.css`, scoped to `.gd-history` and `.gd-history-save`, using only `--gl-*` tokens.
  No existing rule changes.

### 5.2 States

| Area | State | What the user sees |
|---|---|---|
| History controls | `status: disabled` or `unavailable` | View history and the Save panel are hidden. Analysis works as before. |
| Save | idle / saving / saved / error | The button is disabled while saving. "Saved." is announced via `role="status"`. Errors use the existing `StatePanel` with the request ID. |
| History section | loading | `StatePanel kind="loading"` "Loading your history…" |
| | empty | `StatePanel kind="empty"` "No saved analyses. Saved analyses appear here for 30 days." |
| | list | A list, newest first. Each item has a `<time dateTime>` timestamp, the present symptoms, "Warning signs described" for an emergency-level record, and "Text saved" when applicable. A "none" level is not labelled in the list: shown alone next to every item it would read as reassurance (safety rule S2). The record view says "None recognised. The tool can miss warning signs." |
| | record open | A read-only view: symptoms with statuses, duration, temperature, triage, model status, versions and the saved text (if any). A new component; `DetectedSymptoms` is not reused because it has correction controls. |
| | confirm delete | Inline "Delete this analysis?" with **Delete** and **Cancel**. Focus moves to Delete; afterwards focus goes to the next item, or to the heading if the list is empty. |
| | confirm clear | Inline "Delete all saved analyses and end this history session?" with **Delete all** and **Cancel**. |
| | error | `StatePanel kind="error"` with the request ID and a **Try again** button. |

### 5.3 Sequence: first save, reload, delete

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as FastAPI /api/history
    participant D as SQLite
    B->>A: GET /session (no cookie)
    A-->>B: {status: enabled, active: false}
    Note over B: user analyses, ticks nothing, clicks Save analysis
    B->>A: POST / {analysis, consent: true, save_message: false, idempotency_key}<br/>Origin: https://site
    A->>A: re-run AnalysisService.analyze (unchanged)
    A->>D: INSERT session (token_hash), INSERT record (no text, no evidence)
    A-->>B: 201 {record, csrf_token} + Set-Cookie gl_session (HttpOnly, Secure, SameSite=Lax, Path=/api/history)
    Note over B: page reload: CSRF token in memory is lost
    B->>A: GET /session (cookie)
    A-->>B: {active: true, csrf_token: HMAC(...)}   (recomputed, section 7.4)
    B->>A: DELETE /{id}  X-CSRF-Token, Origin
    A->>D: DELETE record WHERE id=? AND session_id=?; INSERT tombstone
    A-->>B: 204
```

### 5.4 `lib/api.js`

* `request()` gains two optional parameters, `credentials` and `headers`. Existing calls pass neither, so they behave
  exactly as before.
* New functions `getHistorySession`, `saveAnalysis`, `listHistory`, `getHistoryRecord`, `deleteHistoryRecord` and
  `clearHistory` use `credentials: "include"`. That works for same origin now and same-site subdomains later.
* A `CSRF_FAILED` response triggers one automatic `getHistorySession` refresh and a single retry. That covers a server
  secret rotation or another tab clearing history.

---

## 6. File-by-file implementation plan

| Phase | File | New or modified | Responsibility |
|---|---|---|---|
| 1 | `backend/repositories/history_db.py` | New | Open connections (`foreign_keys`, `secure_delete`, `busy_timeout`), WAL, migrations, file permissions |
| 1 | `backend/repositories/history_repository.py` | New | All SQL for sessions, records and tombstones; every record query takes `session_id` |
| 1 | `backend/config.py` | Modified | Read and validate the variables in section 8.3 (functions, like `cors_origins()`) |
| 1 | `.gitignore` | Modified | Section 7.10 |
| 1 | `backend/tests/test_history_db.py`, `test_history_repository.py` | New | Section 9 |
| 2 | `backend/services/session_service.py` | New | Token creation and hashing, sliding expiry, CSRF HMAC, Origin check |
| 2 | `backend/services/rate_limit.py` | New | In-memory limits (section 7.11) |
| 2 | `backend/tests/test_session_service.py`, `test_rate_limit.py` | New | |
| 3 | `backend/schemas/history.py` | New | Pydantic models for section 4; imports `AnalyzeRequest` without changing it |
| 3 | `backend/services/history_service.py` | New | Consent, re-run analysis, map the response to a record (remove evidence and context), versions, limits, purge |
| 3 | `backend/routers/history.py` | New | The six endpoints; the only place that reads or writes the cookie |
| 3 | `backend/dependencies.py` | Modified | `get_history_service()`; raises `503` if history is disabled or unavailable |
| 3 | `backend/main.py` | Modified | Include the router; history start-up in `lifespan`, isolated (section 7.9); purge task; CORS `allow_credentials=True` and `DELETE` |
| 3 | `backend/errors.py` | Modified | Add `/api/history` to `NEW_ERROR_FORMAT_PREFIXES`; field paths for `/api/history` are reduced to known names (section 7.12) |
| 3 | `backend/tests/test_history_api.py`, `test_history_isolation.py`, `test_history_privacy.py` | New | |
| 4 | `frontend/lib/api.js` | Modified | Section 5.4 |
| 4 | `frontend/components/germ-detective/historyState.js` | New | Reducer: section states, confirmations, idempotency key per result |
| 4 | `frontend/components/germ-detective/HistorySection.jsx`, `HistoryRecord.jsx`, `HistorySave.jsx` | New | UI |
| 4 | `frontend/components/germ-detective/SymptomInput.jsx` | Modified | Optional `onViewHistory` and `historyOpen` props add the View history button; without them nothing changes |
| 4 | `frontend/components/GermDetective.jsx` | Modified | Connect the history section and save panel; analysis flow unchanged |
| 4 | `frontend/components/germ-detective/copy.js` | Modified | English history text under `TEXT.history` |
| 4 | `frontend/css/history.css` | New | Scoped styles |
| 4 | `frontend/tests/history.test.js` | New | |
| 5 | `backend/scripts/purge_history.py` | New | One-off purge for a host scheduler |
| 5 | `backend/services/history_lifecycle.py` | New | Backup, prune, restore, purge (section 7.7) |
| 5 | `backend/scripts/backup_history_db.py`, `restore_history_db.py`, `purge_history.py` | New | Section 7.7 |
| 5 | `backend/tests/test_history_lifecycle.py` | New | Expiry, purge, tombstones, restore |
| 6 | `docs/germ-detective/history-operations.md` | New | Runbook: variables, volume, HTTPS, backup and restore drill |
| 6 | `backend/README.md`, `frontend/README.MD` | Modified | New variables and feature summary |

**Never modified:** `services/symptom_extractor.py`, `services/nlp/`, `services/symptom_lexicon.py`,
`services/analysis_service.py`, `services/triage_rules.py`, `services/follow_up.py`, `data/medical_knowledge.json`,
the surveillance data, the Virus Tracker, Symptom Watch and Research Lab code, and the practice files.

---

## 7. Security, privacy and data lifecycle

### 7.1 What is personal here

The typed text and the structured symptoms describe a person's health. **Hashing the session token protects the
token, not the health data.** `result_json` and `message_text` are stored as plain text in the database file and in
backups. Protection therefore comes from:

* storing less (consent, no evidence, no context);
* deleting on time (section 7.5);
* keeping the file and backups private (section 7.8).

Application-level encryption must be reviewed before public storage of health text (sections 10.2 and 10.3).

### 7.2 Session token and cookie

| Property | Value | Why |
|---|---|---|
| Token | `secrets.token_urlsafe(32)` (256 bits) | Cannot be guessed |
| Stored | `sha256(token)` as hex | A leaked database cannot be used to sign in. Plain SHA-256 is fine because the token is random, not a password. |
| Cookie name | `gl_session` | |
| `HttpOnly` | Always | JavaScript, including injected scripts, cannot read it |
| `Secure` | `COOKIE_SECURE=true` in production | Sent only over HTTPS |
| `SameSite` | `Lax` | Not sent on cross-site requests; fine for same origin and same site |
| `Path` | `/api/history` | The analyze endpoint and every other route never receive it |
| `Max-Age` | `SESSION_TTL_DAYS × 86400`, re-sent when the session slides and on every new save | The browser keeps the cookie at least as long as the newest record |
| Created | Only on the first successful save | Visitors who never save get no cookie |

### 7.3 Session isolation

* The repository has no function that reads a record without a `session_id`. Every query has
  `WHERE id = ? AND session_id = ?`.
* Another session's record gets the same `404 HISTORY_NOT_FOUND` as a missing one, so it is impossible to learn that an
  id exists.
* Tests use two independent clients and try every endpoint across sessions (section 9, Phase 3).

### 7.4 CSRF: a token that can be recovered after reload

The problem: if the server stored only a *hash* of a random CSRF token, it could never send the same token again
after the page reloads.

The design: the CSRF token is **derived, not stored**.

```
csrf_token = HMAC-SHA256(GERM_LAB_SECRET_KEY, "csrf:v1:" + session.token_hash)   (hex)
```

* **After a reload,** `GET /api/history/session` reads the cookie, finds the session and **recomputes** the same token.
  Nothing extra is stored.
* **Cross-site pages can't use it.** A page on another site can't read that response, because CORS allows only the
  configured origins. It can't compute the token either: it doesn't have the secret, and the HttpOnly cookie is hidden.
* **When the session ends, the token dies with it.** Clear deletes the row, so the old token matches nothing.
* **Rotating `GERM_LAB_SECRET_KEY`** invalidates all CSRF tokens but no sessions. The frontend refreshes once
  (section 5.4).
* **Development:** if the key is missing in development, a random key is made at start-up and a warning is logged. If it
  is missing while `COOKIE_SECURE=true`, history becomes `unavailable` (fail closed).
* **Comparison** uses `hmac.compare_digest`, which takes the same time whether the token is right or wrong.

**Defence in depth for state-changing requests** (POST and DELETE):

1. `Origin` must be present and exactly equal to one allowed origin: `PUBLIC_ORIGIN` plus `CORS_ORIGINS`. The
   opaque origin `"null"` is refused.
2. JSON and `DELETE` requests from another origin always need a CORS preflight, and the preflight fails for
   unknown origins.
3. `SameSite=Lax` keeps the cookie off cross-site subrequests.
4. `X-CSRF-Token` must match when a session exists.

The first save (no session yet) is protected by points 1 and 2. A forged first save could at most create an empty-handed
session in the victim's browser, and points 1 and 2 already block it.

**Alternative considered:** store a hash of a random CSRF token and *rotate* it on every `GET /session`. It also works,
but two open tabs would keep invalidating each other, and a GET would change state. The HMAC design avoids both.

### 7.5 Lifecycle: four different "expiries"

| Mechanism | Where | Duration | What it really guarantees |
|---|---|---|---|
| **Cookie expiry** (`Max-Age`) | The browser | 30 days, renewed on use | Nothing on its own: a browser or user can keep or copy a cookie. It is only a convenience. |
| **Server-side session expiry** (`sessions.expires_at`) | Database | Sliding, `last_seen_at + 30 days` | Authoritative. An expired session is treated as absent at once, even before its row is deleted. |
| **Record retention** (`analysis_records.expires_at`) | Database | `created_at + 30 days`, fixed | Authoritative. Expired records are excluded from every query at once (**logical expiry**). |
| **Deletion from storage we control** | Live database, WAL, backup folder | Within `PURGE_INTERVAL_MINUTES` for the live file; within `BACKUP_RETENTION_DAYS` (at most 7) for backups | Rows deleted, freed space in the main file overwritten (`secure_delete`), WAL checkpointed with `TRUNCATE`, old backups removed. |

**What is not guaranteed.** `secure_delete` and the WAL checkpoint act on the live database file only. They **do not
guarantee physical erasure** from earlier WAL contents copied elsewhere, from backups still within their retention
window, from host or volume snapshots, from copies made by the operating system or hosting platform, or from the
storage medium itself (SSDs remap blocks; a "deleted" block can survive on the device). The privacy text therefore
promises deletion from the service within stated times, never physical erasure.

Because sessions slide and records do not, **a session never ends before its newest record.** The last activity
creates or touches the last record, and both expire 30 days after it. Cascade deletion therefore never removes a record
early.

How the code enforces it (Phase 5; before, a session could end up to an hour before its newest record, because sliding
expiry writes at most once an hour):

* `save_record` sets `sessions.expires_at = max(expires_at, record.expires_at)` in the same transaction as the insert;
* a `201` save always re-sends the cookie, so the browser's `Max-Age` follows;
* configuration refuses `SESSION_TTL_DAYS` < `HISTORY_RETENTION_DAYS` (start-up fails with a `ConfigError`).

The privacy text in the interface (`copy.js`, `TEXT.history.deletionNotice`) says exactly what this section guarantees,
with N = `deletion_days` from `GET /api/history/session`: *"Deleted and expired analyses disappear from your history at
once. They are removed from this service's storage, including its backups, within N days. Copies outside the service,
such as hosting snapshots, are not covered."* It never promises physical erasure.

### 7.6 Duplicate saves

* When a result arrives, the browser creates `idempotency_key = crypto.randomUUID()` for it. Saving the same result
  again (double click, retry after a network error) sends the same key.
* The database enforces `UNIQUE (session_id, idempotency_key)`, so a key only means something inside the validated
  session; the same key in another session is unrelated. Inside one `IMMEDIATE` transaction the repository looks the
  key up before inserting:
  * new key → `201`;
  * existing key with the **same content** → `200` with `"replayed": true` and the **original** record;
  * existing key with **different content** → `409 IDEMPOTENCY_KEY_REUSED`, and nothing changes.
* "Same content" is a request fingerprint: `HMAC-SHA256(secret, "idem:v1:" + canonical JSON of {analysis,
  save_message})`, stored in `request_fingerprint` (migration 2). It is keyed so the stored value cannot be used to
  guess a short symptom sentence. `consent` and `displayed` are not part of it: they must already be valid for any save.
  So a retry that ticks "save text" differently is refused, not silently ignored.
* Concurrency (tested): eight simultaneous requests with one key store one record (one `201`, seven `200`). Two tabs
  of one browser share the cookie, so their saves land in one session.
* **Concurrent first saves** (two tabs, no cookie yet) create **two sessions**: neither request has a cookie to share.
  The browser keeps whichever `Set-Cookie` arrives last; the other session is orphaned, unreachable, and is purged when
  it expires. One saved result can then be missing from the list. Accepted for version 1: it needs two first saves
  within the same moment, and the lost record is never shown to anyone else.
* The Save button is disabled while a save is in progress and shows "Saved" afterwards. That is the user-interface layer
  of the same protection.
* A new analysis (or a corrected one) gets a new key, so it can be saved separately.

### 7.7 Purge, backups and restore

**Purge (does not depend on traffic):**

1. **Logical expiry on every read:** every query has `expires_at > now`. Expired data is never returned, even if
   physically present.
2. **Start-up purge,** when the app starts.
3. **Scheduled purge:** a background task in `lifespan` runs every `PURGE_INTERVAL_MINUTES` (default 60) in a worker
   thread. It deletes expired sessions (records go with them by cascade), expired records and tombstones past
   `purge_after`, then runs `PRAGMA wal_checkpoint(TRUNCATE)`. Since Phase 5 it also removes old backups. Each run
   logs counts only.
4. **External purge:** `python -m scripts.purge_history` does the same once, for a host scheduler (cron), in case the
   app is idle or asleep.

All three operations live in `services/history_lifecycle.py`; the scripts are thin wrappers that print file names and
counts only and exit with code 1 on failure. They read the same environment variables as the app
(`set -a; . ./.env; set +a` loads a `.env` file into the shell first).

**Backups:**

* `scripts/backup_history_db.py` uses SQLite's online backup API (`sqlite3.Connection.backup`). It makes a consistent
  copy while the app runs: `GERM_LAB_BACKUP_DIR/germ_lab-YYYYMMDDTHHMMSSZ.db`, mode `0600`, folder `0700`. The copy is
  written to a temporary file, switched to a single-file journal, checked with `PRAGMA integrity_check`, and only then
  linked to its final name; an existing backup is never overwritten.
* It deletes backups older than `BACKUP_RETENTION_DAYS` (default 7), judged by the time in the file name. Only regular
  files with exactly that name pattern are touched; anything else in the folder is left alone. So **a deletion is complete everywhere within
  purge interval + 7 days** for storage the app controls, with the limits in section 7.5. The privacy text must say
  exactly that.
* Backups are never stored in Git or in `out/`. Off-host copies must be encrypted (section 7.8).

**Restore (without resurrecting deleted or expired data):**

`scripts/restore_history_db.py <backup>` follows these steps. Without `--apply` it is a **dry run**: steps 1-3 run on
the copy, the counts are printed and the live file is not touched. `--apply` performs step 4 and needs the app stopped.

1. Copy the backup to a temporary file and run `PRAGMA integrity_check`. Stop if it fails.
2. Re-apply deletions. If the current live database is readable, copy its `deletion_tombstones` into the copy, then
   delete every record with a `record` tombstone and **every session with a `session` tombstone** (matched by token
   hash; its records go by cascade). A revoked session therefore stays revoked after a restore.
3. Purge everything already expired by **time** in the copy.
4. Remove the live file's `-wal`, `-shm` and `-journal` (stale frames must never be applied to the restored file),
   move the copy into place, keeping file mode `0600`, then start the app.

If the live database is missing or unreadable, step 2 is impossible and the script refuses, unless `--live-db-lost`
is given: that accepts the gap below and prints a warning. A file that fails the integrity check or is not a history
database (`user_version` 0) is refused, and a backup from an older schema is migrated.

Why this is enough:

* **Time-expired data** is removed in step 3, and in any case the logical expiry filter never serves it.
* **Records deleted one by one** are removed in step 2.
* **Cleared histories** are removed in step 2 through their `session` tombstone. Relying on the browser having
  deleted its cookie is **not** enough: a copied or restored cookie would otherwise work again.
* **Remaining gap:** if the live database is lost entirely, its tombstones are lost with it, so deletions and
  revocations made after the backup cannot be replayed. Those records and sessions would be reachable again (by
  whoever still holds the cookie) until they expire. **This is a public-deployment blocker** (section 10.3) until a
  mitigation is approved, for example storing tombstones separately from the database, or never restoring a backup
  older than the last confirmed tombstone export.

### 7.8 Access control for the database and backups

* Required access policy: file mode `0600` and private directory mode `0700`, owned by the app's user.
  Current implementation reapplies the database file mode and creates missing directories privately; it does **not**
  validate existing parent-directory permissions at startup. Automated validation is proposed in the
  [security roadmap](../deployment/post-phase-6-security-roadmap.md), not an implemented control.
* The database lives **outside** anything served over HTTP: never under `frontend/out/` or a static folder. In the
  same-origin layout the proxy serves only `out/`.
* There are no admin endpoints and no database download route. The only way in is the six history endpoints, each tied
  to one session.
* Production: a private persistent volume, ideally with the host's encryption at rest. Off-host backups are encrypted
  before upload. The tool is a deployment-phase decision.
* SSH access to the server and the database is limited to the developer. Health data must not be read during debugging;
  use the counts in the logs.

### 7.9 Turning history off without affecting analysis

* `HISTORY_ENABLED=false` → `GET /session` returns `status: "disabled"`, the other history endpoints return `503`, and
  the frontend hides the controls. **No database file is opened or created.**
* Start-up isolation: in `lifespan`, the history set-up (directory, permissions, migrations, start-up purge) runs inside
  a `try`.
  * On failure it logs `stage=history_init status=failed` (no paths with personal data, no text) and marks history
    `unavailable`. **Start-up continues.**
  * The existing `get_analysis_service()` validation is untouched and runs as before.
* The router is always included, so the frontend always gets a clear status instead of a 404.
* Tests: start the app with an unwritable `GERM_LAB_DB_PATH`. Analyze, knowledge, surveillance and research endpoints
  still answer `200`, and `/api/history/session` reports `unavailable` (section 9).

### 7.10 Git

`.gitignore` additions (implemented in Phase 1):

```gitignore
backend/var/
*.db
*.db-wal
*.db-shm
*.db-journal
*.sqlite
*.sqlite-*
*.sqlite3
*.sqlite3-*
**/backups/
```

* The existing `backend/*.db` rule (which already covers `practice_history.db`) stays.
* `config.py` accepts only `.db`, `.sqlite` or `.sqlite3` for `GERM_LAB_DB_PATH`, so any configured location inside
  the repository is ignored together with its WAL, SHM and journal files. Backup files are written as `*.db` inside a
  `backups/` folder, so they are covered twice.
* `tests/test_history_config.py` runs `git check-ignore` on the default database and its side files, a backup, and
  custom `.sqlite`/`.sqlite3` locations.
* Production paths live outside the repository.
* Tests only use temporary directories. Every test message must start with "Synthetic example:"; the test helper
  refuses any other text.

### 7.11 Public-deployment limits and abuse prevention

| Measure | Default | Purpose |
|---|---|---|
| Body size on `/api/history` | 16 KiB | Stop oversized payloads before parsing |
| `message` length | 1000 (existing) | Same as analyze |
| Records per session | 100 | Bound the space used per visitor |
| List `limit` | 1–100 | Bound the response size |
| Saves per IP | 30 per hour | Stop scripted filling |
| New sessions per IP | 10 per hour | Stop mass creation of anonymous sessions |
| Total live sessions | `HISTORY_MAX_SESSIONS` 10,000 | Hard cap on database growth; beyond it new saves get `503` |

* The rate limits are kept **in memory only.** IP addresses are never stored in the database or written to logs. This
  fits the single-instance design.
* The application never reads `X-Forwarded-For` or `X-Real-IP` itself; it uses `request.client.host`. **But uvicorn
  may rewrite that address before the app sees the request** (corrected in Phase 3.1): its proxy-header handling is
  on by default and trusts `X-Forwarded-For` from the addresses in `FORWARDED_ALLOW_IPS` (or `--forwarded-allow-ips`),
  which defaults to `127.0.0.1,::1`. So with the default, a client on the same machine can choose its rate-limit
  address. The Phase 3 test used TestClient, which skips uvicorn, so it could not see this.
* The rule, now in `backend/.env.example` and tested in `tests/test_config_env.py`:
  * local development, or a server reached directly: `FORWARDED_ALLOW_IPS=` (empty) trusts no address, so every
    client keeps its real one;
  * behind a reverse proxy: set it to that proxy's address only, so visitors get their own limits; never `*`;
  * if the proxy is not listed, every visitor behind it shares one limit (safe, but strict).
* The limiter tracks at most `HISTORY_RATE_LIMIT_MAX_KEYS` addresses (default 10,000). When full, the longest-idle
  address is forgotten. A flood from many addresses can therefore reset the count for older ones; the total-session
  cap still bounds the damage. The limits are per process and reset on restart.
* The analyze endpoint's own limits are a separate task that must be reviewed before public deployment (sections 10.2
  and 10.3).

### 7.12 Review: can validation or error logging expose symptom text?

| Place | Finding | Action |
|---|---|---|
| `AnalysisService` log line | Counts and status only | None |
| `validation_error_handler` | Logs and returns **field paths**, never values. But `answers` is a dict, so its path contains the **client-chosen key** (`answers.<key>`). The official frontend sends only known ids, but a crafted request could put free text in a key. | For `/api/history`: field paths are reduced to the schema's known names (an unknown key becomes `answers`). For `/api/symptoms`, changing it would alter shared error behaviour, so it belongs to the separate analyze review (section 10.3). |
| Pydantic messages (`FieldError.message`) | For these types the messages describe the rule ("String should have at most 1000 characters") and contain no input | Test with a long synthetic sentence: the response and log contain none of it |
| FastAPI's default 422 handler | Echoes `input`, but only for the old endpoints outside the new prefixes (such as `/api/chat`); history is inside the new prefix | None |
| `unexpected_error_handler` | Logs the traceback. Python tracebacks contain no local variables, but **exception messages could**. | Rule: history code never puts text, tokens or SQL parameters into exception messages. A `caplog` test makes the service fail on purpose and checks the log. SQLite errors name constraints, not values. |
| Uvicorn access log | Method, path, status. History paths contain only random record ids; the query contains only `limit`. | None. Tokens travel in a cookie or header, never in the URL. |
| Cookies and headers | No code logs headers | A test checks that `gl_session` and `X-CSRF-Token` values never appear in logs |

### 7.13 When the displayed result and the recomputed result differ

The server stores what it computes at save time (section 2.2), but the user decided to save what they *saw*. The two
can differ when:

* **the input changed:** the user edited the text box, or corrected a symptom, after the analysis ran;
* **the versions changed:** a deployment between viewing and saving changed the extractor, knowledge or a model.

Handling, in three parts:

1. **Send the exact input that produced the result.** The frontend keeps a copy of the request that produced the
   result on screen (`lastAnalyzedRequest`) and saves *that*, not the current contents of the form. A symptom
   correction hides the Save panel until **Update analysis** has run (section 5.1).
2. **Compare before storing.** The save request includes `displayed`: the symptom statuses, triage level, duration,
   temperature and model status the user saw. The server recomputes, builds the same summary from its own result and
   compares. If anything differs it stores nothing and returns `409 RESULT_CHANGED` (an error body only; the new
   result is not included, so it cannot be mistaken for a saved record). The frontend re-runs Analyze to show the
   current result. The interface then says: "This analysis has changed since it was shown, for example after an update. Review the updated result,
   then save again." `displayed` is used only for this comparison and is never stored, so a client cannot plant data
   through it.
3. **Record what was used.** Each record keeps `extractor_rules_version`, `knowledge_schema_version`,
   `knowledge_reviewed_at`, `model_status`, `model_version`, `app_release` and `result_schema_version`. If a record is
   shown after the service has changed, the record view lists the versions it was computed with.

If the recomputed result has open follow-up questions, the server returns `409 FOLLOW_UP_PENDING` and stores nothing
(version 1 saves completed results only). **Open decision for Phase 4:** the frontend lets a user skip the follow-up
questions and still shows a result. Under this rule such a result cannot be saved. Phase 4 must either hide Save in
that state (recommended, no backend change) or the rule must be changed with your approval. **Resolved in Phase 4:**
Save is hidden in that state and a note says "To save this analysis, answer the follow-up questions first: only
completed analyses can be saved." The backend rule is unchanged.

---

## 8. Deployment architecture

This section originally described provider-independent requirements before deployment. The current user-reported Alibaba Cloud/Nginx HTTP rehearsal keeps History disabled; these requirements are not claims of verified cloud controls.

### 8.1 Same origin (version 1)

```
                https://germlab.example  (HTTPS terminates here)
                          │
                ┌─────────▼──────────┐
                │  reverse proxy     │   /api/*  → uvicorn (127.0.0.1:8000)
                │  (one machine)     │   /*      → static files from frontend/out/
                └─────────┬──────────┘
                          │
              ┌───────────▼───────────┐        ┌──────────────────────────┐
              │ uvicorn main:app      │───────►│ /data/germ_lab.db (0600) │  persistent volume
              │ one instance          │        │ /data/backups/   (0700)  │
              └───────────────────────┘        └──────────────────────────┘
```

* The browser sees **one origin**: pages and API share scheme, host and port. Cookies are first-party and CORS is not
  involved.
* `NEXT_PUBLIC_API_URL=https://germlab.example` at build time.
* An alternative to the proxy is for FastAPI to serve `out/` itself (`StaticFiles`). That changes `main.py`, so the
  choice belongs to the deployment phase and your course.

### 8.2 Same-site subdomains (later)

`app.germlab.example` (static) and `api.germlab.example` (FastAPI) are different origins but the **same site**.
`SameSite=Lax` cookies still work. CORS must then list `https://app.germlab.example` with credentials (already in the
design). Avoid unrelated domains such as `*.vercel.app` plus `*.onrender.com`: those are cross-site, need
`SameSite=None`, and are blocked by browsers that block third-party cookies.

### 8.3 Environment variables

| Variable | Development | Production (same origin) |
|---|---|---|
| `HISTORY_ENABLED` | `false` by default; set `true` to try it | `true` only with a persistent volume, and only after the blockers in section 10.3 are resolved |
| `GERM_LAB_DB_PATH` | `backend/var/germ_lab.db` | `/data/germ_lab.db` |
| `GERM_LAB_BACKUP_DIR` | `backend/var/backups` | `/data/backups` |
| `GERM_LAB_SECRET_KEY` | optional (random per start, with a warning) | **required**, 32–512 characters of random data, kept in the host's secret store; missing → history unavailable |
| `COOKIE_SECURE` | `false` (http://localhost) | `true` (then `PUBLIC_ORIGIN` must be https) |
| `COOKIE_SAMESITE` | `lax` | `lax` (`strict` allowed; `none` only with `COOKIE_SECURE=true`, and not recommended) |
| `HISTORY_SAVES_PER_HOUR` / `HISTORY_NEW_SESSIONS_PER_HOUR` | `30` / `10` per IP | same |
| `HISTORY_RATE_LIMIT_MAX_KEYS` | `10000` (10–1,000,000) addresses tracked in memory | same |
| `FORWARDED_ALLOW_IPS` (read by uvicorn) | empty: trust no proxy (missing would trust `127.0.0.1,::1`) | the reverse proxy's address only; never `*` |
| `PUBLIC_ORIGIN` | `http://localhost:3000` | `https://germlab.example` |
| `CORS_ORIGINS` | `http://localhost:3000` | `https://germlab.example`, or empty when only same origin is used |
| `SESSION_TTL_DAYS` / `HISTORY_RETENTION_DAYS` | `30` / `30` | `30` / `30` |
| `PURGE_INTERVAL_MINUTES` / `BACKUP_RETENTION_DAYS` | `60` / `7` (1–7 allowed) | `60` / `7` |
| `HISTORY_MAX_RECORDS_PER_SESSION` / `HISTORY_MAX_SESSIONS` / `HISTORY_MAX_BODY_BYTES` | `100` / `10000` / `16384` | same |
| `GERM_LAB_RELEASE` | unset | e.g. the git commit (1–64 letters, digits, `.`, `_`, `-`) |

`config.history_settings()` implements and validates every variable above (Phases 1–3). At start-up only
`HISTORY_ENABLED` is read first (`config.history_enabled()`); the other history settings are read and validated only
when it is true, so a mistake in them cannot affect an app with history off (corrected in Phase 3.1). `CORS_ORIGINS`
is parsed once by `config.cors_origins()` for both the CORS middleware and the history allowlist; an invalid entry
stops start-up with a `ConfigError` naming the variable. Blank and missing mean the default for every variable except
`CORS_ORIGINS` (empty means no cross-origin callers) and `FORWARDED_ALLOW_IPS` (empty means trust no proxy). Every
variable, with its default and allowed values, is in `backend/.env.example`; load it with
`uvicorn main:app --env-file .env`, where variables already set in the shell win over the file. Origins must be exactly
`scheme://host[:port]` in lowercase; `HISTORY_ALLOWED_ORIGINS` from the earlier draft is not a separate variable: the
allowlist is `PUBLIC_ORIGIN` plus `CORS_ORIGINS`, without duplicates. `GERM_LAB_SECRET_KEY` is excluded from the
settings' printed form, so it cannot reach a log through `repr`. An invalid value raises `ConfigError` naming the variable and the rule, never the value.
From Phase 3 an invalid value makes history `unavailable` with a clear log line, and the rest of the app still starts.

In local development the pages (`localhost:3000`) and the API (`localhost:8000`) are different **origins** but the same
**site**. That is why development needs credentialed CORS while same-origin production does not.

### 8.4 SQLite constraints

* **One machine.** Several uvicorn workers on one machine can share the file (WAL allows one writer and many readers).
  Several machines would each have their own file, and so their own, different histories. **Run one instance.**
* **Persistent volume.** A container's own disk is erased on redeploy. Without a volume, set `HISTORY_ENABLED=false`.
* **HTTPS** is required for `Secure` cookies.
* The in-memory rate limits assume one process. With more workers, each worker counts separately; acceptable at this
  scale but documented.

### 8.5 How the three parts deploy together

1. **Build the frontend** with the production `NEXT_PUBLIC_API_URL` → `frontend/out/`, a folder of plain files.
2. **Install the backend** (`requirements.txt` only) with the whole repository, because Research Lab reads `docs/`.
   Set the variables. Start `uvicorn main:app --host 127.0.0.1 --port 8000`.
3. **Database:** attach the volume. On first start the app creates `/data/germ_lab.db` and runs migrations.
4. **Proxy:** HTTPS, `/api` → uvicorn, everything else → `out/`.
5. **Schedule:** a daily backup, and an hourly external purge if the platform may sleep the app.
6. **Check:** `GET /api/history/session` returns `enabled`; save; restart; the record is still there.

---

## 9. Phases, tests and acceptance criteria

Every phase ends with all existing tests still passing (backend `pytest`, frontend `npm test`), a short report, and a
stop for your approval. Commands are listed so you can run them yourself.

### Phase 1: database layer (implemented and approved with conditions, 2026-12-12)

*Purpose:* learn how a schema, keys, indexes, cascades, WAL and versioned migrations work, with no HTTP in the way.

*Result:* `tests/test_history_config.py`, `test_history_db.py` and `test_history_repository.py`, 72 tests, all
passing; the full backend suite 530 passed, 0 failed. Three deliberate faults (foreign keys off, the session filter
removed from a query, `secure_delete` off) were each caught by the tests and then reverted.

* **Tests:**
  * migrating an empty file gives the schema and `user_version = 1`;
  * migrating twice is a no-op;
  * a newer `user_version` is refused;
  * a foreign key violation is rejected (so `foreign_keys` is really on);
  * deleting a session cascades to its records;
  * `UNIQUE (session_id, idempotency_key)` holds;
  * every record query requires `session_id`;
  * file modes are `0600` and `0700`;
  * `git check-ignore` covers all configured paths;
  * configuration parsing rejects invalid values.
* **Acceptance:** all of the above pass; no API or UI change; the practice files are unchanged.
* **Commands to practise:**
  * `sqlite3 backend/var/germ_lab.db '.schema'`
  * `PRAGMA user_version;`
  * `PRAGMA foreign_key_list(analysis_records);`
  * `EXPLAIN QUERY PLAN SELECT … WHERE session_id = ? ORDER BY created_at DESC;` (to see the index used)
  * `../.venv/bin/python -m pytest tests/test_history_db.py -v`

### Phase 2: sessions and security (implemented 2026-12-12, conditionally accepted)

*Purpose:* understand where token entropy, hashing, cookie attributes, sliding expiry and CSRF each stop an attack.

*Result:* `services/session_service.py` (tokens, SHA-256, HMAC CSRF, exact Origin allowlist, cookie attributes,
sliding expiry, revocation with a tombstone), `services/rate_limit.py` (in-memory sliding window, bounded keys) and
the Phase 2 settings in `config.history_settings()`. Tests: `test_session_service.py`, `test_rate_limit.py` and the
Phase 2 part of `test_history_config.py`; the full backend suite 596 passed, 0 failed. Four deliberate faults (raw
token stored, `==` instead of `compare_digest`, prefix Origin match, CSRF not bound to the session) were each caught
and reverted. Nothing is wired into an endpoint or into start-up yet.

* **Tests:**
  * tokens are unique and 43 characters long;
  * only the hash is stored;
  * an expired session is treated as absent;
  * sliding updates happen at most once an hour;
  * the CSRF token is stable for a session, changes with the secret, and dies with the session;
  * constant-time comparison is used;
  * the Origin allowlist works, and a missing Origin is rejected;
  * rate-limit windows work, using an injected clock.
* **Acceptance:** tests pass; no endpoint exists yet.
* **Commands to practise:**
  * `python -c "import secrets; print(secrets.token_urlsafe(32))"`
  * hash it with `hashlib`, and compare `hmac.compare_digest` with `==`.

### Phase 3: History API (approved and merged, 2026-12-12)

*Purpose:* HTTP contracts, credentialed CORS and preflight, proving isolation, and proving the analyze contract did not
change.

*Result:* `schemas/history.py`, `services/history_service.py`, `services/history_runtime.py`, `routers/history.py`,
the `HistoryRequestGuard` middleware (body limit before parsing, `no-store`), dependency injection with one database
connection per request, lifespan start-up that opens the database only when enabled and turns any failure into
`unavailable`, an hourly purge task, credentialed CORS with exact origins, and migration 2. `tests/test_history_api.py`
(57 tests through the real app and lifespan) plus two limiter concurrency tests. Full backend suite: **659 passed, 0
failed**; frontend 73 passed. The analyze operation in OpenAPI is byte-identical to the previous commit. Ten deliberate
faults (Origin check, CSRF check, consent, follow-up rule, fingerprint, `no-store`, declared length, streamed length,
session expiry, cookie clearing) were each caught by a failing test and reverted. A local walkthrough on port 8003 with
two curl visitors confirmed every endpoint, and its server log contained no token, CSRF value, secret or symptom text.

* **Tests (TestClient, temporary database):**
  * **cookie behaviour:**
    * no cookie → empty list and no `Set-Cookie`;
    * the first save → `201`, a cookie with `HttpOnly`, `SameSite=Lax`, `Path=/api/history` and `Max-Age`, plus
      `Secure` when configured;
  * **saves:**
    * a repeated `idempotency_key` → `200` with `replayed: true` and still one row;
    * `consent` other than `true` → `422`;
    * `save_message: false` → `message_text` is NULL;
    * no `evidence`, `sex`, `age_60_plus` or `contact_with_confirmed` anywhere in the row;
    * versions recorded;
  * **isolation and protection:**
    * **client A cannot read or delete client B's record (`404`);**
    * missing or wrong CSRF token or Origin → `403`;
  * **limits:** body over limit → `413`; 101st record → `409`; rate limit → `429` with `Retry-After`;
  * **clear and failure:**
    * Clear → `204`, the cookie is cleared, the session and its records are gone;
    * an unwritable database → `/session` returns `unavailable` **and analyze, knowledge, surveillance and research
      still return `200`**;
  * **existing behaviour:**
    * **every existing analyze test passes unchanged, and analyze never returns `Set-Cookie`;**
    * a privacy test with a synthetic sentence: neither it nor the token appears in `caplog`.
* **Acceptance:** all pass; the OpenAPI document shows the new endpoints; `/api/symptoms/analyze` in the schema is
  unchanged (compared before and after).
* **Commands to practise:** `curl` with a cookie jar:
  * `curl -c jar.txt -b jar.txt -H 'Origin: http://localhost:3000' -H 'Content-Type: application/json' -d @save.json http://127.0.0.1:8000/api/history -i`
  * then repeat it to see the replay;
  * then try a wrong Origin.

### Phase 3.1: configuration hardening (approved and merged, 2026-12-12)

*Result:* `backend/.env.example` lists every backend variable with its default and allowed values, and a test proves
its names match `config.py` and its values are the built-in defaults. Three corrections: uvicorn's proxy-header
default documented and the template trusts no proxy; history settings are not validated while history is off; one
exact-origin parser for CORS and history (an invalid origin now stops start-up instead of silently never matching).
Blank `COOKIE_SAMESITE` and `PUBLIC_ORIGIN` now mean the default, like every other variable. `.gitignore` also covers
private keys and certificates. Tests: `tests/test_config_env.py`.

### Phase 4: frontend (approved and merged, 2026-12-12)

*Result:* `lib/api.js` (history calls only send `credentials: "include"`; the CSRF token is kept in memory and
recovered from `GET /session`; one refresh and retry on `CSRF_FAILED`), `historyState.js` (reducer),
`HistorySave.jsx`, `HistorySection.jsx`, `HistoryRecord.jsx`, `css/history.css`, and small additions to
`GermDetective.jsx`, `SymptomInput.jsx` and `copy.js`. Save sends the exact request behind the result on screen
(`analysedRequest`), never the form's current contents. A late save reply for an earlier result is ignored by its
idempotency key. The Save button uses `aria-disabled` while saving and after saving, so keyboard focus is not lost.
`tests/history.test.js`: 30 tests; frontend 103 passed. Browser checks (headless Brave on an isolated build and a
temporary backend): 40 checks with history enabled (save, reload, second profile, cookie flags, keyboard-only delete
with focus moves, clear, contrast, no overflow at 1440/768/390/375 px), 5 each with history disabled and unavailable,
and the skipped-questions note. Computed styles of every element on the other five pages are identical before and
after at 1440 and 390 px; on Germ Detective with history enabled only the new button's 60 px changes sizes and
positions, and with history disabled the page is identical.

*Purpose:* `fetch` with credentials, consent design, accessible confirmations, isolation from the redesign.

* **Tests:**
  * the reducer: every state in section 5.2, and the idempotency key changes per result;
  * `api.js`: only the history functions send `credentials`, and `CSRF_FAILED` triggers one refresh and retry;
  * the copy rules (existing test) cover the new English text.
* **Browser checks (headless browser harness):**
  * analyse → save (box unticked) → View history → open → delete → clear;
  * reload keeps the records;
  * a second browser profile sees none;
  * disabled and unavailable states hide the controls;
  * keyboard only, focus ring and contrast;
  * no horizontal overflow at 1440, 768, 390 and 375 px;
  * other pages' computed styles are unchanged.
* **Acceptance:** the above pass; no change to the analysis interface beyond the new button and panel.

### Phase 5: lifecycle and privacy hardening (completed locally 2026-12-12)

*Result:* `services/history_lifecycle.py` (backup, pruning by name time, restore with tombstone replay and time purge,
purge) and three scripts: `backup_history_db`, `restore_history_db` (dry run unless `--apply`; `--live-db-lost`),
`purge_history`. The scheduled purge also prunes backups. One bug fixed: the session/record invariant of section 7.5
was not enforced (a session could end up to an hour before its newest record, and the cascade would delete the
record early); see section 7.5. New: `SessionInfo.deletion_days`, the `SESSION_TTL_DAYS ≥ HISTORY_RETENTION_DAYS`
rule, and the deletion notice in the Save panel and the History section. Tests: `tests/test_history_lifecycle.py`
(26), 3 API tests, 2 frontend tests; backend 725 passed, frontend 105 passed; 16 of 16 deliberate mutations caught.

*Purpose:* retention and deletion as code that can be tested.

* **Tests (injected clock):**
  * a record expires at 30 days and is hidden at once, then deleted from the live database by purge;
  * the session slides;
  * the cascade never removes a record early;
  * tombstones are written on single delete and purged after `purge_after`;
  * backups older than `BACKUP_RETENTION_DAYS` are removed;
  * restoring an old backup does not return records deleted later (tombstone replay) or expired by time;
  * the WAL is checkpointed after a purge;
  * `secure_delete` is on.
* **Acceptance:** all pass; the privacy wording in the UI matches section 7.5 exactly.
* **Commands to practise:**
  * `python -m scripts.backup_history_db`
  * `python -m scripts.restore_history_db <file>` on a copy
  * `PRAGMA integrity_check;`

### Phase 6: deployment rehearsal (completed locally and approved 2026-12-12)

*Result:* [`history-operations.md`](history-operations.md) is the runbook: what runs, what any reverse proxy must do,
production variables, first start, routine backups and purges, checks, backup and restore, troubleshooting, and the
rehearsal record. The rehearsal used macOS's built-in Apache as the reverse proxy (no installation; your course's
proxy can replace it if it meets the runbook's checklist), one origin over HTTP and over HTTPS with a self-signed
certificate. Results: records survive a uvicorn restart; deleting the volume folder deletes every history; the backup
and restore drill replayed a "Delete all" made after the backup, so a copied cookie stayed useless; with history
behind the proxy, `FORWARDED_ALLOW_IPS` decides whether rate limits see each visitor or only the proxy; zero CORS
preflights with one origin; `Secure` cookie over HTTPS. No code changed in this phase.
Finding: section 7.8 says the app warns at start-up when file modes are wider than intended. The code resets the
database file to `0600` on every start but does not check an existing folder; the runbook adds a weekly manual check.

*Purpose:* see how pages, API and database run together and what "persistent" means.

* **Local rehearsal:** build the static site, run uvicorn on 127.0.0.1, and put a local reverse proxy (your course's
  choice) in front, giving one origin. Then:
  * save; restart uvicorn; the record is still there;
  * delete the volume folder; the data is gone (the lesson);
  * run a backup and restore drill.
* **Acceptance:** the operations runbook (`history-operations.md`) has been followed step by step and its results recorded.

---

## 10. Risks and unresolved decisions

### 10.1 Risks

| Risk | Likelihood and impact | Mitigation |
|---|---|---|
| SQLite on a temporary disk loses all history | High on many free tiers | Persistent volume, or `HISTORY_ENABLED=false` |
| Running two instances splits history | Medium | Run one instance (documented). Postgres would be a later, separate change; SQL lives only in the repository. |
| Health text in plain form in the file and backups | Inherent | Consent, short retention, `0600`, private volume, encrypted off-host backups; a public-deployment blocker (10.3) |
| Restore after total loss of the live database brings back single deletions | Low | Seven-day backup retention bounds the window; tombstone replay when the live database exists |
| A deploy between viewing and saving makes the saved result differ from the one shown | Very low | Versions are stored; the saved record is shown after saving so the user can check it |
| Real visitors type real symptoms on a public site | Certain once public | Off by default, clear wording, delete controls, no logs of text |
| Credentialed CORS misconfigured | Medium during development | Exact origin list, never `*`; tests for allowed and denied origins |
| In-memory rate limits reset on restart and are per worker | Low | Acceptable for a portfolio; documented |
| More code in a learning project | Certain | Phased delivery with tests and an approval stop per phase |

### 10.2 Decisions (resolved at the Phase 1 approval, 2026-12-12)

1. **Encryption:** no new dependency now; synthetic data only. Must be reviewed before public storage of health text.
2. **Analyze endpoint protections:** a separate task; must be reviewed before public deployment.
3. **Privacy wording:** concise English covering voluntary saving, separate text consent, retention, deletion and
   browser-only scope.
4. **Limits:** approved as listed in section 1, all configurable.
5. **Follow-up questions:** completed results only.
6. **Proxy or `StaticFiles`:** deferred until after the deployment lessons.
7. **`GERM_LAB_RELEASE`:** approved and stored with every record.
8. **Skipped follow-up questions (Phase 4):** Save is hidden and a note explains why; backend unchanged (section 7.13).

### 10.3 Public-deployment blockers

History must not be enabled on a public deployment (`HISTORY_ENABLED=true` on a site anyone can reach) until each of
these has an approved resolution:

| Blocker | Why |
|---|---|
| Backup restore after loss of the live database | Deletions and revocations made after the backup cannot be replayed (section 7.7) |
| Session revocation surviving every restore path | A revoked session must never become usable again |
| Encryption at rest and production storage protection | Health-related text is plain text in the file and backups (section 7.1) |
| Analyze endpoint review | Its validation, rate limits and logging were reviewed only for history (section 7.12) |
| Physical erasure expectations | Snapshots and storage media are outside the app's control; the privacy text must match section 7.5 |
| Production proxy and rate-limit configuration | `FORWARDED_ALLOW_IPS` (or `--forwarded-allow-ips`) must name the real proxy, never `*`; limits are in memory, per process and reset on restart; the access log of the proxy and uvicorn records request paths (record ids) and addresses, and needs its own retention rule |

---

## 11. From practice3.py to the official design: a beginner's guide

Your practice app already contains the core ideas. This table shows each idea, the risk it had, and the version the
official app will use.

| Idea in `practice3.py` / `practice_storage.py` | What it taught | What changes for the official app, and why |
|---|---|---|
| `get_session_id()` reads cookie `session_id`, or creates `uuid4().hex` | How a cookie identifies a returning browser | The token is 256-bit `secrets.token_urlsafe`, and **only its SHA-256 is stored**. In the practice app the database held the cookie value itself, so anyone who read the database could act as any visitor. |
| A session is created on **every** request without a cookie | Lazy creation | A session is created **only on the first save**. Visitors who never save get no cookie and leave nothing behind. |
| `set_cookie(httponly=True, samesite="lax", max_age=30 days)` | Cookie attributes | Adds `Secure` in production and `Path=/api/history`, and adds **server-side expiry**. The practice cookie's `max_age` was the only expiry, and the server believed any cookie forever. |
| Any cookie value is accepted | | Unknown or expired tokens are treated as "no session". The value is only ever hashed, never used directly. |
| `history` table with `session_id TEXT` | One table, filter by session | Two tables: `sessions` and `analysis_records`, linked by a **foreign key with `ON DELETE CASCADE`**. Deleting a session deletes its records, and SQLite enforces the link once `PRAGMA foreign_keys = ON` is set. |
| `init_db()` runs at import; checks `PRAGMA table_info` then `ALTER TABLE` | Schema migration | Numbered migrations tracked by `PRAGMA user_version`, run in `lifespan`, one transaction per step. Each step is tested. Running at import time made errors crash the whole app, and the table check only handled one column. |
| Stores `text` and `findings` **always** | Persisting results | Nothing is stored without **Save analysis**. Text needs a **second** consent. `evidence` is removed because it is text too. |
| `findings` stored as `json.dumps` | JSON columns | Same idea (`result_json`), plus a `result_schema_version` so old records can still be read after the format changes, plus the extractor, knowledge and model versions. |
| `CREATE INDEX … (session_id, created_at DESC, id DESC)` | Index for "my newest records" | Kept, the same idea. `EXPLAIN QUERY PLAN` in Phase 1 shows it in use. |
| `allow_origins=["http://localhost:3005"]`, `allow_credentials=True` | Credentialed CORS | Origins come from configuration. A `DELETE` method, an Origin check and a CSRF token are added, because cookies make cross-site request forgery possible. |
| Everything in one file | Fast to learn | Router (HTTP and cookies) → service (rules) → repository (SQL), like the rest of Germ Lab. Each layer is tested on its own. |
| `DB_FILE` fixed next to the code | | `GERM_LAB_DB_PATH`. In production it points to a persistent volume outside the repository. |
| No delete, no retention | | Delete one, clear all, 30-day expiry, scheduled purge, `secure_delete`, backup retention and safe restore. |
| No tests | | Tests at every layer, including two-browser isolation and "no text in the logs". |

**The one-sentence summary:** the practice app taught *how* cookies, sessions and SQLite fit together. The official
design adds *when* data may exist (consent and retention), *who* may reach it (hashing, isolation, CSRF), and *where* it
lives (configuration, volume, backups).
