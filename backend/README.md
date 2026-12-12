# Backend — FastAPI

## Symptom Watch

Four read-only synthetic-data endpoints are available under the `surveillance` Swagger tag:
`GET /api/surveillance/summary`, `GET /api/surveillance/trends`,
`GET /api/surveillance/symptoms`, and `GET /api/surveillance/outcomes`.
The existing dashboard is documented in [Phase 3.1](../docs/surveillance/phase-3.1.md).
The new backend-only linked-cohort endpoint, experimental 168-hour follow-up rules,
source reconciliations and Swagger learning guide are in [Phase 4.1](../docs/surveillance/phase-4.1.md)
and its [cohort definition contract](../docs/surveillance/phase-4.1-definitions.md).
The [Phase 2 guide](../docs/surveillance/phase-2.md) remains historical documentation of the daily API.
No Symptom Watch cohort visualization has been implemented; Phase 4.2 requires review first.

Educational project. Germ Detective does not diagnose illness. All data is synthetic or comes from public, cited sources.

## Run

From the repository root:

```sh
source .venv/bin/activate
pip install -r backend/requirements.txt       # runtime only: fastapi, pydantic, uvicorn
cd backend
uvicorn main:app --reload --port 8000
```

## Configuration

Settings come from environment variables; every one has a working default, so the command above needs none.
`.env.example` lists them all, with defaults and allowed values. To use a file instead of exporting variables:

```sh
cd backend
cp .env.example .env                          # .env is private and ignored by Git
uvicorn main:app --env-file .env --port 8000  # restart after editing .env
```

Precedence: a variable set in the shell wins over `.env`, which wins over the default in `config.py`.
Blank means the default, except `CORS_ORIGINS` (blank: no cross-origin callers; default
`http://localhost:3000,http://localhost:3005`) and `FORWARDED_ALLOW_IPS` (blank: trust no proxy).
An invalid `CORS_ORIGINS` entry, such as a trailing slash, stops start-up with a message naming the variable.

## Test

```sh
pip install -r backend/requirements-dev.txt   # runtime + pytest + httpx
cd backend
python -m pytest                       # all tests (research tests are skipped without research packages)
python -m scripts.evaluate_extractor   # symptom-extraction metrics and failure list (development set)
python -m scripts.evaluate_extractor tests/fixtures/symptom_context_dev.jsonl   # who / when (v3)
python -m scripts.benchmark_extractor --versions v2 v3 v4 --details   # version comparison, all English sets
```

More: `docs/germ-detective/testing.md`.

Dependencies are split by use; each file says how it was decided:

| File | For | Contents |
|---|---|---|
| `requirements.txt` | Running the API | fastapi, pydantic, uvicorn — the only third-party imports of the app |
| `requirements-dev.txt` | Tests | the runtime file + pytest, httpx |
| `requirements-research.txt` | Offline research only | lightgbm, scikit-learn, numpy; medspacy only on Python 3.12 (separate `.venv-research`) |

## Structure

