# Phase 4.2 — Cohort Outcome Visualization

Completed for review on 2026-12-06. “Follow the Clues!” is integrated below the existing two trend charts on `/surveillance`; no navigation page was added. The Phase 4.1 cohort definitions and API contract remain unchanged. Phase 5 has not started. No dependencies were installed and no commit or push was performed.

## Review artifacts

- [Final desktop section, 1440px viewport](symptom-watch-phase-4.2-desktop-final.png)
- [Final mobile section, 320px viewport](symptom-watch-phase-4.2-mobile-final.png)
- [Seven fresh API responses with independently reconciled source evidence](phase-4.2-api-examples.json)
- [API-to-card/bar/table/Sankey reconciliation](phase-4.2-chart-reconciliation.json)
- [Browser check record](phase-4.2-browser-checks.json)
- [Protected-file preservation](phase-4.2-preservation.json)

The screenshots capture the new section in the actual production export, backed by FastAPI. Desktop shows the Sankey; mobile shows the default bar view. Both final images were inspected. Files without `-final` are intermediate captures before helper-text compaction and the collapsed bar-mode color key.

## Filters and counting semantics

The applied page date range and visit type select the cohort's **index visits**. The selected daily snapshot and the Phase 3.1 trend navigator do not alter cohort selection. The new section has its own symptom/syndrome and historical `as_of` controls. The cutoff requires an explicit timezone and defaults to the page's dataset snapshot. Applied filters are displayed from the actual API response, separately from the editable draft.

The follow-up parameter remains fixed at the backend-supported experimental seven days. Specimens are eligible in `[index visit, index visit + 168 elapsed hours)`, which can extend beyond the cohort selection end date. This is not a clinical standard. The frontend does not calculate window boundaries, choose index encounters, deduplicate patients, join records or classify outcomes.

The seven compact summary cards show **observed patients**, explicitly labelled, alongside the separate complete `count`. Null complete counts display `N/A`. They are not replaced by observed values under a complete-count label. All-positive COVID-19 uses `pathogen_positive_patients`, not the stricter COVID-19-only category. No miniature charts appear in the cards.

Whole-cohort outcome fractions retain **all observed index patients** in the denominator, including unavailable and excluded patients. A separate expandable comparison shows each pathogen's observed whole-cohort positive proportion and observed finalized-tested-patient positivity, using the API-provided numerator, denominator and value for each. Every displayed percentage includes its numerator and denominator. Counts and proportions describe synthetic linked records, not individual disease probabilities.

Untested ascertainment remains **Not established**. The category is retained in the bars, legend and outcome table, but it has no numeric bar fill. No invisible testing or confirmed zero untested patients is inferred from missing records. Known zero-count categories such as zero linkage exclusions can still display genuine zero observations.

## Visualization design and integrity

Two accessible buttons select **Sankey Diagram** or **Horizontal Bar Chart**. A newly loaded mobile cohort defaults to bars; both modes remain available. Diagram nodes, links, categories, labels and counts come from the API. COVID-19 is green, influenza A orange, influenza B darker orange, and other outcomes use the existing neutral token.

`validateCohortFlows` verifies node identities, directed layer relationships, inflow/outflow conservation, follow-up partitions, outcome agreement and fraction arithmetic before the response is displayed. An inconsistent response produces an error with its request ID; the frontend does not repair counts, move patients or redistribute flows.

`layoutCohortSankey` applies **one shared pixels-per-patient scale** to every node height and ribbon thickness. There is no minimum visible patient width. Vertical gaps separate labels without adding patient area. Each ribbon occupies an exact consecutive slot in its source and target nodes. Zero-valued nodes and links have no visible flow area; all outcome categories remain in the legend and table. Nodes and ribbons support focus, Enter/Space, pointer inspection and click/tap inspection. Compact readouts provide exact counts and, for outcome selections, the backend's whole-cohort fraction.

Bars use the backend's whole-cohort `value` as their proportional extent, retaining category order. Exact counts and labelled fractions accompany every row. The outcome table uses those same API rows, and a separate flow table lists the backend's source/target/link counts. Neither table derives a new patient statistic.

