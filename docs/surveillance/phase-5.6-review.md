# Phase 5.6 — Quality Hardening Review

Completed December 8, 2026, Asia/Taipei. Baseline recorded December 7. Scope: the nine findings in the [Phase 5.5 independent review](phase-5.5-final-independent-review.md).

## Executive Summary

All six Medium findings are resolved. R7 is addressed with mounted React regression checks; R8 and R9 are partially mitigated, with their larger changes explicitly deferred. The completed checks found no new Critical or High issue within this remediation scope. This is an engineering review, not a clinical or accessibility certification.

**Verification:** 458 backend tests, 51 frontend unit tests, nine separately executed mounted-browser checks, and a successful production build. All seven frozen v4 hashes match. Source datasets, coverage metadata, research code/results and practice files remain unchanged. Four read-only research reproduction commands pass.

No dependencies, configuration files, original research results or statistical definitions were changed. No commit, push, deployment or Phase 6 work occurred. Review approval is the next step.

## Original Findings

| ID | Severity | Original defect |
| --- | --- | --- |
| R1 | Medium | Visit-count rows incorrectly used laboratory coverage. |
| R2 | Medium | Cached values could receive a hash of different, freshly read disk bytes. |
| R3 | Medium | Empty chart mount attempted to observe a null element. |
| R4 | Medium | Hidden series retained detection markers, potentially outside the plot. |
| R5 | Medium | A shared catalog failure hid otherwise usable sections. |
| R6 | Medium | Influenza A marks had insufficient surface contrast. |
| R7 | Low | Frontend tests did not mount the research components. |
| R8 | Low | Broad payload typing and generic method/version metadata offered limited contract protection. |
| R9 | Low | Full-period charts remained crowded on narrow screens. |

## Root Cause Analysis

### R1: attach coverage to the series' actual feed

`backend/services/research_lab_service.py::_explorer` previously recognized only a path starting with `symptoms`; visit paths took its laboratory fallback. It now uses the validated, allowlisted series family: `laboratory.*` uses laboratory coverage; visit and symptom series use the symptom/visit feed. This also covers count and rate leaves without changing their approved values or denominators. The new regression compares all 31 series against their actual feed for every date.

Actual `GET /api/research/lab/explorer?series=visits.patients` reconciliation:

| Date | Correct outer coverage | Complete value | Meaning |
| --- | --- | ---: | --- |
| 2026-06-15 | complete | 0 | Confirmed zero visits. |
| 2026-07-12 | missing | null | No complete visit count; laboratory completeness cannot repair it. |
| 2026-08-15 | partial | null | Observations do not establish a complete daily count. |

The exact nested source measures and response provenance are in [the evidence JSON](phase-5.6-evidence.json). Nothing was zero-filled or regenerated.

### R2: cache validated data and provenance together

`backend/repositories/research_lab_repository.py` now caches `(parsed data, validated digest metadata)` from the same byte read. `_artifact_snapshot` keys include the dataset root and allowlisted artifact key; `_benchmark_snapshot` keys include the root and bind the manifest bytes and member digests. The service obtains hashes through `artifact_provenance` and `benchmark_provenance`, rather than reading disk again. The catalog lists every successfully contributing section artifact and benchmark member.

The explicit invalidation boundary is `clear_cache()` or process restart. The existing `.cache_clear()` entry points remain compatible. A warm cache may serve its previously validated snapshot after a disk edit, with that snapshot's original hash. Resetting it forces revalidation and rejects invalid replacement bytes. A disposable-copy regression verifies both behaviors; another verifies that changing the root cannot reuse another root's cached data. No test edits the original source dataset.

This is a process-local cache, not an atomic hot-deployment system. Do not replace bundles in place during requests or reset caches concurrently with requests. Stop/restart workers when replacing an approved bundle. The existing `metadata.version` remains an integration alias; the provenance list supplies the actual returned-byte identity. Hash validation establishes consistency with the local manifest, not a cryptographic trust/signature scheme.

### R3 and R4: preserve the chart host and bind marks to visible series

`frontend/components/research/Shared.jsx::ResearchChart` retains the same section host in empty and populated states and guards observer setup. Empty-to-populated and populated-to-empty transitions no longer observe a null node, and cleanup disconnects the observer.

