# Symptom Watch — Phase 2.1 and Phase 3 review

Implemented for review on 2026-12-06. English-only, synthetic data only. No dependencies installed, commits created or pushes performed. Earlier Phase 1 and Phase 2 artifacts are retained as historical evidence, so their laboratory coverage examples may differ from the new supplemental coverage version.

## Review artifacts

- [Desktop dashboard, 1440 CSS pixels](symptom-watch-1440.png)
- [Mobile dashboard, 320 CSS pixels](symptom-watch-320.png)
- [Actual source-row/API reconciliations](phase-3-reconciliation.json)
- [Preserved-file checks](phase-3-preservation.json)

The page is `/surveillance`, labelled **Symptom Watch** in navigation, with **Symptom Surveillance** as document title and **Symptom Watch!** as hero heading. It retains existing cream backgrounds, outlines, offset shadows, typography and mascots. It contains filters, independent feed coverage, nine compact daily cards, sorted symptom bars, selectable symptom trends, aligned laboratory-positive trends, a shared date cursor and expandable definitions. Cards have no miniature charts.

## Laboratory coverage design

Original `backend/data/surveillance/` records and manifest remain unchanged. A supplemental version lives in `backend/data/surveillance_coverage/v1/`: `manifest.json` binds the original source hashes, timezone, snapshot and period; `laboratory_feed.json` contains 526 timestamped audit events for 183 dates.

The explicitly simulated independent feed uses zero-based date ordinal. A date ends missing when ordinal modulo 41 equals 19; otherwise unknown when modulo 31 equals 12; otherwise partial when modulo 23 equals 9; otherwise complete. Each date opens unknown. Receipt events occur the next day at 06:00; eligible reconciliation closes at day five, 00:00. At the dataset snapshot there are **166 complete, 7 partial, 4 missing and 6 unknown dates**. Status is generated from this documented calendar process, never from the presence of result rows.

Complete means the simulated finalized collected-result feed was reconciled, not that everybody was tested. Validators bind source hashes, require all dates and an initial unknown event, reject duplicate audit events, premature closure, revisions arriving after closure and collected pending results at closure. An absent supplement falls back to unknown. An invalid present supplement fails validation rather than silently granting completeness. No result timestamps or revision histories are changed.

Symptom coverage still comes from the original manifest, independently of laboratory coverage. For each feed the latest event known at `as_of` is used. `count` remains null unless coverage is complete; `observed_count` always reports visible evidence separately. Historical lab aggregation selects the latest revision available by that cutoff. Original historical symptom limitations remain: observation time is a proxy for availability because symptom ingestion/revision histories were not provided.

## Counting and chart semantics

Counts are distinct patients per metric and calendar day in Asia/Taipei. Repeated encounters do not multiply a patient's daily metric. Symptoms overlap; total symptomatic is their union. Symptoms use visit dates; laboratory-positive patients use specimen collection dates. Onset, specimen, result and availability dates remain separate source fields. Positive laboratory patients are not first infections or incident cases. Pending, negative, cancelled, indeterminate and untested states are not collapsed into negative evidence.

ILI retains the approved backend definition: acute respiratory illness, measured fever at least 38°C, current self cough and onset 0–10 calendar days before the same encounter. Missing criteria remain insufficient information; this operational prototype metric is not a validated case-detection algorithm.

These are counts, with no population denominator or conversion rate. Previous-day percent change uses the previous complete daily count as denominator; a zero baseline has no percentage. Comparisons are unavailable if either count is unavailable. Seven-day means require seven complete calendar days, include genuine zeros and use backend lookback before the visible range. No missing value is replaced by zero. Lines break at unavailable values; hollow disconnected lab markers identify raw observed evidence. Tables and persistent date readouts accompany charts. On narrow screens, charts scroll within their own containers while the page remains within the viewport.

## Request lifecycle and learning guide