The wide Sankey scrolls inside its own container on narrow screens; the page itself remains within the viewport. Bars fit the screen. Legends are keyboard-accessible inspection controls; selecting a category does not hide or merge flows. The duplicate color key is collapsed in bar mode. Existing design tokens, cream surfaces, ink outlines, offset shadows, buttons, StatePanel mascots and AnimatedNumber are reused. Animations reuse AnimatedNumber and its existing reduced-motion behavior; the diagram adds no custom animation.

## Concrete source and chart reconciliation

The default full observed cohort matches the unchanged backend:

| Display | Observed patients | Complete count |
| --- | ---: | --- |
| Total cohort | 529 | N/A |
| Mature / assessable | 192 | N/A |
| Incomplete follow-up | 337 | N/A |
| All COVID-19-positive | 65 | N/A |
| Influenza A-positive | 66 | N/A |
| Influenza B-positive | 61 | N/A |
| Unknown/unavailable outcomes | 384 | N/A |

Complete counts are unavailable because the full index scope includes deliberate incomplete symptom-feed dates. The displayed observations remain valid evidence from that observed cohort.

The Sankey root outflow is `192 + 337 = 529`. The assessable stage has 47 unknown outcomes, and incomplete follow-up contributes 337 more; the API's shared unknown outcome node therefore has inflow 384. The frontend retains both original links and that original terminal node. It does not create or merge categories.

COVID-19-only is 12 observed patients, with whole-cohort proportion `12/529` (displayed 2.3%). All COVID-19-positive evidence is 65, with an observed whole-cohort proportion `65/529` (12.3%). Its observed finalized-tested positivity is `65/268` (24.3%). Influenza A's finalized-tested denominator is 267 and influenza B's is 274. These quantities stay separately labelled.

The fresh API examples were checked with the independent raw-JSON reference scanner from `backend/scripts/reconcile_surveillance_outcomes.py`; production aggregation helpers were not used to generate expected source counts. They retain synthetic source patient IDs and representative index encounters, qualifying symptoms, result revisions and coverage events. For example, `SYN-SW-P0001` / `SYN-SW-E0001` includes logical result `SYN-SW-R00001` and its positive V2 correction. In the June 1 inpatient fever cohort, observed COVID-19 positives change from 0 at `2026-06-05T06:32:59+08:00` to 1 at `2026-06-05T06:33:00+08:00`. The browser reproduces this change, while complete positivity remains N/A and exclusive follow-up remains unknown.

`frontend/scripts/reconcile-cohort-outcomes.mjs` reads the fresh source-verified examples, checks card metrics, exact bar/table labels, every positive node height and ribbon thickness, and writes the chart reconciliation artifact. Reproduce its presentation checks from `frontend/`:

```sh
node scripts/reconcile-cohort-outcomes.mjs
```

The artifact is a review snapshot, not a runtime data source. The UI always calls the actual outcomes API. Fresh HTTP example requests include:

```text
GET /api/surveillance/outcomes?selection=total_symptomatic
GET /api/surveillance/outcomes?selection=total_symptomatic&start_date=2026-06-01&end_date=2026-06-01
GET /api/surveillance/outcomes?selection=fever&start_date=2026-06-15&end_date=2026-06-15
GET /api/surveillance/outcomes?selection=cough&start_date=2026-07-12&end_date=2026-07-12
```

Historical ISO timestamps must be URL encoded when placed in a URL; the shared client does this automatically.

## Verification results

| Check | Result |
| --- | --- |
| Full backend pytest | **385 passed**; one existing dependency OpenTelemetry deprecation warning |
| Frontend `npm test` | **43 passed**, including six new cohort-presentation/client tests |
| Production `npm run build` | Passed; existing routes and `/surveillance` exported |
| Fresh raw-source/API reconciliations | **7 passed** |
| API/card/bar/table/Sankey reconciliations | **7 passed** |
| Original dataset regeneration `--check` | Passed, no source writes |
| Supplemental coverage regeneration `--check` | Passed, original four coverage states retained |
| Frozen v4 manifest hashes | Passed |
| Phase-start protected-file hashes | **62 unchanged**, including backend data/code, coverage, practice files, Phase 3.1 trend component and styles |
| `git diff --check` | Passed |

New frontend tests cover a single exact patient scale, unchanged API point data, nonconserved/corrupt responses, fraction mismatches, null versus genuine zero, unavailable untested values, all-positive versus exclusive-only metrics, semantic query whitelisting, historical offsets, request sharing and standard API/network errors. Existing backend tests cover the approved cohort rules; no backend implementation files changed in this phase.

