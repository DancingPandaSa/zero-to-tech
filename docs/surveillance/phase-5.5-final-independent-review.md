# Phase 5.5 — Final Engineering and Research Review

Review date: December 7, 2026 (Asia/Taipei).

## Executive Summary

**Decision: conditional readiness for further engineering planning; no unconditional Phase 6 sign-off.** The educational research foundation is reproducible, the existing statistical results are preserved, and the reported **449 backend tests, 47 frontend tests and production build all pass again**. However, this review identified **six Medium and three Low findings**. Resolve or explicitly accept them before treating Phase 5.5 as fully signed off. No Critical or High finding was identified within the reviewed scope; this is not an assurance that none exists elsewhere.

The most important confirmed defect is incorrect feed coverage attached to visit-count rows. A separate temporary-copy probe demonstrated that cached response data can be accompanied by a hash of different on-disk bytes. Chart empty-state and legend/marker edge cases also need attention. These defects do not show that the frozen research statistics were changed; they affect presentation, provenance and resilience around those statistics.

This was a fresh review pass by the current assistant, including source inspection, read-only API probes, screenshot inspection, mathematical contrast calculations, fresh regressions and artifact reproduction. It is not certification by an independent external institution, a new independent study, or a clinical validation. Findings based only on source analysis are distinguished below from executed reproductions.

**Scope restriction honored:** no source code, tests, configurations, datasets, frozen components or existing reports were edited during this review. No dependencies were installed, no commit/push occurred and Phase 6 was not started. Only this new report and its companion evidence JSON were written. Test/build commands produced their normal ignored caches and build output. Pre-existing working-tree changes were preserved.

### Findings at a glance

| ID | Severity | Finding | Evidence type |
| --- | --- | --- | --- |
| R1 | Medium | Visit-count source rows receive laboratory-feed coverage | Executed API/source comparison |
| R2 | Medium | Cached data and freshly read provenance hashes can describe different bytes | Executed temporary-copy probe |
| R3 | Medium | Empty chart fallback leaves ResizeObserver observing a null host | Source control-flow analysis |
| R4 | Medium | Hiding a series does not hide its detection markers or keep their scale valid | Source analysis and exact coordinate calculation |
| R5 | Medium | Shared catalog failure prevents access to otherwise available sections | Executed failure-isolation probe |
| R6 | Medium | Influenza A chart line has insufficient contrast against the surface | Token-based contrast calculation |
| R7 | Low | Existing frontend tests do not mount research components or cover their effect/legend edge cases | Test inspection |
| R8 | Low | Response payloads and method metadata provide limited contract protection | Schema/service inspection |
| R9 | Low | Full-period daily chart remains difficult to interpret at 320px | Screenshot inspection |

## Architecture Assessment

The general structure is appropriate for this portfolio project:

- `backend/routers/research_lab.py` receives validated selections and delegates. The existing `/api/research/covidpred` route remains separate.
- `backend/repositories/research_lab_repository.py` restricts reads to fixed artifact mappings and verifies hashes on cache misses. User-provided identifiers do not become filenames; there is no dynamic-code or arbitrary-filesystem endpoint.
- `backend/services/research_lab_service.py` selects existing results, aligns dates for presentation and supplies metadata. It does not fit models or rerun the research experiments.
- `frontend/lib/api.js` reuses the configured request helper, standard errors, request IDs and in-flight deduplication.
- `ResearchLab.jsx` dynamically loads four bounded section components. `useResearch.js` separates fetching and stale-response suppression; `Shared.jsx` centralizes presentation controls, chart paths and table alternatives.
- Statistical generation, algorithms, labels and scoring remain in offline research modules. The existing production-isolation regression passes.

This demonstrates useful single-responsibility boundaries and avoids needless plugin/class hierarchies. There is no giant page component. File line counts alone are misleading, however: section files compress substantial JSX and state declarations onto long lines. Small formatting/refactoring changes could improve readability later without changing behavior. Repeated query/series/parameter conventions across Python and JavaScript are a modest drift risk.

SOLID is not a binary certification. The service's direct dependency on a concrete repository module is proportionate here and can be replaced in tests, but the shared catalog introduces failure coupling (R5). The generic response payload limits interface guarantees (R8). No inheritance hierarchy required a meaningful Liskov-substitution assessment. No new abstraction is recommended merely to satisfy an acronym.

### R5 — Medium: catalog couples availability of independent sections

