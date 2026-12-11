# Phase 5.6 — Final Acceptance Review

Review date: December 8, 2026, Asia/Taipei.

## Decision: CONDITIONAL PASS

The six original Medium defects are corrected and their original failure conditions did not recur in the fresh targeted checks. The independently rerun gates pass: **458 backend tests, 51 frontend tests, nine mounted-browser checks, production build, and all four research reproduction checks**. Protected source data, coverage metadata, frozen components, research outputs and practice files match their recorded hashes.

The conditions concern explicitly accepting the remaining Low technical debt and the limits of the evidence, rather than an outstanding Medium correction. R8 and R9 can remain deferred for the current educational, synthetic-data prototype under the boundaries below. R7's principal mounted-test gap is addressed, with a small remaining test-strengthening recommendation. This decision does not certify clinical validity, comprehensive accessibility, production hosting, or Phase 6 implementation readiness without a separate approved scope.

No Critical or High issue was identified within this focused review. That is not an assurance about unreviewed functionality or environments.

## Authority and Review Method

The original [independent review](phase-5.5-final-independent-review.md), its [evidence](phase-5.5-final-review-evidence.json), the [remediation matrix](phase-5.6-remediation-plan.md), [completion report](phase-5.6-review.md) and [completion evidence](phase-5.6-evidence.json) were read and compared with the current implementation and tests. No on-disk AGENTS.md was found in the workspace or its parents; the user's supplied AGENTS.md governs the work.

This is a fresh acceptance pass by the current assistant, not a separate external auditor or an independent epidemiological study. Source inspection, fresh tests, disposable-copy probes, browser execution and existing screenshot inspection are distinguished. The repository already contained uncommitted work, recorded before this review; it was preserved.

Only the three requested acceptance/roadmap documents were added. Source, tests, existing reports and screenshots were not edited. Tests/builds produced normal ignored caches/export files; diagnostic probes and logs were confined to `/tmp/phase56-acceptance`. No dependency installation, configuration-file change, commit, push, deployment or Phase 6 implementation occurred.

## Findings Verified Individually

| ID / severity | Original defect and root cause | Implemented correction and files | Fresh evidence | Acceptance disposition |
| --- | --- | --- | --- | --- |
| R1 Medium | Visit paths fell through a symptom-path conditional to laboratory coverage. | `_explorer` in `backend/services/research_lab_service.py` chooses the independent feed from the validated series family. | All 31 series, 183 dates each: 5,673 nested source measures and outer coverage labels agree. Both visit-patient and encounter boundaries were independently inspected. | Resolved; original label mismatch not reproduced. |
| R2 Medium | Cached data and freshly hashed disk files could describe different bytes. Catalog provenance omitted contributors. | Root-aware `_artifact_snapshot` / `_benchmark_snapshot`, paired digests, explicit reset in `backend/repositories/research_lab_repository.py`; service uses snapshot provenance. | New disposable-copy warm/cold regression passes; root-key regression passes; independent benchmark-manifest mutation retains cached data/hash pairing. All 14 healthy catalog provenance entries match their actual contributing files. | Resolved under documented immutable-bundle/process-reset policy. |
| R3 Medium | Empty chart returned no ref host while its effect observed the ref. | Stable section host and guarded observer in `frontend/components/research/Shared.jsx`. | Fresh mounted empty → populated → empty transitions pass; observer adapter rejects non-Elements and cleanup balances. All-null values have a separate unavailable explanation. | Resolved; original null-observe failure not reproduced. |
| R4 Medium | Marker rendering ignored hidden-series membership and could use an unrelated y-domain. | `Shared.jsx` requires the primary series to remain visible and clips plot paths/markers. | Mounted hide-primary, hide-all, restore, dashed-style retention and clip-reference assertions pass; source inspection confirms the marker is inside the clipped group. Null gaps and exact table rows survive. | Resolved; hidden-primary marker failure not reproduced. |
| R5 Medium | One shared catalog load coupled all section failures. | Independent catalog availability and partial envelope in service/schema; `ResearchSection` in `Shared.jsx`, page gate in `ResearchLab.jsx`; independent choices in `TimeMachine.jsx`. | Existing missing-benchmark/lag regressions pass. Additional process-local probes independently fail Explorer, Baseline, Time Machine and Anomaly: each catalog remains 200/partial with other sections available. Baseline failure leaves Time Machine choices available. Mounted unavailable/healthy gate passes. | Resolved; original global catalog failure not reproduced. |
| R6 Medium | Light orange failed graphical contrast against the chart surface. | Research-scoped `#B4501A` token in `frontend/css/research-lab.css`; shared tokens remain unchanged. | All four new frontend contrast/scoping tests pass. Recomputed ratios: surface 5.0317:1, cream 4.7230:1, opaque butter 3.7903:1. Existing Influenza screenshot shows the darker dashed line. | Resolved for checked Research Lab contexts; no global WCAG claim. |
| R7 Low | Tests did not mount research components or exercise lifecycle/legend branches. | Test-only Next/React harness under `frontend/tests/browser/`; no new dependency. | Fresh bundle and native-browser reload report 9/9 checks. Core lifecycle, visibility, missing-value and state assertions are substantive. Layout-check limitation described below. | Principal gap addressed; accept residual test/audit debt, not comprehensive interaction coverage. |
| R8 Low | Broad JSON payload type, shared query model and generic method/version metadata. | Snapshot provenance now gives accurate returned-byte identity; payload typing and detailed contracts remain broad. | Read `LabResponse.data`, `LabQuery`, metadata construction and full artifact-census tests. Existing alias is not misrepresented as a dataset content version. | Partially addressed; safely deferred within bounded frozen-artifact use. |
| R9 Low | 183 daily points and fractional numeric ticks remain dense on mobile. | Shorter narrow date labels and unavailable-state text in `Shared.jsx`; no new window/aggregation. | Existing 320px/375px/768px captures reviewed; mounted container checks pass. Raw-point density and fractional ticks remain visibly present. | Partially mitigated; safely deferred for current demo with tables and precomputed smoothing. |