Browser checks used native Brave/Chromium, the production export and the actual local API:

- Initial load produced four surveillance GET resources: summary, trends, symptoms and outcomes, one each. CORS preflights and later diagnostic fetches are separate network activity.
- Rendered card observations matched `529, 192, 337, 65, 66, 61, 384`; complete counts displayed N/A.
- Rendered node heights matched the patient scale, and every rendered ribbon's source/target/value matched an actual API link.
- Bar labels matched the outcome table, including unavailable untested values. The browser showed distinct finalized-tested denominators `65/268`, `66/267`, `61/274`.
- Page date and visit filters changed the cohort correctly. Changing only the selected daily snapshot added **zero** cohort requests.
- A genuine empty June 15 cohort displayed “No qualifying cohort patients.” Missing index coverage on July 12 displayed “No observed cohort patients” and explained that this does not establish an empty population.
- Historical correction, invalid future cutoff with request ID, offline cohort error, retry recovery and preservation of both visible trend charts were exercised.
- Keyboard handler inspection and simulated pointer/click touch inspection updated exact-count readouts. Accessible labels were exposed in the browser accessibility tree.
- Virus Tracker, Germ Detective and Infection Map navigation rendered their expected headings. This is a targeted smoke check, not exhaustive testing of every existing feature.

| CSS viewport | Document width | Unexpected page overflow |
| --- | --- | --- |
| 320 | 320 | No |
| 375 | 375 | No |
| 390 | 390 | No |
| 430 | 430 | No |
| 768 | 768 | No |
| 1024 | 1024 | No |
| 1440 | 1440 | No |

The local test build used a temporary shell `NEXT_PUBLIC_API_URL=http://127.0.0.1:8011` and temporary server CORS origins for port 3011. No environment file was changed. Normal builds still use the existing environment configuration. Offline emulation was restored to no throttling and the viewport restored to desktop. Expected 422/offline diagnostic errors were generated during error-state checks. Existing static-export resource/preload notices are unrelated to cohort calculations.

## Learning guide: backend to frontend

```mermaid
flowchart TD
    A[Applied page dates and visit type] --> B[CohortOutcomes: symptom/syndrome and historical cutoff]
    B --> C[cohortQuery and surveillanceQuery]
    C --> D[api.js getSurveillanceOutcomes / shared request helper]
    D --> E[FastAPI router outcomes / OutcomesQuery]
    E --> F[get_surveillance_outcomes_service]
    F --> G[SurveillanceOutcomesService: select_indices / inspect / classify_testing]
    G --> H[SurveillanceRepository: source files / latest visible revisions / coverage]
    G --> I[OutcomesResponse: metrics, fractions, nodes and links]
    I --> J[validateCohortFlows]
    J --> K[CohortSummary / CohortVisualization / CohortOutcomeTable]
    K --> L[layoutCohortSankey: presentation geometry only]
```