**Locations:** [service catalog](../../backend/services/research_lab_service.py:26), [page gate](../../frontend/components/research/ResearchLab.jsx:14).

**Evidence:** `_catalog()` loads descriptive statistics, baseline analysis, the frozen benchmark, baseline comparisons and the lag result set. The entire selected section sits inside the catalog `ResearchState`. In a process-local mock where `repository.benchmark()` raises `ValueError`, catalog returns the standard 503 while a direct Explorer request still returns 600 patients. No source file was altered for this probe. Consequently the UI cannot reach that usable Explorer response through its failed shared catalog gate.

**Impact:** a missing benchmark or lag artifact can disable all four Research Lab sections even when other phases are intact. Existing non-research application routes remain independently registered; this is coupling within the Lab, not evidence that every application page fails.

**Recommended action:** with approval, allow independently available section metadata/results to load and expose per-section availability. Avoid loading full experiment payloads just to construct menu choices. Test a missing phase artifact while another section remains usable.

### R8 — Low: response contract and method metadata are too general

**Locations:** [query/response schema](../../backend/schemas/research_lab.py:8), [JSON payload](../../backend/schemas/research_lab.py:42), [generic definitions](../../backend/services/research_lab_service.py:10), [metadata version](../../backend/services/research_lab_service.py:116).

**Evidence:** the envelope and query choices are typed, but `data` is `dict[str, JsonValue]`; it does not validate fields such as `trace`, `points`, `comparison` or their shapes. One query model accepts parameters irrelevant to some sections. All sections receive the same short definition list, rather than detailed EWMA/CUSUM calibration/reset definitions. The general surveillance version label is an integration alias rather than the source dataset ID or a bundle content version. Detailed research definitions exist in the reports, and selected parameters are returned; they are not entirely absent.

**Impact:** future artifact-shape drift can yield a successful JSON response followed by a React error. API users must consult external documentation for full section semantics and exact bundle identity.

**Recommended action:** incrementally type the stable section payloads, document irrelevant parameter handling, and link section-specific method definitions and actual dataset/bundle identifiers. Do not duplicate every historical research schema or introduce a new framework unnecessarily.

## Data Integrity Assessment

The values in the frozen artifacts remain intact. Direct SHA-256 comparisons passed for original encounter/symptom/laboratory files, supplemental coverage events, the frozen benchmark inputs and algorithm sources, and all declared Phase 5.1–5.4 output files. The four research `--check` commands reproduced their existing artifacts without writing. All seven frozen v4 module hashes match the freeze manifest.

The existing API census regression covers 31 explorer series, 60 baseline configurations, all 10,440 lag records and 176 benchmark scenario/configuration results. It verifies original points, coefficients and traces. It does **not** establish that every extra presentation field is correct: R1 is a concrete counterexample that still passes that suite.

Positive integrity observations:

- Symptom counts use visit dates and distinct patients; symptom rates retain the definitely evaluated-patient denominator. Summing overlapping symptoms is not presented as a unique population total.
- Laboratory collection-date positive patients differ from target-result-item positivity and testing volumes. Later revisions are retained in source/reconciliation evidence.
- Missing, partial and unknown complete values remain null; the frontend formatter distinguishes null from numeric zero. Zero-denominator ratios display `N/A`.
- Positive lag pairs symptom date t with lab date t+k using actual calendar arithmetic. Negative lags retain their documented direction and out-of-range dates remain unavailable.
- Notification comparisons are explicitly observed first-finalized message evidence, not complete report-date patient totals.
- Benchmark point metrics exclude unavailable decisions. Event metrics retain evaluable-event denominators, unavailable events and inclusive event date boundaries. Undefined delay is null, not zero.
- React does not recompute correlations, baseline thresholds, Z-scores, EWMA, CUSUM or benchmark confusion counts. It does format/round ratios, create paths and independently max-scale overlay series for display; that normalization is disclosed and exact unscaled tables remain available. It is not a point-in-time transformation suitable for prediction.

### R1 — Medium: wrong coverage on visit-patient and encounter measures

**Locations:** [coverage selection](../../backend/services/research_lab_service.py:45), [displayed coverage column](../../frontend/components/research/DataExplorer.jsx:19), [existing explorer test](../../backend/tests/test_research_lab_api.py:32).

**Executed reproduction:**

```text
GET /api/research/lab/explorer?series=visits.patients
GET /api/research/lab/explorer?series=visits.encounters
Date: 2026-07-12
Outer measure coverage: complete
Nested measure: {value: null, observed_count: 0, coverage: missing}
Source symptom/visit feed: missing
Source laboratory feed: complete
```

