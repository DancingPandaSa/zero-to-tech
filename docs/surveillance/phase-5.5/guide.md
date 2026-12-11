# Phase 5.5 — The Research Lab

The Research Lab integrates the completed Phase 5.1–5.4 artifacts at `/research`. Its heading is “The Research Lab — Explore. Experiment. Understand.” It is an educational interface, not a validated clinical prediction, forecasting or outbreak early-warning system. Phase 6 has not started.

## What each section displays

| Section | Source | Selection and interpretation |
| --- | --- | --- |
| Data Explorer | Phase 5.1 daily measures, descriptive statistics and audit | 31 patient, symptom, test-volume and positivity series; daily complete values, strict seven-day means, supported weekday summaries, coverage and original denominators |
| Baseline Lab | Phase 5.2 analysis and comparison | All 60 existing symptom count/rate × 14/28/56-day × 2/3 SD configurations; observations, historical means, thresholds, exceedances and unavailable histories |
| Time Machine | Phase 5.3 prepared arrays, 10,440 lag records and reporting evidence | Symptom counts/rates, three pathogens, collection versus first-result availability dates, patient counts/test positivity/test volumes where defined, Pearson/Spearman, raw/smoothed/differenced mode and −14…+14 calendar lags |
| Anomaly Lab | Phase 5.4 frozen benchmark, traces and scores | All 22 scenarios and eight configurations; explicit development/held-out split, ground-truth intervals, algorithm signals/limits, point metrics, event metrics and calendar delays |

The five original navigation destinations remain available, including the new Research Lab alongside Virus Tracker, Germ Detective, Infection Map and Symptom Watch. The new flask researcher mascot uses the existing ink outlines, pastel tokens, gloves and rounded shapes. Research sections load independently; large traces and lag arrays are not embedded in the default HTML.

## Architecture

```mermaid
flowchart LR
    A[Versioned research JSON and frozen benchmark] --> B[Allowlisted repository and SHA-256 checks]
    B --> C[Research Lab selection service]
    C --> D[Read-only FastAPI router and typed envelope]
    D --> E[Shared API request helper and request ID]
    E --> F[On-demand React research section]
    F --> G[Responsive SVG, exact tables and provenance]
```

No statistical algorithms are rerun by an API request. There is no fitting, threshold tuning, benchmark regeneration or arbitrary file/code endpoint. React draws geometry and formats existing values; it does not calculate Z-scores, EWMA, CUSUM, correlations or detection scores. The delay histogram uses server-supplied display bins. Overlay normalization is explicitly a separate visual scale for each series; exact unscaled values are available in a table.

## Read-only API contract

All endpoints return `schema_version: research-lab-v1`, `request_id`, `metadata` and `data`. `LabResponse` types the versioned envelope and JSON payload; `LabQuery` validates identifiers, enum choices and bounds. Metadata includes phase, artifact/benchmark version, availability, definitions, limitations and relative artifact identifiers with SHA-256. It exposes no private absolute filesystem paths.

| GET path | Relevant query parameters | Data |
| --- | --- | --- |
| `/api/research/lab/catalog` | None required | Sections, explorer/symptom series IDs, all baseline configurations, lag-record count, benchmark scenarios and configurations |
| `/api/research/lab/explorer` | `series` | Source overview, coverage, dates, chosen descriptive series, daily source measures and supported weekday patterns |
| `/api/research/lab/baseline` | `series`, `window=14|28|56`, `multiplier=2|3` | Original points and exact matching comparison record |
| `/api/research/lab/time-machine` | `series`, `pathogen=COVID19|FLU_A|FLU_B`, `measure=positive_patients|test_positivity|definitive_items`, `date_basis=collection|availability`, `method=pearson|spearman`, `mode=raw|trailing7|difference1`, `lag=-14…14` | Original coefficients, complete lag curve, aligned display values, selected-lag heatmap and reporting-delay evidence |
| `/api/research/lab/anomaly` | `scenario_id`, `configuration_id` | Original observation scenario, labels, trace, evaluation and all eight score comparisons for the same scenario |

For availability dates, the signal is always explicitly observed first-finalized positive target-result messages; collection `measure` does not redefine that evidence. Unknown identifiers and unsupported query choices return the existing 422 error envelope. Missing or corrupt artifact files return the existing 503 envelope with a request ID. No endpoint accepts a filename or filesystem path. The older `/api/research/covidpred` API remains unchanged.

[Actual full response examples](api-examples.json) and [source-to-API reconciliation](reconciliation.json) were produced by `python -m scripts.reconcile_research_lab` from `backend/`. The script uses FastAPI TestClient, not a fabricated fixture response.

## Learning guide: one complete request