```mermaid
flowchart TD
  A[SurveillanceDashboard: applied filters] --> B[api.js: getSurveillanceDashboard]
  B --> C[request helper: API URL, X-Request-ID, errors]
  C --> D[FastAPI surveillance router: validated query]
  D --> E[SurveillanceService: aggregate and distinct patient sets]
  E --> F[SurveillanceRepository: source records and coverage events]
  F --> G[Versioned synthetic JSON and supplemental manifest]
  E --> H[Summary, trends and symptom response schemas]
  H --> I[Snapshot, distribution and trend components]
```

1. `frontend/app/surveillance/page.jsx` provides metadata and the shared heading. `SurveillanceDashboard.jsx` keeps draft filters separate from applied filters. Applying the form changes the query once and retrieves the three endpoints together. Late responses from superseded requests are ignored.
2. `frontend/lib/api.js` exposes `getSurveillanceSummary`, `getSurveillanceTrends`, `getSurveillanceSymptoms` and `getSurveillanceDashboard`. `surveillanceQuery` encodes GET parameters; repeated symptom parameters are supported. A GET query is part of the URL, not a JSON request body. In-flight identical bundles are shared, including development double mounts. The existing request helper supplies `NEXT_PUBLIC_API_URL`, `X-Request-ID` and standard errors. Components do not call fetch.
3. `backend/routers/surveillance.py` functions `summary`, `trends` and `symptoms` accept `SurveillanceQuery` through FastAPI query validation and obtain the service through dependency injection. Example: `/api/surveillance/trends?start_date=2026-11-01&end_date=2026-11-30&symptom=fever&symptom=cough&rolling_window=7`. `selected_date`, `visit_type` and timezone-aware `as_of` are also available through the existing contract.
4. `SurveillanceService.resolve_query` supplies manifest defaults and validates dates. `aggregate` builds patient sets from qualifying encounter/symptom records and the latest visible laboratory revisions. `_coverage` chooses the independent feed state; `_value` retains observed evidence while gating complete counts. `summary`, `trends` and `symptoms` serialize their respective typed response schemas.
5. `SurveillanceRepository.load` reads and validates the original JSON population and supplemental coverage. `results_as_of` resolves laboratory revisions. `services/surveillance_coverage.py` validates and resolves the separate audit history.
6. `SymptomSnapshot` displays API counts and comparisons; `SymptomDistribution` sorts the API counts for bars. `SurveillanceTrend` maps API daily values or API rolling averages into SVG coordinates. `frontend/lib/surveillance.js` breaks paths at nulls. Sorting and geometry are presentation only: patient aggregation stays in the backend. Both trend components receive the same date cursor.
7. Practise with a single-day request for June 15, then June 13. Compare `count`, `observed_count` and coverage. Next request June 1 immediately before and after `2026-06-05T06:33:00+08:00` to observe a correction without changing collection date. Finally request a seven-day average around a partial-feed day and inspect why it remains null. Use the reconciliation JSON to trace synthetic IDs back to exact source records.

## Validation results

- Full backend pytest: **335 passed**, one dependency OpenTelemetry deprecation warning.
- Frontend `npm test`: **35 passed**.
- Production `npm run build`: passed, including static `/surveillance` export.
- Deterministic coverage `--check`: passed; the four states above are reproduced.
- Ten independent source scans reconciled patient sets to actual FastAPI TestClient responses. Summary, trends and symptoms requests returned HTTP 200. Reproduce with `cd backend` then `../.venv/bin/python -m scripts.reconcile_surveillance_coverage`.
- Twenty-five baseline files remain byte-identical, including the original five surveillance files, frozen extractor/lexicon/NLP/rules and research fixtures, practice files, and existing infection mock data. See preservation artifact. Existing frozen hash regression checks passed in the full suite.
- Real Chromium-family browser checks used a local production static export and real FastAPI service. Initial dashboard load produced exactly one request per endpoint. Loading, offline error with request ID, retry recovery, partial symptom evidence, unknown laboratory evidence, raw versus seven-day display, shared slider/date readouts and simulated touch pointer selection were exercised. Reduced-motion emulation returned true; default motion emulation was restored afterwards.
- Width measurements below used `document.documentElement.scrollWidth` against the actual viewport. Screenshots were inspected. Existing Virus Tracker, Germ Detective and Infection Map navigation destinations rendered their expected headings. This is a targeted browser smoke test, not exhaustive feature coverage or a physical-device certification.

