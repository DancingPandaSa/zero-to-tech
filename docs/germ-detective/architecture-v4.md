# Germ Lab architecture (v4)

Three pages served as a static Next.js site (`frontend/`, App Router, `output: "export"`) talking to one FastAPI app (`backend/`). There is no database and no external AI service. Data is read from JSON files at startup.

| Page | Route | Data |
|---|---|---|
| Home | `/` | static text (`data/pageData.js`) |
| Virus Tracker | `/dashboard` | local mock data (`frontend/data/`), no API call |
| Germ Detective | `/detective` | `POST /api/symptoms/analyze`, `GET /api/knowledge/tests`, `GET /api/knowledge/prevention`, `GET /api/research/covidpred` |
| Infection Map | `/map` | local mock data, no API call |

`GET /api/infections` and `POST /api/chat` still exist on the backend (contract kept) but no page calls them today, so `lib/api.js` has no client functions for them.

## 1. Before and after (backend symptom analysis)

```
v3                                              v4
services/symptom_extractor.py (389 lines)       services/symptom_extractor.py (131 lines, facade, same API)
  English + Chinese rules, one file               ├─ services/nlp/text.py          normalise, terms, clauses, non-English check
services/symptom_lexicon.py                        ├─ services/nlp/status.py        present / absent / uncertain
  EN + zh vocabulary                               ├─ services/nlp/context.py       experiencer, temporality
locale threaded through every service            └─ services/nlp/measurements.py  duration, temperature
medical_knowledge.json {en, zh-TW}              services/symptom_lexicon.py      English vocabulary (data only)
"Limitations" in a collapsed footer             no locale in services; locale accepted and ignored at the API edge
                                                medical_knowledge.json {en}
                                                research/extractor_versions/v2, v3  archived, hash-checked
                                                Safety notice always visible; input_notice for non-English text
```

## 2. Request flow: one analysis

```
Browser                                   FastAPI (backend/)
───────                                   ──────────────────
SymptomInput.jsx → reducer (state.js)
GermDetective.jsx
  analyzeSymptoms(buildRequest(state))    middleware.py  request_id_middleware: X-Request-ID
  lib/api.js  POST /api/symptoms/analyze  ─────────────▶ routers/symptoms.py  analyze()
                                                           body validated by schemas/symptoms.py AnalyzeRequest
                                                           service from dependencies.py get_analysis_service()
                                                         services/analysis_service.py  AnalysisService.analyze()
                                                           1 symptom_extractor.extract(message)
                                                           2 merge the user's yes/no/not-sure answers
                                                           3 triage_rules.evaluate()      emergency banner?
                                                           4 follow_up.next_questions()
                                                           5 PredictionService.predict()  always "Not available"
                                                           6 knowledge_service: tests, prevention
                                                           7 ui_text: SAFETY_NOTICE, LIMITATIONS, input_notice
                                                         ◀───────────── AnalyzeResponse (JSON)
TriageBanner, DetectedSymptoms,           errors.py: every error → ErrorResponse {error, request_id}
FollowUpQuestions, SafetyNotice, …
```

## 3. Module inputs and outputs

| Module | Input | Output | Notes |
|---|---|---|---|
| `routers/*.py` | HTTP request | HTTP response | Thin: validate, call one service, return |
| `schemas/*.py` | — | Pydantic models | The API contract; `extra="forbid"` on requests |
| `dependencies.py` | — | Services built once (`lru_cache`) | How routers get services (`Depends`) |
| `repositories/knowledge_repository.py` | `data/medical_knowledge.json` | `MedicalKnowledge` | Rejects unsourced or non-English entries at startup |
| `services/analysis_service.py` | `AnalyzeRequest`, request id | `AnalyzeResponse` | Orchestrates only, holds no rules |
| `services/symptom_extractor.py` | text | `ExtractionResult` (findings, duration, temperature, `unsupported_text`) | Public entry point of the NLP rules |
| `services/nlp/text.py` | text, term lists | normalised text, compiled patterns, clause spans | Pure functions |
| `services/nlp/status.py` | text before/inside/after a term | `present` / `absent` / `uncertain` | |
| `services/nlp/context.py` | text, clause spans, mentions | experiencer, temporality per mention | |
| `services/nlp/measurements.py` | text | days, °C | `FEVER_THRESHOLD_C = 38.0` |
| `services/triage_rules.py` | statuses, knowledge | `emergency` or `general` + messages | Present/uncertain red flag → emergency |
| `services/follow_up.py` | statuses, duration, triage level | up to N questions | None once emergency |
| `services/prediction_service.py` | features | "Not available" for every model | No model is approved for individuals |
| `services/ui_text.py` | — | English strings | Safety notice, limitations, notices |
| `research/extractor_versions/` | version name | archived `extract` | Benchmarks and tests only, never the API |

## 4. Frontend

- `frontend/lib/api.js`: one function per endpoint; base URL from `NEXT_PUBLIC_API_URL` (inlined at build time).
- `frontend/components/GermDetective.jsx`: page logic; state in `germ-detective/state.js` (reducer, `buildRequest`), text in `germ-detective/copy.js`.
- `frontend/components/germ-detective/SafetyNotice.jsx`: always rendered, directly after the input.
- CSS by area in `frontend/css/` (design tokens, Rubber Hose / RicoUI style).

Related: [symptom-extractor-v4.md](symptom-extractor-v4.md), [medical-safety.md](medical-safety.md), [language-scope.md](language-scope.md), [dependencies.md](dependencies.md).