### Coverage, missing values and genuine zero

Fresh API/source evidence for both `visits.patients` and `visits.encounters`:

| Date | Feed status | Complete value | Interpretation |
| --- | --- | --- | --- |
| 2026-06-15 | complete | 0 | Confirmed zero visits/encounters, not missing data. |
| 2026-07-12 | missing | null | Laboratory completeness cannot establish visit completeness. |
| 2026-08-15 | partial | null | Observed records cannot be presented as a complete total. |

The all-series probe compared each nested API measure with the actual source leaf, including numerators, denominators, observed evidence and missing reasons. It also compared outer coverage against the correct independent source feed. Laboratory series cover complete, partial, missing and unknown statuses. No counting, denominator, rolling-average, date or revision rule changed.

The frontend's `DataExplorer.jsx` renders the API coverage in its source-measure table; `researchNumber` distinguishes null/undefined (`N/A`) from numeric zero (`0`). `researchPath` stops at unavailable points. React does not recalculate the research statistics; the existing independent display scaling in Time Machine remains disclosed, with unscaled table alternatives.

### Cache and provenance acceptance boundary

The repository reads bytes once on cache miss, validates their digest against the manifest and caches the parsed data with its corresponding digest. The service requests provenance from that same snapshot rather than independently hashing later disk bytes. The benchmark also binds its manifest bytes and member digests. Dataset root and artifact identity participate in cache keys.

The new regression changes a disposable daily-file copy to 999: a warm response retains the original data and original provenance; cache reset rejects the invalid replacement with 503. The additional acceptance probe changes only a temporary benchmark manifest and confirms that warm Anomaly data and its advertised manifest digest remain paired. Original files are never mutated.

Acceptance relies on the documented **process-local immutable-bundle policy**: replacement requires explicit reset/restart with workers quiescent. Concurrent resets, in-place hot deployment, cross-worker atomic bundle swaps, malicious manifest replacement and cryptographic signing are not supported guarantees. These limitations do not reproduce the original stale-data/new-hash defect under the approved operating boundary.

## Regression Results and Test Quality