| CSS viewport | Document width | Unexpected page overflow |
| --- | --- | --- |
| 320 | 320 | No |
| 375 | 375 | No |
| 390 | 390 | No |
| 430 | 430 | No |
| 768 | 768 | No |
| 1024 | 1024 | No |
| 1440 | 1440 | No |

The test build used a temporary shell `NEXT_PUBLIC_API_URL=http://127.0.0.1:8011` and temporary server CORS origins for port 3011; no environment file was changed. Configure the existing API URL for your normal development setup. Browser console contained a favicon 404 and stylesheet preload notices; deliberately offline requests generated expected network errors. No application hydration failure was observed.

### Concrete source checks

On 2026-11-30 the source sets and displayed API values agree: fever 1, cough 2, sore throat 0, runny nose 1, headache 0, fatigue 2, shortness of breath 0 and total symptomatic patients 3. Laboratory-positive patient counts are zero for all three pathogens under complete coverage. ILI is displayed from the service; its separate logic is covered by backend tests.

June 15 has a genuine zero with complete coverage. June 13 has unknown laboratory coverage: complete counts remain null even though observed records exist. November 20 has partial symptom coverage while the laboratory feed is complete; the UI reports symptom observations explicitly instead of converting them into complete totals. June 1's two historical cutoff cases retain the correction's revision evidence in the reconciliation artifact.

## Files added or changed in these phases

| Area | Files and purpose |
| --- | --- |
| Coverage data | `backend/data/surveillance_coverage/v1/{manifest,laboratory_feed}.json`: supplemental audit history |
| Coverage code | `backend/services/surveillance_coverage.py`, `backend/scripts/generate_surveillance_coverage.py`: validation, historical lookup and deterministic generation |
| Backend integration | `backend/schemas/surveillance.py`, `backend/repositories/surveillance_repository.py`, `backend/services/surveillance_service.py`, `backend/routers/surveillance.py`: supplemental types, loading, gating and endpoint documentation |
| Backend checks | `backend/tests/test_surveillance_coverage.py`, `backend/scripts/reconcile_surveillance_coverage.py`: regression tests and independent source reconciliation |
| Page | `frontend/app/surveillance/page.jsx`: route, metadata, heading and mascots |
| Components | `frontend/components/surveillance/{SurveillanceDashboard,SymptomSnapshot,SymptomDistribution,SurveillanceTrend}.jsx`: filtering, cards, bars and aligned trend panels |
| Frontend support | `frontend/lib/api.js`, `frontend/lib/surveillance.js`: existing request-helper integration and presentation utilities |
| Navigation/style | `frontend/data/siteData.js`, `frontend/css/{nav,tokens,surveillance}.css`: fourth route and shared-system styling |
| Frontend checks | `frontend/tests/surveillance.test.js`: gaps, zeros, averages, comparisons, query encoding, request sharing and errors |
| Review evidence | This document, two screenshots, `phase-3-reconciliation.json`, `phase-3-preservation.json` |

The workspace also contains earlier approved phase changes and pre-existing untracked files. This table describes the current phase's changes, not a claim that every item in `git status` was created in this phase.

## Limitations and review boundary

The feed process is simulated, not evidence of any hospital's operational completeness. Results are descriptive synthetic patient counts. All three pathogen series can overlap through co-infection. The dashboard does not add Sankey diagrams, cohort conversion, individual risk scores, predictive models or outbreak claims. Historical symptom ingestion cannot be reconstructed from records without availability/revision histories. The dashboard uses the dataset's fixed reporting timezone, not the real Melbourne hospital timezone. Large full-period charts are dense; date filtering and seven-day averages support closer inspection. Physical touch devices and screen-reader user testing were not available; accessible labels, keyboard controls and table alternatives are supplied. Complete-feed zero and missing-data behavior have regression coverage; the final zero-day browser attempt was not separately confirmed after navigation, so that check is supported by API/test evidence rather than claimed as a completed browser observation.

No further phase, commit or push is performed pending review.
