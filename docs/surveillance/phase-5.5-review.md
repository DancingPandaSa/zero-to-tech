# Phase 5.5 review — Interactive Surveillance Research Lab

Phase 5.5 integrates the completed research into a separate `/research` route and Research Lab navigation item. The existing Rubber Hose/RicoUI cream background, ink outlines, offset shadows, rounded cards and typography are preserved. The new flask researcher is an original SVG mascot built with existing design tokens. The interface is English-only.

No statistical models, thresholds, scenarios or findings were added. Phase 6 has not started. No dependencies were installed and no commit or push was performed by this task.

## Deliverables

- [Page overview, architecture diagram, API contract, beginner learning guide and Phase 1–5 summary](phase-5.5/guide.md)
- [Actual API response examples](phase-5.5/api-examples.json)
- [Source-to-API-to-chart reconciliation](phase-5.5/reconciliation.json)
- [Verification record](phase-5.5-verification.json)
- [Desktop overview](phase-5.5/screenshots/desktop-explorer.jpg), [desktop chart](phase-5.5/screenshots/desktop-explorer-chart.jpg), [desktop baseline](phase-5.5/screenshots/desktop-baseline.jpg)
- [Tablet 768px](phase-5.5/screenshots/tablet-768.png)
- [Mobile 375px overview](phase-5.5/screenshots/mobile-375-overview.png), [mobile unavailable result](phase-5.5/screenshots/mobile-375-unavailable.png), [mobile 320px chart](phase-5.5/screenshots/mobile-320-chart.png)

Tablet/mobile captures are clean device-viewport screenshots at 2× device pixel ratio. Desktop captures include browser chrome. Native screenshot bytes were saved without image manipulation; JPEG captures have matching `.jpg` extensions.

## Integrated sections

Data Explorer exposes the 31 existing series and their original units, daily values, strict seven-day averages, coverage, symptom distributions, source denominators and supported weekday summaries. Baseline Lab exposes all 60 experimental configurations with exact historical points and comparison denominators. Time Machine exposes all 10,440 existing lag records, separates collection dates from observed-only notification dates and retains valid-pair counts. Anomaly Lab exposes all 22 frozen scenarios and eight configurations, with split labels, ground-truth intervals, detector traces and every available ratio numerator/denominator.

The limitation notice remains present in every section. Null is `N/A`, not zero. Original statistical algorithms stay offline; the service selects precomputed results and React only draws/formats them. Exact table alternatives accompany charts. Definitions and SHA-256 provenance are expandable in every section. Sections are dynamically loaded and detailed data is requested only when selected.

## Concrete reconciliations

| Case | Source / API / visible UI agreement |
| --- | --- |
| Data Explorer | 600 synthetic patients, 900 encounters, 1,706 logical lab items; first fever daily value 2; mean supported fever patients 1.3352/day, n=179 |
| 28-day fever baseline, +2 SD | 5 exceedances / 62 evaluable days; 121 unavailable; visible proportion 8.1% |
| Fever/COVID-19 collection date, raw lag +1 | Pearson −0.02011556764590088, n=161; visible −0.0201; first lab date June 2 paired with symptom June 1 |
| Same symptom/target, availability date lag +1 | Observed notification evidence only: Pearson 0.1247, n=178; no complete daily patient-total claim |
| Held-out zero variance / EWMA .2 | All 180 days unavailable; 0 true negatives; precision/recall/FPR/event rate display `0 / 0 · N/A` |

The API census test checks every explorer series, all 60 baseline configurations, all 10,440 lag records and all 176 scenario/configuration results against their artifacts. It also checks selected-lag heatmaps, date alignment and source traces. The reconciliation script writes full actual responses with fixed request IDs for review.

## Modified files and purposes

These paths describe the complete Phase 5.5 integration, including files already present in the working tree from the earlier part of this task. Unrelated changes were left intact.