| Working directory | Fresh command | Actual result |
| --- | --- | --- |
| `backend/` | `../.venv/bin/python -m pytest -q` | **458 passed**, one existing FastAPI telemetry deprecation; 42.43 seconds; exit 0. |
| `backend/` | `../.venv/bin/python -m pytest tests/test_research_lab_hardening.py -q` | **9 passed**, same warning; exit 0. |
| `frontend/` | `npm test` | **51 passed**, no failures/skips; exit 0. |
| `frontend/` | `NEXT_PUBLIC_API_URL=http://127.0.0.1:8011 npm run build` | Successful production static export; exit 0. |
| `frontend/` | `node tests/browser/build.cjs /tmp/phase56-acceptance/browser` | Existing harness bundle built; exit 0. |
| Local browser | Reload bundle served on `127.0.0.1:3012` | **9/9 mounted checks**, native Brave UI observation; not part of either unit-test count. |
| Repository | `git diff --check` | Passed. |

The additional nine backend cases are meaningful: one all-series feed reconciliation, three explicit coverage/zero boundaries, one warm-cache/cold-reset mutation case, one missing-benchmark case, one catalog-contributor check, one missing-lag case and one dataset-root cache-key case. The earlier full census still protects 31 Explorer series, 60 baseline configurations, 10,440 lag records and 176 anomaly result/trace combinations.

The four frontend additions are three numeric contrast tests against different backgrounds and one research-only scoping test. They protect R6; they are not represented as four UI interaction tests. The mounted harness separately exercises R3/R4 and state handling. The review compared these assertions with the defects rather than using the total count as proof. Existing tests were not weakened or skipped.

**Residual test limitation, Low:** `frontend/tests/browser/research-components.jsx:85` waits 180 ms in the full-Explorer layout case and checks width without first asserting a loaded chart. A loading/error panel could satisfy that width check in a future regression. The other lifecycle/marker/path/state checks make direct substantive assertions, so this does not invalidate their passes or the original Medium corrections. In an approved testing milestone, wait for an explicit loaded state, assert chart/table content and exercise a failing fetch; until then, do not treat that layout case as complete API-to-UI E2E coverage. The observer adapter checks targets/cleanup but does not exercise native resize callbacks; container widths are not physical devices or complete viewport/media-query tests.

The original Phase 5.6 red-run evidence was inspected as historical evidence. This acceptance review reran the corrected cases; it did not revert source code to recreate the old defects.

## Data Integrity, Frozen Components and Reproducibility

An acceptance-start snapshot covered **979 existing files** under backend/frontend/docs, excluding dependency/build/cache directories. All remain byte-identical at review completion. This demonstrates preservation during this review, not a historically clean Git tree. The previous Phase 5.6 Git status and screenshot deletions/renames remain pre-existing work.

Fresh hash comparisons against the completion evidence verify the source/data/coverage group (18 files), offline research code/results (188), practice group (6), earlier review work (17) and dependency/configuration group (8). These groups overlap. All seven frozen v4 modules match their authoritative freeze hashes. Tracked frozen manifests have no Git diff; manifest hashes also match the available Phase 5.6 start snapshot. The acceptance evidence records exact file-level expected/actual digests.

| Fresh command in `backend/` | Actual result |
| --- | --- |
| `../.venv/bin/python -m research.surveillance --check` | 15 artifacts reproduce; exit 0. |
| `../.venv/bin/python -m research.baselines --check` | 18 artifacts reproduce; exit 0. |
| `../.venv/bin/python -m research.leadlag --check` | 18 artifacts reproduce; exit 0. |
| `../.venv/bin/python -m research.anomalies --check` | 94 artifacts reproduce; exit 0. |

These are read-only checks of the existing synthetic research bundle. Reproducibility is not external clinical validation, evidence of forecasting ability or a guarantee of leakage-free historical data availability.

## Frontend and Accessibility Acceptance

Fresh mounted checks confirmed empty/populated transitions, all-unavailable explanations, hidden-primary/all-hidden behavior, restoration, null path gaps, true zero, exact table rows and unavailable-section recovery. Source inspection confirms that the existing provenance disclosure renders API artifact names/digests directly, and the source table renders API coverage rather than inferring it in JavaScript. The live exported Explorer was opened for integration inspection; attempted native select/keyboard actions were not consistently observable, so they are **not** counted as a successful fresh filter/keyboard acceptance audit.