The conditional recognizes only a path starting with `symptoms`; visit paths start with `visit_patients` or `encounters`, so they incorrectly take laboratory coverage. The numeric count remains null; this is an erroneous quality label, not demonstrated zero filling or altered patient counts.

**Impact:** the source table can label an unavailable visit count as complete and teach the wrong interpretation of independent feed completeness.

**Recommended action:** explicitly map each series family to its own feed (or reuse its existing coverage field) and test the outer coverage for all 31 series against the correct feed, including symptom/lab disagreement days. Leave the frozen statistics unchanged.

### R2 — Medium: cache/provenance can become inconsistent

**Locations:** [cached artifact loader](../../backend/repositories/research_lab_repository.py:18), [fresh file hash](../../backend/services/research_lab_service.py:110), [cold-cache integrity test](../../backend/tests/test_research_lab_api.py:92).

**Executed reproduction:** a temporary copy of the Phase 5.1 bundle was loaded successfully. Only the temporary daily file was then changed so its first fever complete value became 999, without updating its manifest. A second service call returned cached value **2**, while its provenance digest matched the changed temporary bytes and no longer matched the validated manifest. The call still succeeded. Original repository artifacts were never edited.

**Impact:** replacing or corrupting an artifact during a process lifetime can associate a valid cached result with the hash of different bytes. This weakens auditability even though this probe did not change the returned count. Under the documented immutable-bundle/restart policy it may not occur; the code does not enforce that policy or bind provenance atomically to the cache snapshot. The benchmark manifest has a similar separately read provenance path. Catalog provenance also lists only the benchmark manifest despite returning other phases' metadata.

**Recommended action:** cache the parsed result together with its validated digest/bundle identity and serve provenance from that same snapshot, or validate and reload atomically. Include every contributing catalog artifact in provenance. Add a warm-cache mutation test using a disposable copy; do not alter or regenerate source research files.

## Research Validity Assessment

The research limitations are substantively appropriate. Phase 5.5 does not turn retrospective associations into a validated predictor. The notice, date labels and benchmark split labels explicitly identify synthetic educational research. No preferred threshold, lag or clinical detector is selected.

The research methods and code preserve these distinctions:

| Research type | Supported interpretation | Unsupported interpretation |
| --- | --- | --- |
| Descriptive counts/rates | Summaries of supported synthetic records with explicit units/denominators | Hospital prevalence or general population disease burden |
| Baseline exceedances | Prespecified statistical threshold comparisons | Confirmed outbreaks or clinically calibrated alarms |
| Pearson/Spearman lag curves | Retrospective associations among valid calendar-aligned pairs | Causation, biological lead time or forecasting accuracy |
| Controlled benchmark scores | Verification against deliberately labelled arithmetic interventions | Clinical sensitivity/specificity or real-world early-warning performance |

The minimum 30-pair rule is a descriptive support floor, not a statistical power calculation. Autocorrelation, overlapping smoothing windows, multiple comparisons, shared visit/testing trends and non-random missingness remain important. First differences and rates are sensitivity views, not validated confounding adjustment. Notification lags can arise mechanically from reporting delays; they are not independent evidence of earlier disease detection.

A historical symptom `observed_at` timestamp does not establish ingestion/revision availability. Source-snapshot corrections and completeness audits can use later information. The code/reports acknowledge this; neither the original data nor the display normalization establishes a leakage-free backtest. Benchmarked detectors use preceding history or fixed initial calibration and receive no labels. The benchmark still has only one stochastic realization per template per split; development and evaluation share templates, and the deterministic zero-variance case has identical values across splits. Those limits are disclosed.

Current hashes and the freeze command's structure support reproducibility and separation of labels/configurations. Hashes alone do not independently timestamp the original freeze relative to the first evaluation or prove historical absence of tuning. This review does not upgrade the same-author portfolio benchmark into externally independent validation. No additional clinical claim is justified by the passing tests or this review.

## UI/UX and Accessibility Assessment

### Screenshot review

The following existing captures were visually inspected in this review:

- [Desktop chart](phase-5.5/screenshots/desktop-explorer-chart.jpg): clear cards and labels, visibly distinct solid/dashed series and missing-value gaps; full-period daily data remains dense.
- [768px tablet](phase-5.5/screenshots/tablet-768.png): navigation wraps, hero/notice remain readable, and controls fit two columns. This capture covers the overview/filters, not every lower chart.
- [320px mobile chart](phase-5.5/screenshots/mobile-320-chart.png): first/last date labels no longer overlap, cards/text remain inside the frame and exact values are exposed below the chart. The 183-day raw line is hard to resolve visually.
- [375px unavailable state](phase-5.5/screenshots/mobile-375-unavailable.png): null method/threshold values are explicitly `N/A`; the blank chart retains a generic numeric axis and an anomaly band, so a stronger “no evaluable signal” annotation would be useful. This older capture has three date labels; the current narrow-width code uses endpoints only.

No obvious horizontal page overflow is visible in these selected images. That does not prove absence of overflow for every filter, zoom setting or browser. Screenshots do not verify focus order, live-region behavior or pointer/keyboard interaction. Prior implementation logs report keyboard/select/slider and navigation checks; this review does not count them as newly executed assistive-technology tests.

Positive source observations include native labelled selects/ranges, section/legend buttons with pressed state, focus-visible styles, semantic table headers, local scroll regions and table alternatives. The page adds no animation. Loading, error and empty branches exist; their mere presence does not prove their behavior. R3 is a failure path in the chart empty branch.

### R3 — Medium: empty chart can fail instead of displaying its fallback

**Location:** [unconditional observer and empty return](../../frontend/components/research/Shared.jsx:36).

**Source evidence:** the mount effect unconditionally executes `observer.observe(host.current)`. When `points` is empty, line 46 returns `StatePanel`, so no element receives `ref={host}`. The ref remains null; the browser ResizeObserver API requires an element. This is a source-control-flow finding, not a freshly mounted browser reproduction. Current frozen responses normally have calendar points, which limits its current exposure.

**Impact:** an empty or future empty-chart input can throw during effects rather than render the promised state. An empty-to-populated transition also requires correct observer attachment because the effect has no dependencies.

**Recommended action:** guard or restructure observer attachment around the actual host lifecycle. Add mounted component tests for empty, populated and empty-to-populated transitions, with no statistical changes.

### R4 — Medium: hidden series leave detection markers rendered

**Locations:** [visible-domain calculation and marker rendering](../../frontend/components/research/Shared.jsx:38), [SVG overflow](../../frontend/css/research-lab.css:22).

**Evidence:** paths and y-domain use `visible` series, but detection circles always use `series[0]` without checking legend visibility. With all series hidden, the domain defaults to [0,1] and circles remain eligible. A real first fever +2 SD exceedance is June 19, value 3; the current y formula places that marker at **224 − 3×190 = −346**, outside the plot. This was verified by source inspection and exact arithmetic, not by a new browser mount. SVG overflow is visible, so off-plot markers can overlap other content.

**Impact:** a legend selection does not consistently control displayed evidence; markers can be misleading or spill outside the chart. Underlying detection counts remain unchanged.

**Recommended action:** tie marker visibility/domain membership to the relevant visible series and clip plot marks. Test hiding the primary series, hiding every series and restoring them.

### R6 — Medium: Influenza A line contrast is too low

**Locations:** [orange token](../../frontend/css/tokens.css:33), [Time Machine line selection](../../frontend/components/research/TimeMachine.jsx:19).

**Measured evidence:** standard sRGB relative-luminance calculations against surface `#FFFDF7` give:

| Foreground | Contrast ratio |
| --- | ---: |
| Ink `#292722` | 14.667:1 |
| Muted text `#6B6458` | 5.752:1 |
| COVID-19 line `#2b6e3f` | 6.063:1 |
| Influenza A line `#e8833a` | **2.668:1** |
| Influenza B line `#9F4F16` | 5.728:1 |
| Blue line `#286C89` | 5.740:1 |

The orange line is below the usual 3:1 non-text contrast benchmark for essential graphical objects. The token comment already acknowledges this. Labels, dashes and tables reduce reliance on color but do not by themselves establish full graphical contrast compliance. These are calculations from declared colors, not a complete rendered WCAG audit.

**Impact:** low-vision users can have difficulty following the Influenza A overlay despite readable text/table alternatives.

**Recommended action:** with approval, choose a sufficiently contrasting chart token while retaining pathogen identity, line-style distinctions and exact table alternatives. Verify against normal surfaces and highlighted bands; test focus and selected states separately.

### R7 — Low: frontend regression count overstates interactive coverage if read without context

**Location:** [research tests](../../frontend/tests/research-lab.test.js:1).