1. `ResearchLab.jsx` loads `catalog` through `useResearch`. Selecting Baseline Lab mounts only that section's component. The section keeps its selected series/window/multiplier and asks for a new resource when they change.
2. `useResearch.js` serializes the query, briefly debounces it and ignores a response after its effect has been cleaned up. This prevents old requests from replacing a newer selection. It displays loading, standard error and empty states via `ResearchState` and the existing `StatePanel`.
3. `getResearchLab` in `frontend/lib/api.js` encodes query parameters using the existing `surveillanceQuery` helper and calls the existing `request` helper. The request uses `NEXT_PUBLIC_API_URL`, generates `X-Request-ID` and reuses standard `ApiError` behavior. In-flight identical requests are shared.
4. Example URL: `/api/research/lab/baseline?series=symptom.fever.patients&window=28&multiplier=2`. A GET query is a set of URL name/value strings, not a request to change source files. `LabQuery` parses integer choices before checking their allowed values.
5. `routers/research_lab.py::research_lab` receives the validated section/query and request ID. It calls `services/research_lab_service.py::response`.
6. The service selects the original Phase 5.2 series/window and matching comparison record. `repositories/research_lab_repository.py::artifact` uses a fixed key-to-file mapping, verifies bytes against the existing output manifest and caches the parsed JSON. User-supplied `series` never becomes a filename.
7. The response contains the original count/rate values, denominators and nulls. `BaselineLab.jsx` maps the selected `thresholds[multiplier].upper` to a displayed line. `ResearchChart` only calculates pixel positions, breaks a line at null and provides a keyboard/touch point slider with exact-value tables.
8. `Provenance` exposes definitions and hashes so the chart can be traced back to the artifact. Research code remains offline; importing the production app does not import the analysis modules.

### Practice independently

Open Swagger UI and call the catalog, then copy one identifier into the baseline request. Compare the returned comparison with `docs/surveillance/phase-5.2/comparison.json`. Change window 14 to 28: supported dates and denominator change, not the definition of an exceedance. Try window 13 to inspect a 422 validation error and its request ID.

In Time Machine, compare lag 0 and +1. The first laboratory date changes from June 1 to June 2, not the next available row. Switch to availability dates and read the observed-only notice. In Anomaly Lab select held-out zero variance plus `ewma_w28_l02`: the event ratio is `0 / 0 · N/A` and all 180 days are unavailable. This is different from zero false negatives proving a good detector. Switch to development and verify the split label and seed change.

Use the browser keyboard to reach section buttons, native selects, point sliders and expandable tables. On narrow screens, wide tables scroll within their own region. No animations are added by this page; reduced-motion users get the same controls and values.

## Statistical integrity and limitations

- Null/partial/missing/unknown values remain unavailable; true complete-data zeros remain zero. `N/A` is displayed for an undefined ratio. Observed notification zeros are explicitly no visible evidence, not complete zero patients.
- Positive k means symptom date t precedes lab date t+k. Collection-date values use retrospective source-snapshot revisions; first notifications preserve their original event definitions. Historical symptom ingestion/revision availability remains unverified.
- Every lag retains its valid-pair count. No preferred lag, threshold or clinical detector is selected. Correlation is not forecasting accuracy or causation.
- Controlled benchmark metrics apply only to its frozen arithmetic labels. Development/evaluation use distinct random seeds except the explicitly deterministic zero-variance edge fixture. These scores do not estimate clinical performance.
- The app does not recalculate research after source changes. Deploy the matching versioned artifact bundle and restart the API process after an intentional bundle replacement; the repository cache is process-local. Integrity errors are surfaced rather than silently repaired.
- Static export needs hosting that maps `/research` to its exported HTML, just like the existing pages. A plain Python static server can be reviewed at `/research.html`. The production frontend's API URL is supplied at build time. No configuration files or dependencies were changed for the local verification build.

## Phase 1–5 project summary

| Milestone | Result and boundary |
| --- | --- |
| Phase 1 | Separate synthetic encounters, symptoms and revisioned laboratory results, explicit IDs/date semantics and data validation |
| Phase 2 / 2.1 | Coverage-aware read-only aggregation; independent symptom/lab feed completeness, observed evidence and historical `as_of` behavior |
| Phase 3 / 3.1 | Symptom Watch dashboard, linked filters and refined trend navigation; unavailable values remain gaps |
| Phase 4.1 / 4.2 | Explicit linked index-encounter cohorts and symptom-to-laboratory outcome visualizations, preserving follow-up and denominator definitions |
| Phase 5.1 | Descriptive audit, supported rates/counts, source reconciliation, reporting delays and limitations |
| Phase 5.2 | Prespecified rolling baseline and threshold research; 60 configurations, no clinically preferred threshold |
| Phase 5.3 | Complete −14…+14 lag research; 10,440 records with pair counts, no predictive claim |
| Phase 5.4 | Independent frozen controlled anomaly benchmark; 22 scenarios/eight configurations, not clinical accuracy evidence |
| Phase 5.5 | Dedicated read-only interactive Research Lab integrating those exact outputs; no new statistical models |

Phase 5 is integrated as an educational research portfolio. Stop for review; Phase 6 has not begun.