All-null visible series now explain that no supported values are available. All-hidden series have a separate explanation. Null paths still break, genuine zeros remain zero, and exact tables retain all source rows. No interpolation or statistical calculation was introduced.

Detection circles are eligible only while their primary series is visible. Paths and markers are clipped to the plot; axes remain outside the clipping group. Existing series styles remain stable when earlier series are hidden. The point slider now includes its chart title in its accessible name, so multiple charts have distinguishable controls. Full dates remain in tooltips and tables; narrow date axes use MM-DD labels.

### R5: make catalog availability independent by section

`_catalog(request_id)` handles validated dependency failures separately for Explorer, Baseline, Time Machine and Anomaly. Healthy choices remain available. The catalog returns `section_availability`; its envelope is `partial` when any section is unavailable. A missing count such as `lag_record_count` remains null. Logs retain the failing section, stage and request ID; public errors do not expose local paths.

`ResearchLab.jsx` uses the small `ResearchSection` gate to display an explicit unavailable panel for that section while leaving navigation and healthy sections usable. Time Machine uses its own `time_series` choices from its prepared artifact, avoiding dependency on Baseline's availability. The legacy symptom choices remain available for Baseline and compatible clients.

Missing-benchmark and missing-lag tests verify isolation. The healthy catalog preserves all 60 baseline configurations, 10,440 lag records, 22 scenarios and eight anomaly configurations. Cold catalog loading validates its section dependencies and caches them; it does not execute research. It still incurs parsing cost, including large artifacts, rather than adding a separate metadata cache/framework.

### R6: scope sufficient graphical contrast to Research Lab

`frontend/css/research-lab.css` overrides the Influenza A line token to `#B4501A` inside `.research-lab`. Shared tokens and unrelated pages remain unchanged. Orange identity, the dashed laboratory line, readable labels and exact tables remain available.

| Background | Original `#e8833a` | Research override `#B4501A` |
| --- | ---: | ---: |
| Surface `#FFFDF7` | 2.6678:1 | 5.0317:1 |
| Cream `#FFF5DF` | 2.5041:1 | 4.7230:1 |
| Opaque truth-band butter `#FFDA78` | 2.0096:1 | 3.7903:1 |

The opaque butter check is conservative for the lighter 55%-opacity band over the surface. These are standard sRGB luminance calculations against declared colors, not a complete rendered WCAG audit. Three numeric contrast regressions and a scoping regression protect the change.

## Remediation Matrix

The [remediation plan](phase-5.6-remediation-plan.md) contains root causes, file locations, corrections, regressions and acceptance criteria for all nine findings.

| Finding | Final status | Evidence / remaining work |
| --- | --- | --- |
| R1 | Resolved | All-series feed reconciliation and zero/missing/partial boundaries. |
| R2 | Resolved | Warm-cache mutation, cold rejection, root-key isolation, complete catalog provenance. |
| R3 | Resolved | Real React mounts and both empty/populated transitions. |
| R4 | Resolved | Hide-primary, hide-all, restore, stable dashed style and plot clipping checks. |
| R5 | Resolved | Independent missing-phase API probes and mounted availability gate. |
| R6 | Resolved | Four contrast/scoping regressions and visible desktop chart. |
| R7 | Addressed | Nine mounted-browser checks, distinct from 51 unit tests; broader audit remains limited. |
| R8 | Partially addressed / deferred | Validated-byte provenance improved. Exhaustive payload schemas, parameter scoping and detailed method metadata remain deferred. |
| R9 | Partially mitigated / deferred | Shorter mobile dates and clearer unavailable states. Dense full-period display and fractional numeric tick formatting remain. |

## Changed Files

Only seven existing files changed relative to the Phase 5.6 start snapshot:

| File | Purpose |
| --- | --- |
| `backend/repositories/research_lab_repository.py` | Bind validated data and hashes in root-aware process caches. |
| `backend/services/research_lab_service.py` | Correct feed labels, isolate catalog failures, use snapshot provenance. |
| `backend/schemas/research_lab.py` | Permit explicit partial catalog availability. |
| `frontend/components/research/Shared.jsx` | Stable host, visibility-aware clipped marks, unavailable states, specific slider names and narrow dates; section availability gate. |
| `frontend/components/research/ResearchLab.jsx` | Apply per-section availability without blocking healthy sections. |
| `frontend/components/research/TimeMachine.jsx` | Use independent Time Machine selection choices. |
| `frontend/css/research-lab.css` | Research-only contrasting Influenza A token. |

