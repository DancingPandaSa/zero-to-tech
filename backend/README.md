# Backend — FastAPI

Educational project. Germ Detective does not diagnose illness. All data is synthetic or comes from public, cited sources.

## Run

From the repository root:

```sh
source .venv/bin/activate
pip install -r backend/requirements.txt -r backend/requirements-dev.txt
cd backend
uvicorn main:app --reload --port 8000
```

`CORS_ORIGINS` (comma-separated) overrides the allowed origins. Default: `http://localhost:3000,http://localhost:3005`.

## Test

```sh
cd backend
python -m pytest                       # all tests
python -m scripts.evaluate_extractor   # symptom-extraction metrics and failure list
```

## Structure

| Path | Responsibility |
|---|---|
| `main.py` | App assembly only: CORS, request-id middleware, error handlers, routers |
| `config.py` | Environment settings |
| `middleware.py` | `X-Request-ID` on every request and response |
| `errors.py` | `{"error": {...}}` responses for `/api/symptoms/*`; other endpoints keep FastAPI's default format |
| `dependencies.py` | Builds services once; tests override them |
| `routers/` | HTTP layer: `infections.py`, `chat.py` (deprecated, unchanged), `symptoms.py` |
| `schemas/` | Pydantic request / response contracts |
| `services/symptom_lexicon.py` | English / Chinese vocabulary, negation and uncertainty cues (data only) |
| `services/symptom_extractor.py` | Text → symptoms (present / absent / uncertain), duration, temperature |
| `services/triage_rules.py` | Emergency warning signs (wording and sources from the knowledge file) |
| `services/follow_up.py` | Which questions to ask next (max 3 per round) |
| `services/prediction_service.py` | Per-disease predictions, allowed only for models approved in the registry |
| `services/analysis_service.py` | Runs the steps above in order |
| `repositories/` | Load and validate `data/medical_knowledge.json` and `models/registry.json` |
| `data/medical_knowledge.json` | Emergency warning signs quoted from US CDC pages, with URLs and dates |
| `models/registry.json` | Prediction models and whether they are approved. Currently empty |
| `tests/fixtures/symptom_eval.jsonl` | 120 labelled sentences (60 English, 60 Chinese) |

## `POST /api/symptoms/analyze`

```json
{ "message": "I have a fever and cough for two days.", "locale": "en",
  "answers": { "trouble_breathing": "no" }, "context": { "duration_days": null } }
```

Flow: extract → apply answers (answers win) → emergency check → follow-up questions → predictions → response.

- A symptom is `present`, `absent`, `uncertain` or `unknown`. Unknown is never treated as absent.
- `predictions.*.value` is `null` with `status: "not_available"` because no model is approved. `null` means "no result", not "zero".
- The request text is not stored and not logged.

See `docs/germ-detective/` for research, architecture and the implementation plan.