**Evidence:** the research-specific tests exercise formatting, path gaps, navigation data, source-pattern guards and a mocked API client. They do not mount React research components, run ResizeObserver effects, toggle marker visibility, or test live announcements and empty/error transitions. Passing 47 tests is genuine, but is not 47 browser or accessibility scenarios.

**Impact:** component-lifecycle and visual interaction bugs such as R3/R4 can pass the suite. Screenshots alone cannot close that gap.

**Recommended action:** add focused lifecycle/interaction tests and a documented manual accessibility checklist after approval. Reuse existing tooling where feasible; dependency additions require separate approval. Do not equate test count with coverage or certification.

### R9 — Low: full-period daily chart is overcrowded on narrow screens

**Locations:** [full-series Explorer mapping](../../frontend/components/research/DataExplorer.jsx:14), [mobile evidence](phase-5.5/screenshots/mobile-320-chart.png).

**Evidence:** the 320px capture shows all 183 daily observations in a small plot, visually merging spikes and gaps. Endpoint dates are readable and the exact-value table/slider are useful, but they do not make the full raw trend easy to scan. The chart also uses four-decimal tick labels for fractional ticks on count axes.

**Impact:** precise visual comparisons are difficult on mobile even when the data and line breaks are correct.

**Recommended action:** consider a bounded display window or a clearer raw/smoothed presentation using the existing precomputed values, plus shorter axis formatting. This is a display refinement, not permission to aggregate, interpolate or change frozen research definitions.

### Accessibility checks not performed in this review

- No fresh complete keyboard-only traversal, focus restoration or focus-order audit.
- No VoiceOver/NVDA/JAWS testing or verification of repeated “Selected observation” slider names and live-region verbosity.
- No physical iOS/Android device, touch gesture, high-contrast/forced-colors or color-vision-deficiency simulation.
- No exhaustive 200%/400% zoom, text-spacing, landscape or all-selection overflow testing.
- No mounted empty/error/loading state test or browser reproduction of R3/R4.
- No automated accessibility scanner or formal WCAG conformance assessment.

These limits must remain explicit; no accessibility compliance certification is issued.

## Test Evidence

Commands were run against the current working tree, not a clean checkout. No dependency installation was needed.

| Working directory | Exact command | Fresh result |
| --- | --- | --- |
| `backend/` | `../.venv/bin/python -m pytest -q` | **449 passed**, 1 warning, 40.98 s, exit 0 |
| `frontend/` | `npm test` | **47 passed**, 0 failed, exit 0 |
| `frontend/` | `NEXT_PUBLIC_API_URL=http://127.0.0.1:8011 npm run build` | Successful production static export, exit 0 |
| `backend/` | `../.venv/bin/python -m research.surveillance --check` | 15 artifacts match, exit 0 |
| `backend/` | `../.venv/bin/python -m research.baselines --check` | 18 artifacts match, exit 0 |
| `backend/` | `../.venv/bin/python -m research.leadlag --check` | 18 artifacts match, exit 0 |
| `backend/` | `../.venv/bin/python -m research.anomalies --check` | 94 artifacts match, exit 0 |

The backend warning is the existing `opentelemetry._logs` deprecation in FastAPI telemetry; it is not a failed assertion. Build output includes `/`, `/_not-found`, `/dashboard`, `/detective`, `/map`, `/research` and `/surveillance`. The API origin was supplied to the build process only; no environment or Next configuration file was edited. Successful static export does not by itself verify a deployed host's rewrite/CORS/API configuration.

### Frozen and preservation evidence

- Original manifest file hashes: `encounters.json`, `symptoms.json`, `laboratory_results.json` all match.
- Supplemental coverage event SHA-256 matches its manifest.
- All declared research output hashes match: Phase 5.1 **14**, Phase 5.2 **17**, Phase 5.3 **17**, Phase 5.4 **93**. These counts exclude each output manifest itself; the `--check` artifact totals include it.
- Frozen benchmark observations, labels and configurations match; all four frozen generator/configuration/label/algorithm source hashes match.
- A fresh review-start snapshot covered **960 existing files** under backend/frontend/docs, excluding dependency/build/cache directories. No existing snapshotted file changed during the completed checks. This verifies this review's preservation, not that the historical working tree was pristine before it began.

Frozen v4 values were independently recomputed and match `backend/tests/fixtures/blind_v2/MANIFEST.json`:

| File under backend | SHA-256 |
| --- | --- |
| services/symptom_extractor.py | `371df74805e82b04620362c859c0d2adccb8c36724f1a4d0a06d6c3985270b1e` |
| services/symptom_lexicon.py | `66eb1d8d1909fedda863319c00f87c46efef78d71c76cf9ce0ef74e3b4a71216` |
| services/nlp/__init__.py | `ee443de66e8c1eccd692bbcef5d22f8e4db10c9a9c5b1351d9a01b7cc6342166` |
| services/nlp/text.py | `1c4a47f97fd853cf1d389805ef2a8eda44ea62870f6f86b67f3dc6a3a8336f5e` |
| services/nlp/status.py | `7a0696a0c9e60d88f50f3e2f156fc14b7c9673d32feaef0903528076cddeea03` |
| services/nlp/context.py | `dce64422c83df511ad6aa16e06ea883f95823f46ae9665e5ed37401f3edbb5c8` |
| services/nlp/measurements.py | `8cedd3c95f54f411f43d5b0c5cef455374550ecee268af8a58a889481b42f7d9` |

[Machine-readable review evidence](phase-5.5-final-review-evidence.json) records these checks and the executed probes. The Git worktree already contained integration edits, report files and screenshot-extension renames at review start. They were not reverted or attributed to this review. No original-file mutation was used to reproduce a finding: cache mutation was confined to a temporary copy and failure injection was process-local.

## Known Limitations

This is not a penetration test, production load test, external epidemiological validation or complete accessibility audit. The review covers the Research Lab integration and relevant research definitions, not every older app feature. The existing Infection Map placeholder is preserved; opening its route does not make it a completed map implementation.

Data supplied by trusted local manifests remains the trust boundary. Hash agreement detects inconsistency, not malicious coordinated replacement of data and manifests. Historical immutability assertions rely on manifests, reproduction and the available session baseline; hashes alone do not reconstruct unrecorded prior edits. The older Phase 5.5 preservation report distinguishes authorized shared-file edits and external practice changes; this review does not overwrite or reclassify those historical changes.

No new browser session was required for this screenshot/source review, and no new interaction checks are claimed. Runtime findings R1/R2/R5 were reproduced with TestClient/service calls; R3/R4 remain source-proven, unmounted paths. Test/build-generated caches are outside the source preservation comparison. The report is evidence of this bounded review, not a guarantee of defect-free behavior.

## Technical Debt

Prioritize correctness over generalized refactoring:

1. Coverage-source mapping and warm-cache provenance binding (R1/R2).
2. Chart host lifecycle, marker visibility/clipping and partial-section availability (R3–R5).
3. Chart contrast and focused accessibility/interaction coverage (R6/R7).
4. Incremental per-section contracts/metadata, readable JSX and narrow-screen visualization refinements (R8/R9).

Do not replace the existing small modules with an unnecessary framework. A bundle-bound cache record, explicit feed mapping and focused component guards/tests would address the main concerns more directly than broad rewrites. Any implementation requires the user's separate approval; none is included here.

## Phase 6 Readiness

| Area | Assessment |
| --- | --- |
| Frozen data and reproducibility | Verified against current manifests and fresh `--check` runs |
| Existing regression/build gate | Passes at the reported counts |
| Research interpretation | Suitable for explicitly limited synthetic education; not clinical prediction |
| Integration correctness | Conditional: R1–R5 remain unresolved |
| Accessibility/readability | Partial evidence; R6–R9 and unperformed checks remain |
| Phase 6 scope/approval | Not defined or authorized by this review |

**Recommendation:** retain Phase 5.5 as a reviewable educational demo, but do not grant unconditional engineering acceptance or begin Phase 6 now. Obtain approval for a bounded correction/validation pass, then reassess the affected gates. Nothing in this review authorizes clinical deployment, new statistical models or production alerts.

## Recommended Next Steps

1. Review and accept or dispute the findings and their severity. Keep the artifact bundle frozen.
2. If approved, correct R1/R2 first and add their direct regression cases using disposable copies.
3. If approved, address R3–R6 with small chart/availability changes and mounted interaction checks; no research recalculation is required.
4. Complete a keyboard and screen-reader checklist and review the error/empty/all-hidden/partial-artifact states. Reuse existing tooling; seek approval before any new dependency.
5. Rerun the regression/build/reproduction gates and compare protected hashes again. Document accepted Low-risk debt rather than silently claiming it is fixed.
6. Define Phase 6 separately and wait for explicit approval before starting it.

**Review stops here. No finding has been fixed, and Phase 6 remains unstarted.**