| Path | Responsibility |
|---|---|
| `main.py` | App assembly only: CORS, request-id middleware, error handlers, routers |
| `config.py` | Environment settings |
| `middleware.py` | `X-Request-ID` on every request and response |
| `errors.py` | `{"error": {...}}` responses for `/api/symptoms/*`; other endpoints keep FastAPI's default format |
| `dependencies.py` | Builds services once; tests override them |
| `routers/` | HTTP layer: `infections.py`, `chat.py` (deprecated, unchanged), `symptoms.py`, `knowledge.py`, `research.py` |
| `schemas/` | Pydantic request / response contracts |
| `services/symptom_lexicon.py` | English vocabulary (AU and US); negation, uncertainty, person and time cues (data only) |
| `services/symptom_extractor.py` | Public entry point. Text → symptoms: status (present / absent / uncertain), experiencer (self / family / other), temporality (current / past / resolved); duration, temperature. Rules version in `RULES_VERSION` (`v4`) |
| `services/nlp/` | The extractor's parts: `text.py` (normalise, patterns, clauses, non-English check), `status.py`, `context.py` (who / when), `measurements.py` |
| `services/ui_text.py` | English UI strings: safety notice, limitations, non-English notice |
| `research/extractor_versions/` | Archived v2 and v3 extractors, byte-identical and hash-checked, for benchmarks only |
| `services/triage_rules.py` | Emergency warning signs (wording and sources from the knowledge file) |
| `services/follow_up.py` | Which questions to ask next (max 3 per round) |
| `services/prediction_service.py` | Per-disease predictions, allowed only for models approved in the registry |
| `services/analysis_service.py` | Runs the steps above in order |
| `repositories/` | Load and validate `data/medical_knowledge.json` and `models/registry.json` |
| `data/medical_knowledge.json` | Emergency warning signs quoted from US CDC pages, with URLs and dates |
| `models/registry.json` | Prediction models and whether they are approved. Currently empty |
| `tests/fixtures/symptom_eval.jsonl` | Development set: 120 labelled sentences (60 English, 60 Chinese) |
| `tests/fixtures/symptom_challenge.jsonl` | Challenge set: 60 sentences, used for tuning after its first run |
| `tests/fixtures/symptom_context_dev.jsonl` | Development set for who / when (v3): 40 sentences |
| `tests/fixtures/symptom_dev_v4_en.jsonl` | Development set v4: 111 English sentences tagged by category (v4 was tuned on it) |
| `tests/fixtures/blind/` | Blind set v1 (100 sentences) + `MANIFEST.json` with hashes. Blind for v3 only; its error categories guided v4 (`USAGE-LOG.md`) |
| `tests/fixtures/blind_v2/` | `MANIFEST.json` only: v4 rule hashes frozen; data **Independent Validation Pending** |
| `scripts/benchmark_extractor.py` | v2 / v3 / v4 comparison on the English sets |
| `scripts/compare_medspacy.py` | Research only: rules vs medspaCy (needs `.venv-research`) |

## `POST /api/symptoms/analyze`

```json
{ "message": "I have a fever and cough for two days.",
  "answers": { "trouble_breathing": "no" }, "context": { "duration_days": null } }
```

Flow: extract → apply answers (answers win) → emergency check → follow-up questions → predictions → response.

- A symptom is `present`, `absent`, `uncertain` or `unknown`. Unknown is never treated as absent.
- Symptoms read from the text also carry `experiencer` (`self` / `family` / `other`) and `temporality` (`current` / `past` / `resolved`); both are `null` for answers and unknown symptoms. These fields were added without changing existing ones. The emergency check does not use them yet: a family member's or a past warning sign still triggers it (to be confirmed by a clinician, see `docs/germ-detective/medical-safety.md` §4).
- `predictions.*.value` is `null` with `status: "not_available"` because no model is approved. `null` means "no result", not "zero".
- English only. `locale` is still accepted (deprecated, ignored) so old clients keep working. Text with non-Latin letters gets `input_notice`, an English message saying it was not read.
- `limitations` always starts with the four safety statements (`services/ui_text.py` `SAFETY_NOTICE`).
- The request text is not stored and not logged.

Documentation index: `docs/germ-detective/README.md`.

## Research (Phase 3, offline)

A reproduction of the covidpred COVID-19 symptom model, with the calibration check its paper did not report. The research code is not used by the API.

```sh
pip install -r requirements-research.txt   # lightgbm, scikit-learn, numpy (medspacy is skipped on 3.14)
python -m research.download_data           # data into research/data/ (git-ignored, checksummed)
python -m research.covidpred_reproduction  # writes models/covidpred-repro-v1/metrics.json and model files
```

The results and the reasons these scores must not be shown as probabilities are in [`models/covidpred-repro-v1/model-card.md`](models/covidpred-repro-v1/model-card.md). The tests in `tests/test_research_covidpred.py` use synthetic rows and are skipped if the research packages are not installed.

## Research: medspaCy comparison (offline, Python 3.12)

medspaCy is not a dependency of the API. Its compiled dependencies have no Python 3.14 wheels, so it lives in a separate environment:

```sh
uv venv --python 3.12 ../.venv-research
uv pip install --python ../.venv-research/bin/python -r requirements-research.txt
../.venv-research/bin/python -m scripts.compare_medspacy
```

Exact package versions: `docs/germ-detective/benchmarks/medspacy-env-py312.txt`. Method, results and the decision: `docs/germ-detective/medspacy-benchmark.md`.