1. **Page integration:** `frontend/components/surveillance/SurveillanceDashboard.jsx` passes the applied API-resolved scope to `CohortOutcomes` immediately below both trend components. The new component remains mounted while the daily bundle reloads, so its cohort selection is retained. A temporary null scope hides the section without forcing a duplicate request for an unchanged cohort query.
2. **Filters become a GET query:** `CohortOutcomes.jsx` separates draft controls from applied filters. `frontend/lib/cohort-outcomes.js::cohortQuery` whitelists only dates, visit type, selection, as_of and fixed follow_up_days. It deliberately omits selected_date and rolling_window because their semantics belong to the daily dashboard. `surveillanceQuery` encodes values, including timezone offsets.
3. **Request handling:** `frontend/lib/api.js::getSurveillanceOutcomes` shares identical in-flight requests and uses `surveillanceRequest` and the existing `request` helper. That helper reads `NEXT_PUBLIC_API_URL`, sends `X-Request-ID`, parses JSON and standardizes errors. Page components never call fetch directly. Superseded results cannot overwrite the current query's display.
4. **FastAPI validation:** `backend/routers/surveillance.py::outcomes` receives `OutcomesQuery` as URL query parameters. The schema validates selection, aware timestamps and the fixed follow-up duration. The existing dependency provides a separate cohort service with the already validated repository.
5. **Patient-level backend analysis:** `SurveillanceOutcomesService.select_indices` selects one earliest qualifying encounter per patient. `inspect` uses explicit patient/encounter keys and latest available laboratory revisions, applies the 168-hour collection interval and existing collection-feed audits, and keeps unavailable/excluded patients in accounting. `classify_testing` supplies the approved exclusive outcome. All of this remains in Python; the frontend never repeats those rules.
6. **API response:** `SurveillanceOutcomesService.outcomes` produces counts, observed evidence, fractions and Sankey nodes/links, checking conservation before returning `OutcomesResponse`. The original Phase 4.1 definitions remain the authority; see [the definition contract](phase-4.1-definitions.md) and [backend learning guide](phase-4.1.md).
7. **Rendering:** `validateCohortFlows` checks the response without changing it. `CohortSummary` displays observed counts alongside complete availability. `CohortVisualization` selects a display mode and retains an inspection readout. `CohortSankey` renders the geometry from `layoutCohortSankey`; its only arithmetic converts supplied patient counts to pixel positions. Bars display supplied proportions; `fractionText` converts API fractions to percentage text and prints their original numerators/denominators. `CohortOutcomeTable` exposes the same original categories and links.
8. **Errors and empty states:** `StatePanel` supplies the existing mascot/error styling. Error request IDs come from the shared API error object. Zero observed evidence under missing index coverage uses different copy from a genuine complete-feed zero. Untested remains unavailable in every mode.
9. **Practise:** Apply a one-day June 1 cohort, compare it with June 15 and July 12, then reproduce the two historical correction timestamps above using Fever and Inpatient. Switch between bars and Sankey and compare the same row in the table. Inspect a request in the browser Network panel and follow its query values into the router and service. Run the chart reconciliation script and trace one synthetic patient through `phase-4.2-api-examples.json` to its explicit source encounter and result revisions. No source edits or frozen-rule changes are needed.

## Modified-file summary

| File | Purpose |
| --- | --- |
| `frontend/components/surveillance/SurveillanceDashboard.jsx` | Import and place the new section below the existing trends |
| `frontend/components/surveillance/CohortOutcomes.jsx` | Scope reuse, cohort filter controls, API lifecycle and state panels |
| `frontend/components/surveillance/CohortSummary.jsx` | Seven compact observed/complete metrics and denominator comparison |
| `frontend/components/surveillance/CohortVisualization.jsx` | Mode controls, bars, compact inspection readout and category legend |
| `frontend/components/surveillance/CohortSankey.jsx` | Native SVG diagram and keyboard/pointer inspection |
| `frontend/components/surveillance/CohortOutcomeTable.jsx` | Outcome and link table alternatives |
| `frontend/lib/api.js` | Add the outcomes client using the existing helper and in-flight sharing |
| `frontend/lib/cohort-outcomes.js` | Query projection, formatting, color mapping, arithmetic validation and layout |
| `frontend/css/cohort-outcomes.css` | Scoped existing-system styles and responsive behavior |
| `frontend/tests/cohort-outcomes.test.js` | New presentation/client regression coverage |
| `frontend/scripts/reconcile-cohort-outcomes.mjs` | API-to-chart review evidence |
| `docs/surveillance/phase-4.2*.json` | Fresh API, chart, browser and preservation evidence |
| `docs/surveillance/phase-4.2.md` | This review and learning guide |
| `docs/surveillance/symptom-watch-phase-4.2-*.png` | Final and intermediate screenshot captures |

The workspace also contains earlier approved uncommitted changes and user practice work. The full `git status` must not be treated as this phase's modified-file list.

## Known limitations and stopping point

The data remains synthetic and descriptive. It cannot establish confirmed untested patients, complete hospital-population outcomes, causal symptom relationships or individual probabilities. Historical symptom ingestion/revision history remains unavailable. Follow-up coverage is deliberately conservative; many full-period outcomes remain unknown.

The diagram targets the existing three-layer backend contract. It retains very thin low-count flows rather than inflating them; legend buttons, bars and tables provide easier inspection. On mobile the full diagram requires internal horizontal panning. Browser viewports and synthetic touch/key events were tested; physical devices and a complete screen-reader user audit were not available. No claim of medical prediction or accessibility certification is made.

Stop here for review. Do not begin Phase 5 automatically.