| Path | Purpose |
| --- | --- |
| backend/main.py | Register the new router alongside the existing routers |
| backend/repositories/research_lab_repository.py | Allowlisted artifact loading, SHA-256 checks and process-local read cache |
| backend/schemas/research_lab.py | Typed query bounds/choices and versioned response metadata/JSON envelope |
| backend/services/research_lab_service.py | Original-result selection, display alignment, provenance and standard errors |
| backend/routers/research_lab.py | Read-only `/api/research/lab/{section}` API |
| backend/tests/test_research_lab_api.py | Complete source/API census, null semantics, selection validation, integrity errors and heatmap checks |
| backend/scripts/reconcile_research_lab.py | Reproducible actual API examples and chart-source evidence |
| frontend/app/research/page.jsx | Dedicated route, page metadata, hero and mascot |
| frontend/components/research/ResearchLab.jsx | Four independent on-demand sections and persistent limitation notice |
| frontend/components/research/ResearchMascot.jsx | New laboratory-themed SVG character |
| frontend/components/research/useResearch.js | Debounced section loading and stale-response protection |
| frontend/components/research/Shared.jsx | Accessible controls, cards, state panels, provenance, charts/tooltips and table alternatives |
| frontend/components/research/DataExplorer.jsx | Phase 5.1 UI |
| frontend/components/research/BaselineLab.jsx | Phase 5.2 UI |
| frontend/components/research/TimeMachine.jsx | Phase 5.3 UI |
| frontend/components/research/AnomalyLab.jsx | Phase 5.4 UI |
| frontend/lib/api.js | Shared configured Research Lab request client and in-flight deduplication |
| frontend/lib/research-lab.js | Presentation-only number/fraction formatting and null-preserving SVG paths |
| frontend/data/siteData.js | Add Research Lab without removing existing destinations |
| frontend/css/nav.css | Active Research Lab navigation color |
| frontend/css/research-lab.css | Responsive layouts using existing design tokens |
| frontend/tests/research-lab.test.js | Unavailable/zero formatting, fractions, paths, navigation, API client and scope guards |
| docs/surveillance/phase-5.5/ | Guide, API examples, reconciliation and screenshots |
| docs/surveillance/phase-5.5-review.md | Completion review and modified-file summary |
| docs/surveillance/phase-5.5-verification.json | Executed verification and preservation results |

No previous research artifacts, source datasets, coverage metadata, frozen extractor, practice files, production API contracts or existing page components were edited by the integration. Only the app router registration, shared API client and navigation were extended. `next.config.mjs` remains unchanged.

## Verification

- Full backend suite: 449 passed, with one existing OpenTelemetry deprecation warning.
- Frontend suite: 47 passed.
- Production static export: passed with `/research` and all existing pages generated. Verification used an explicit build-time local `NEXT_PUBLIC_API_URL`; no environment or Next configuration files were changed.
- Source/API reconciliation script: passed. Existing error envelopes and request-ID handling remain in use.
- Native browser checks: Data Explorer, 28-day baseline filter, lag +1 update, availability-date observed-only switch, held-out zero-variance null metrics and point-slider accessibility updates.
- Responsive review: desktop browser, 768px tablet, 375px mobile and 320px mobile. A narrow chart date-label overlap was corrected by showing only first/last dates below 400px; the rebuilt 320px chart was checked and captured. Wide tables remain inside local scroll regions. No visual page overflow was observed in the reviewed states.
- Existing navigation: Virus Tracker and Germ Detective opened; Infection Map's existing placeholder remained intact; Symptom Watch loaded its filters and independent coverage; Research Lab navigation returned to the new page.
- No exhaustive screen-reader audit, physical-device test or every-filter-at-every-width combination is claimed. Browser emulation and exact API/source census provide different kinds of evidence.

## Preservation and known limitations

The protection comparison uses the Phase 5.5 start hashes in the session baseline. Four existing shared integration files are authorized changes (`backend/main.py`, frontend API client, navigation data and navigation CSS). Two practice files changed outside this task while it was in progress; the task did not write them, and their current contents were left intact. The verification record distinguishes those from protected dataset/research/frozen-code checks rather than claiming every working-tree file is unchanged.

The repository cache assumes an immutable versioned artifact bundle during a process lifetime; restart after intentionally replacing a bundle. API data uses a typed metadata envelope and versioned JSON payload rather than re-declaring every historical artifact field. Static hosting must support exported page routes, as for the existing pages, and the existing build-time API URL must be configured. No additional models, interactive parameter tuning or illustrative simulations were added.

The Infection Map remains the pre-existing placeholder; this integration does not claim to complete it. The original surveillance data still cannot establish clinical forecasting or early-warning capability. Controlled benchmark precision/recall remain synthetic algorithm-verification results only. Stop after Phase 5.5 for review.