New tests: `backend/tests/test_research_lab_hardening.py`, `frontend/tests/research-hardening.test.js`, and the three test-only files under `frontend/tests/browser/`: `build.cjs`, `jsx-loader.cjs`, `research-components.jsx`. New deliverables are this report, the plan, evidence JSON and nine screenshot files under `phase-5.6/screenshots/`.

Pre-existing changes were recorded before work and preserved: the earlier API-test additions, Shared.jsx's existing style/axis refinements, Phase 5.5 documents/reconciliation files and screenshot renames. The previously deleted Phase 5.5 PNG filenames were already deleted at baseline; this remediation did not delete them. The evidence file includes the initial Git status and hashes.

## Regression Tests Added

The initial targeted backend run reproduced **six failures and one passing true-zero boundary** before production changes. After correction, those seven pass; two additional missing-lag/root-cache regressions bring the new backend cases to nine. The old coverage labels, cache/hash mismatch, catalog failure and incomplete catalog provenance were directly reproduced.

The initial mounted-browser harness reproduced **three failures out of six checks**: null observer target, absent all-unavailable explanation and hidden-primary markers. After correction, all six passed. Additional availability/full-layout checks bring the final harness to nine passing checks. R6 was reproduced through the existing review's numeric contrast calculation and is protected by four new unit regressions. These evidence types are deliberately distinguished.

| Working directory | Command / check | Actual result |
| --- | --- | --- |
| `backend/` | `../.venv/bin/python -m pytest tests/test_research_lab_hardening.py -q` | 9 passed. |
| `backend/` | `../.venv/bin/python -m pytest -q` | 458 passed, one existing telemetry deprecation warning; 48.18 s. |
| `frontend/` | `npm test` | 51 passed, zero failed/skipped. |
| `frontend/` | `NEXT_PUBLIC_API_URL=http://127.0.0.1:8011 npm run build` | Successful static export of all existing routes and Research Lab. |
| `frontend/` | `node tests/browser/build.cjs` | Test-only bundle built with existing Next Babel/webpack and React. |
| Browser | Open locally served test bundle | 9/9 mounted checks passed, recorded separately from `npm test`. |
| Repository | `git diff --check` | Passed. |

Counts changed from 449 to 458 backend tests (+9) and 47 to 51 frontend unit tests (+4). No existing assertion was weakened, removed or skipped. The browser checks are not included in either count.

To repeat the mounted checks, run the bundle command, then `python3 -m http.server 3012 --bind 127.0.0.1 --directory /tmp/phase56-browser-tests` and open `http://127.0.0.1:3012`. The installed project virtual environment must exist. The build reads actual backend service responses for the full Explorer fixture; network transport is mocked in that isolated test. The ResizeObserver adapter verifies real Element targets and cleanup, while production browser captures exercise the native observer. This harness is neither a deployed application route nor an external E2E framework. Its use of Next's bundled compiler is a small test-maintenance coupling.

## Data Integrity Verification

The pre-edit SHA-256 snapshot covered 962 existing files, excluding dependency/build/cache directories. Exactly the seven intended existing production files differ; the other **955** are byte-identical. The evidence records unchanged source/coverage/data files (18), offline research code/results (188), practice files (6), earlier review work (17) and configuration/dependency files (8). Groups overlap; do not add their counts together.

The full existing source census still verifies all 31 Explorer series, 60 baseline configurations, 10,440 lag records and 176 anomaly result/trace combinations. Extra boundary regressions now protect coverage labels too. Tests mutate disposable copies only. Original Phase 1 records and supplemental laboratory coverage metadata were preserved.

## Frozen v4 Verification

All seven file hashes independently match `backend/tests/fixtures/blind_v2/MANIFEST.json::rules_frozen_before_writing`. Full expected/actual hashes are in the evidence JSON. This includes the extractor, lexicon and five NLP modules. No frozen file or manifest was changed.

## Research Reproducibility

All commands below ran in `backend/` with exit 0 after remediation; they checked existing outputs without rewriting them:

| Command | Result |
| --- | --- |
| `../.venv/bin/python -m research.surveillance --check` | 15 artifacts match. |
| `../.venv/bin/python -m research.baselines --check` | 18 artifacts match. |
| `../.venv/bin/python -m research.leadlag --check` | 18 artifacts match. |
| `../.venv/bin/python -m research.anomalies --check` | 94 artifacts match. |