Existing captures were newly inspected: [375px chart](phase-5.6/screenshots/mobile-375-final.png), [desktop keyboard state](phase-5.6/screenshots/desktop-hidden-keyboard.jpg), [Influenza A chart](phase-5.6/screenshots/desktop-influenza-after.jpg), [768px view](phase-5.6/screenshots/tablet-768-final.jpg). These show readable endpoint dates, table/slider alternatives, distinct styles and the retained scientific limitations. Their hashes match the completion evidence. They are prior implementation captures, not new physical-device tests. The transient clipped image was not used as acceptance evidence.

No screen-reader audit, physical touch-device testing, complete keyboard focus-order audit, automated WCAG scan, exhaustive zoom/text-spacing, forced-colors or color-vision simulation was performed. Numerical contrast and selected images do not establish complete accessibility compliance. Dense mobile lines and fractional ticks remain R9, not a closed issue.

## Deferred Debt and Safe Boundaries

| Item | Current impact / deferral risk | Suggested proposed milestone | Acceptance criteria before closure |
| --- | --- | --- | --- |
| R7 residual test strength | Full-Explorer layout test can pass while loading; native resize/whole-page behavior is under-tested. Low for the current fixed demo, greater during a redesign. | Proposed 6.1 regression baseline, before visual migration. | Explicit loaded chart/table assertions, observed failure state, state-based waiting; native resize and keyboard checks recorded separately. |
| R8 broader schemas/method contracts | Approved frozen snapshots are covered by source census and digests; future shape drift could still pass the broad JSON envelope. Generic alias needs external documentation. | Proposed 6.2 transparency/contract documentation, before new artifact formats or consumers. | Preserve existing wire shapes/fields; validate stable section payloads with unavailable/null cases; document ignored parameters, exact source identities and section methods; prove byte-equivalent numerical outputs. Any external contract change needs separate approval. |
| R9 chart density/ticks | Difficult visual scanning of 183 daily points; exact tables and precomputed smoothing remain available. No demonstrated numeric corruption. Risk rises if the UI is presented as a monitoring/alerting product. | Proposed 6.3 chart pilot, before cross-page rollout. | Review 320–1440px; retain missing-data gaps and original values; shorter appropriate ticks; distinguish display window from cohort selection; table/tooltip agreement and keyboard/touch checks. No new aggregation. |

Deferral is acceptable for a synthetic educational portfolio with unchanged frozen artifacts and explicit limitations. It should not silently carry into clinical use, new data feeds, changed schemas or unreviewed production claims. Accepting this report should record acceptance of these limitations; it does not close R8/R9.

## Architecture and Scope Protection

The changes remain proportionate: repository owns validated loading/caching, service owns selection/coverage metadata, schemas describe the envelope, and React owns presentation. No statistical algorithm moved into the frontend. The existing API helper and selection validation remain in use. The process cache was extended rather than replaced with a framework; the section gate is small and reused. No needless inheritance, new microservice or large abstraction was introduced.

The catalog still validates/parses substantial section dependencies on cold load; that cost is documented and is not a reason to rewrite it during acceptance. Broad payload typing and compact formatting remain maintainability debt. The test harness's dependence on Next's bundled compiler is test-only coupling. Dependency/lock/config hashes are unchanged; no unapproved dependency or duplicate counting rule was introduced. Existing approved metric definitions and non-research pages were preserved by source-diff review, the full regressions and build; this is not a new exhaustive browser traversal of all pages.

## Phase 6 Readiness and Approval Boundary

The user clarified that **no Phase 6 plan is currently approved**. `docs/germ-lab/roadmap.md` is historical only. The new [Phase 6 proposed roadmap](phase-6-proposed-roadmap.md) follows the newly stated planning objectives: minimalist scientific presentation, consistent pages, stronger transparency/reproducibility and portfolio readiness. Those objectives authorize a proposal, not implementation.

Recommended acceptance: accept the six Medium corrections and verified gates, record the Low deferrals above, review the new roadmap, then separately approve a bounded first milestone. No redesign, new research, migration, dependency or deployment is authorized by this report. **Stop here and wait for explicit approval.**
