# Dependencies (backend)

Three files, by purpose. The API needs only the first.

| File | For | Packages (pinned) |
|---|---|---|
| `backend/requirements.txt` | Running the API | fastapi 0.165.1, pydantic 2.14.4, uvicorn[standard] 0.55.0 |
| `backend/requirements-dev.txt` | Tests | `-r requirements.txt`, pytest 9.2.0, httpx 0.29.0 (FastAPI's TestClient) |
| `backend/requirements-research.txt` | Offline research only, never imported by the API | lightgbm 4.7.0, scikit-learn 1.9.1, numpy 2.5.5, medspacy 1.3.1 (Python 3.12 only) |

No new library, framework, database or AI API was added in v4. The extractor uses only the Python standard library (`re`, `unicodedata`, `dataclasses`).

## Clean runtime check (2026-12-06)

Goal: prove the API starts and every endpoint works with `requirements.txt` alone. The main `.venv` and `.venv-research` were not touched.

```bash
python3 -m venv /tmp/…/runtime-venv          # Homebrew Python 3.14.2, a throwaway folder
runtime-venv/bin/pip install -r backend/requirements.txt
runtime-venv/bin/pip freeze
cd backend && ../runtime-venv/bin/uvicorn main:app --port 8010
```

**Installed** (pip freeze): fastapi 0.165.1, pydantic 2.14.4, pydantic_core 2.50.5, uvicorn 0.55.0, starlette 1.10.0, anyio 4.16.0, annotated-doc 0.0.7, annotated-types 0.8.0, click 8.5.1, h11 0.16.0, httptools 0.9.0, idna 3.21, opentelemetry-api 1.46.1, python-dotenv 1.2.4, PyYAML 6.0.4, typing_extensions 4.16.0, typing-inspection 0.4.5, uvloop 0.23.0, watchfiles 1.3.0, websockets 17.4. Everything except the first three comes in as a dependency of fastapi or uvicorn[standard].

**Not installed** (checked): lightgbm, scikit-learn, numpy, medspacy, spacy, pytest, httpx.

**Endpoints (curl):**

| Request | Result |
|---|---|
| `GET /`, `GET /docs`, `GET /openapi.json` | 200 |
| `GET /api/infections` | 200 |
| `GET /api/knowledge/tests`, `/api/knowledge/prevention` | 200 |
| same with `?locale=zh-TW` (legacy) | 200, English |
| same with `?locale=fr` | 422, standard error format |
| `GET /api/research/covidpred` | 200 (reads `models/covidpred-repro-v1/metrics.json`; no ML package needed) |
| `POST /api/symptoms/analyze` (valid) | 200 |
| `POST /api/symptoms/analyze` (invalid body) | 422, standard error format |
| `POST /api/chat` | 200 |
| unknown path | 404 |

**Startup and shutdown:** the log shows the knowledge and infection data loading at startup and a clean shutdown on Ctrl-C (exit code 0). No message text appears in the logs.

## medspaCy environment marker

`medspacy==1.3.1 ; python_version == "3.12"`. Before v4 it was `python_version < "3.14"`, which would also select 3.13 and older versions that were never tested. Package metadata alone allows Python ≥3.8, but spaCy 3.8 needs ≥3.10 and quicksectx publishes wheels only up to cp312, so 3.13 would need a C++ build. Checked: the marker is false on 3.14.2 (main `.venv`) and true on 3.12.14 (`.venv-research`). Widen it only after testing.

## Deferred technical task: C++ toolchain

**Status: deferred, not fixed** (the fix needs `sudo`, which this project does not use).

- *Symptom:* building C++ extensions (e.g. medspaCy's dependencies from source) fails because standard headers cannot be found.
- *Diagnosis:* an old, partial copy of the C++ headers in `/Library/Developer/CommandLineTools/usr/include/c++/v1` (3 files) is searched before the SDK's complete headers.
- *Workaround, no system change:* point the compiler at the SDK headers for one command, e.g. `CPLUS_INCLUDE_PATH="$(xcrun --show-sdk-path)/usr/include/c++/v1" pip install …`.
- *Fix options (all need administrator rights, so deferred):* remove or rename the stale folder, or reinstall the Command Line Tools.
- *Impact today:* none on the app. The API has no compiled dependencies, and medspaCy runs from wheels in the Python 3.12 research environment.