All outputs remain synthetic educational experiments. No correlation, anomaly threshold or laboratory outcome is presented as an individual probability or clinically validated early warning.

## Responsive and Accessibility Evidence

Native Brave UI checks exercised legend activation with Tab/Space, a visible focus ring, hiding/restoring series, and Right-arrow observation selection. The date and tooltip advanced together. Slider accessible names now include their chart titles. Mounted tests cover loading, error, empty, all-null, all-hidden and recovered healthy states; table rows preserve null and zero. Actual production viewports were inspected at desktop (approximately 1200 CSS px), tablet 768px, and mobile 375px/320px. Fixed-container mounted checks supplement these at narrow content widths. These are emulated viewports, not physical devices.

| Evidence | Before | After |
| --- | --- | --- |
| Mounted regressions | [Failing checks](phase-5.6/screenshots/mounted-before.jpg) | [Final 9/9 checks](phase-5.6/screenshots/mounted-final.jpg) |
| Narrow Explorer | [Phase 5.5 320px](phase-5.5/screenshots/mobile-320-chart.png) | [320px check](phase-5.6/screenshots/mobile-320-final.jpg), [375px clean viewport](phase-5.6/screenshots/mobile-375-final.png) |
| Keyboard legend state | Existing review identified no mounted check | [Hidden-series notice and focus ring](phase-5.6/screenshots/desktop-hidden-keyboard.jpg) |
| Influenza line | Original contrast 2.6678:1 on surface | [Darker, dashed Influenza A](phase-5.6/screenshots/desktop-influenza-after.jpg) |
| Tablet layout | [Earlier tablet capture](phase-5.5/screenshots/tablet-768.png) | [768px check](phase-5.6/screenshots/tablet-768-final.jpg) |

The screenshots show selected states, not exhaustive coverage of every filter. An early `mobile-375-chart-after.png` capture clipped content during an emulation resize sequence; it is retained as diagnostic evidence and superseded by `mobile-375-final.png` after refresh. A temporary white initial render was also rechecked. The final screenshots and full-component container checks fit; no speculative CSS change was made. The local static server is not a production hosting configuration: explicit `.html` URLs were used for reliable hard loads. Favicon 404 and unused-preload warnings were observed and did not prevent the verified chart interactions.

**Checks not performed:** VoiceOver/NVDA/JAWS audit, physical touch devices, automated WCAG scanner, forced colors/CVD simulation, exhaustive zoom/text-spacing/landscape tests, all-filter overflow testing, or a complete keyboard focus-order audit. No complete screen-reader compliance is claimed. Chart pointer selection and keyboard selection are implemented, but physical mobile touch behavior remains unverified. Fractional tick labels remain a readability limitation at small sizes.

## Remaining Limitations

The cache intentionally serves validated process snapshots until explicit reset/restart. There is no cross-process cache orchestration or concurrent hot-replacement guarantee. Catalog failures are isolated at section level, not arbitrary sub-artifact level. Generic JSON payload validation cannot prevent every future artifact-shape error; known source snapshots and regressions provide the present contract checks.

Research remains retrospective, synthetic and subject to its existing generation assumptions, reporting delays, revisions, incomplete coverage and look-ahead limitations. No method was changed to improve appearance or correlations. Existing display-only normalization remains disclosed; raw tables remain available.

## Deferred Findings

**R8 — Low:** Validated-byte provenance is stronger, but a complete typed union of historical payloads, section-specific parameter models and expanded method/version contracts would be a broader interface change. Defer that work for a separately reviewed contract design rather than duplicating historical schemas during a bounded correctness fix.

**R9 — Low:** Short mobile dates and unavailable explanations improve scanning, but 183 daily points remain dense and numeric axes retain fractional ticks. A new display-window navigator or alternative zoom/smoothing controls would add feature scope; defer it. Existing precomputed smoothing, exact tables and the point slider remain available. This finding is not declared fully resolved.

## Phase 6 Readiness Assessment

Phase 5.6 is ready for the user's review: all required Medium corrections and verification gates passed, protected boundaries remain intact, and Low-risk debt is explicit. Phase 6 scope and acceptance of the remaining Low findings require a separate decision. **Stop here; Phase 6 has not begun.**
