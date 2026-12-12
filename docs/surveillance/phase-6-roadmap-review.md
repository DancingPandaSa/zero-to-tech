# Phase 6 — Detailed Roadmap Review

Status: **planning review only; implementation awaits explicit approval**. December 8, 2026, Asia/Taipei.

The user accepted the Phase 5.6 CONDITIONAL PASS decision. Its documented Low debt remains recorded; acceptance does not mean that R8/R9 were fixed or that an accessibility certification was obtained. The [proposed roadmap](phase-6-proposed-roadmap.md) remains a proposal. This document reviews and refines it without replacing the original or changing application files.

## 1. Review Decision and Scope

**Recommendation: approve the direction, then authorize a bounded milestone rather than the entire implementation at once.** The existing architecture supports a visual and documentation evolution without a backend rewrite, new data model or new dependencies. The roadmap needs stronger pilot isolation, file ownership, compatibility checks and measurable gates; those refinements are specified below.

The objective is a mature, minimalist scientific research interface: restrained navigation and surfaces, clear typography, readable figures and evidence close to each result. Linear-inspired minimalism informs interaction density and visual restraint; Scientific Editorial principles inform hierarchy, captions, methods and limitations. This is not a proposal to copy another product or add scientific authority through appearance.

| Classification | Scope |
| --- | --- |
| Mandatory preservation requirements | All existing routes, workflows, API contracts, approved counts/denominators/date semantics, independent coverage, historical revisions/as_of, research results, source data, practice files and frozen v4 remain intact. English current UI/documentation; explicit synthetic/experimental limitations. |
| Mandatory deliverables if Phase 6 is approved | Reviewed visual specification, behavior/contract inventory, tested pilot, controlled page migrations, consistent scientific context, updated current English learning/run documentation, traceable portfolio case study and verification evidence. |
| Recommended implementation choices, still awaiting approval | Research Lab Data Explorer as first content pilot; a scoped page wrapper; reuse existing CSS tokens/components; static system fonts; compact top navigation; ordinary CSS/SVG rather than a new UI/chart library. |
| Optional improvements requiring separate scope approval | Internal section payload typing, Research Lab date-window controls, an editorial serif, a collapsed mobile navigation menu, new shared figure component, changes to mascot prominence or existing number animation. |
| Excluded | New statistical models, alerts/predictions, new datasets/live feeds, database/authentication migration, route consolidation, framework replacement, dependency installation, infrastructure/deployment work, automatic commit/push. |

Preserving behavior does not require retaining every decorative border or font. Changing the shared visual system is nevertheless implementation work and must wait for approval. The clinical/safety meaning of copy and status presentation is a behavior boundary, not expendable decoration.

## 2. Architecture Dependencies

### Frontend

The Next App Router pages in `frontend/app/` compose shared headings and feature components. `app/layout.jsx` owns the document, skip link, Header, main landmark and footer, and globally imports reset/tokens/cartoon/layout/responsive styles. `Header.jsx` and `Nav.jsx` use `data/siteData.js`; Nav already normalizes `.html` and trailing-slash paths when marking the current destination.

`PageHeading.jsx` supplies most page heroes, but **Detective uses its own header and a visually hidden page h1**. A global heading change alone will not harmonize it. `StatePanel.jsx` shares loading/empty/error presentation and ARIA roles; reducing its illustration must not remove its state text or alert/status behavior. `AnimatedNumber.jsx` and `lib/motion.js` already supply number/motion behavior and should be reused rather than replaced during a style pass.

The research components use `useResearch` → `getResearchLab` → the shared `request` helper in `lib/api.js`. That helper owns `NEXT_PUBLIC_API_URL`, X-Request-ID and standard errors. In-flight request sharing is not a persistent data cache. Do not move fetching into captions or add a second request layer.

Research figures use `components/research/Shared.jsx::ResearchChart`, with exact tables, null-aware paths, visible-series state and clipping. Symptom Watch has a **different, validated interaction model**: `SurveillanceDashboard.jsx` owns the shared window/hover state and passes it to two `SurveillanceTrend.jsx` instances. Cohort components own another specialized representation with backend-provided flow conservation. These should share styling conventions, not be forced into one universal chart/state component.

**Scope correction:** `components/InfectionMap.jsx` currently renders a “Ward map” heading, synthetic badge and an empty StatePanel. It does not implement ward layers, map filters or case interactions. The original proposal’s map-legend/interaction language must be treated as conditional on an actual feature inventory, not proof those features exist. Phase 6 may restyle this placeholder; building a functioning map is a separate feature request.

### Backend and research

`backend/main.py` assembles middleware/errors/routers. `routers/research_lab.py` validates the section and LabQuery, then calls `research_lab_service.response`. The service selects existing artifact values; `research_lab_repository.py` verifies and caches their bytes with provenance. Existing surveillance services own counting, coverage and linked-cohort classification. Offline research modules under `backend/research/` generate the already frozen research artifacts; the UI must not run them on requests.

`schemas/research_lab.py` types the envelope but leaves `data` as `dict[str, JsonValue]`. That is R8's bounded debt, not a reason to redesign all schemas. Process-local snapshot provenance, allowlisted artifact names, independent section availability and the reset/restart policy must survive any future validation work.

The frontend is configured for **static export** in `frontend/next.config.mjs`. Keep that configuration unchanged in the proposed base scope. Build-time public API configuration and host URL handling remain separate from presentation. Do not introduce server-only page fetching, runtime secrets, server actions or dynamic-route assumptions incompatible with the current export merely to restyle pages.

## 3. Proposed Architecture Changes and Justification

| Proposed change | Justification / smallest approach | Boundary |
| --- | --- | --- |
| Scoped visual pilot | A wrapper on the Research page can temporarily scope role-token overrides and figure styles. Global tokens and shared heading/card styles currently affect every page. | No feature flag, persisted theme setting or parallel design-system framework. Keep the Header/global shell unchanged during the first content pilot; migrate it only after cross-page review. |
| Consolidated semantic visual roles | Evolve the existing tokens for surface, ink, focus, separators, spacing and type; preserve semantic pathogen distinctions. | Avoid a second palette in each feature. Retain existing class names such as `cartoon-card` where renaming adds no user benefit. Remove temporary pilot overrides only as part of an approved final consolidation. |
| Consistent figure context | Reuse current titles/tables/disclosures; establish a convention for units, date basis, coverage, source snapshot and limitations. | A small figure-caption component is optional only after repeated markup is demonstrated. It receives data as props and does not fetch or calculate statistics. |
| Local display-window helpers, optional R9 | Slice existing calendar observations for Explorer and generate readable unit-aware axis ticks. | No data aggregation/refitting. No date controls on ordinal-lag or benchmark charts by accident. No shared cohort/snapshot filter changes. |
| Contract documentation first, optional R8 validation | Document stable section shapes and actual source identity before adding validation. | Internal validation may be a separate subtask; no API field/enum/status/coercion change or response filtering without approval. |

**Refinement to the original sequence:** do not apply global tokens in milestone 6.3 and call it an isolated pilot. `app/layout.jsx` imports global CSS, `PageHeading` is shared, and Detective's `--gd-*` aliases reference global roles. In addition, Detective has explicit borders/shadows that require a separate audit. Pilot within a narrowly scoped page root; plan the global shell/token migration as a reviewed cross-page batch in 6.4.

No business-layer architectural change is necessary for the design objective. The base plan leaves backend production files untouched. Optional R8 validation must have a separately approved compatibility design and targeted tests.

## 4. SOLID and Separation of Concerns

| Principle | Application to this plan |
| --- | --- |
| Single responsibility | Pages compose; feature containers own requests/filter state; presentational components render supplied values; pure helpers format/slice; services classify/count; repositories load verified sources. |
| Open/closed | Extend existing components with narrowly justified presentation options, such as an axis-format choice, rather than replacing all charts or changing stable counting code. Avoid options for hypothetical future figures. |
| Liskov substitution | Restyled components must preserve existing prop/event behavior, null/zero meaning, labels, keyboard use and error states. Do not assume a generic chart can substitute for linked-cohort flows or synchronized surveillance trends. No inheritance hierarchy is needed. |
| Interface segregation | Prefer small chart/caption inputs. Do not pass the whole API catalog or all filters into a caption, or create one control component requiring every page's unrelated parameters. |
| Dependency inversion | UI consumes the existing API helper; renderers receive values/callbacks. Backend services remain independent of CSS/React. Existing module boundaries and replaceable test dependencies are sufficient; no DI framework is justified. |

DRY applies to genuinely repeated rules, not merely similar markup. Keep `researchPath` and the specialized surveillance representation where their semantics differ. Centralize repeated formatting only after confirming identical units and missing-data conventions. KISS favors the current stack and incremental CSS/component changes over a design-system package, global state library or research-service rewrite.

## 5. File-Level Implementation Plan

The table describes **future proposed edits**, not changes made in this review. Paths are relative to the repository. Do not edit every listed file automatically: each milestone should touch only its approved scope.

| Milestone | Files | Planned responsibility and verification |
| --- | --- | --- |
| 6.0 design/baseline | New `docs/surveillance/phase-6-design-spec.md`, `phase-6-behavior-matrix.md` | Record visual roles, typography/spacing, figure conventions, all existing controls/URLs and protected hashes. Review representative desktop/mobile designs before source work. |
| 6.1 test foundation | `frontend/tests/browser/research-components.jsx` | Replace the width-only success assumption with an explicit loaded chart/table assertion and a bounded state-based wait; add failed-fetch and stale-response checks. Restore mocks on every outcome. |
| 6.1 test execution | `frontend/tests/browser/build.cjs`, `jsx-loader.cjs` | Keep changes minimal and only if the new cases require them; retain a test-only bundle and separate mounted-test reporting. No production test route. |
| 6.1 existing regressions | `frontend/tests/research-lab.test.js`, `research-hardening.test.js`, `surveillance.test.js`, `cohort-outcomes.test.js`, `germDetectiveState.test.js`, `copyRules.test.js` | Extend only relevant behavior assertions; preserve current checks. A new `frontend/tests/navigation.test.js` is optional for route-normalization cases if existing coverage cannot host them clearly. |
| 6.2 transparency docs | New `docs/surveillance/phase-6-methods-and-provenance.md`; later `README.MD` and current feature README files | Map each figure to endpoint/selection, artifact digest, units, date basis, numerator/denominator and limitations. Link current documents instead of rewriting frozen historical reports. |
| Optional 6.2B internal validation | `backend/schemas/research_lab.py`, `backend/services/research_lab_service.py`, `backend/tests/test_research_lab_api.py`, `test_research_lab_hardening.py` | Validate only selected stable existing section shapes after approval. Return the original payload values/fields; do not replace it with a serialization that silently strips fields or coerces nulls. Preserve ApiError/request-ID behavior and numerical source census. |
| 6.3 content pilot | `frontend/app/research/page.jsx`, `frontend/css/research-lab.css` | Add a scoped presentation wrapper if approved; implement the approved Data Explorer look without global token/shell edits. Keep all four research sections reachable. |
| 6.3 figure presentation | `frontend/components/research/Shared.jsx`, `DataExplorer.jsx`, `frontend/lib/research-lab.js`, related research tests | Improve typography/context, tables, tooltips and optional display-only window/tick logic. Preserve the stable observer host, clipping, legend identity and source values. Do not reset unrelated experimental parameters. |
| 6.3 adjacent research consumers | `BaselineLab.jsx`, `TimeMachine.jsx`, `AnomalyLab.jsx` | Verify compatibility whenever Shared changes. Edit only where an approved presentation option or context annotation is needed. Preserve 60 baseline configurations, all lag choices and anomaly split/configuration labels. |
| 6.4 shared shell/tokens | `frontend/css/tokens.css`, `cartoon.css`, `layout.css`, `responsive.css`; `frontend/app/layout.jsx` only if needed | Adopt reviewed global roles, borders, shadows, spacing and type. Preserve landmarks, skip link, metadata and static-export behavior. Test every route before accepting the batch. |
| 6.4 shared navigation/heading/state | `Header.jsx`, `Nav.jsx`, `PageHeading.jsx`, `StatePanel.jsx`; `header.css`, `nav.css`, `page-heading.css`, `state-panel.css`; `frontend/data/siteData.js` | Simplify presentation and prominence of decoration; preserve route paths, link names unless separately approved, active-page normalization, status/alert roles and accessible names. Prefer wrapping existing links over adding a menu interaction. |
| 6.4 Home | `frontend/app/page.jsx`, `frontend/data/pageData.js`, `frontend/css/home.css` | Add concise project/context narrative and existing entry points. Page-data JS is presentation copy; do not confuse it with research/source JSON. Avoid unsupported outcome/impact claims. |
| 6.4 Virus Tracker | `frontend/components/BIDashboard.jsx`, `PathogenSummary.jsx`, `InfectionTrends.jsx`, `frontend/css/bi.css`, dashboard page only as needed | Harmonize filters/metrics/figures; preserve item positivity, first-positive counts and independent selected-date behavior. Preserve `lib/infectionStatistics.js` calculation rules. |
| 6.4 Infection Map | `frontend/components/InfectionMap.jsx`, `frontend/css/map.css`, map page if needed | Restyle the current heading, badge, container and empty-state placeholder. No interactive map exists in this component; do not add layers, filters, ward counts, linked outbreaks or geography as part of a style task. |
| 6.4 Germ Detective | `frontend/components/GermDetective.jsx`, relevant `components/germ-detective/*.jsx`, `frontend/css/germ-detective.css`, detective page if needed | Harmonize its own header and explicit styles. Preserve the single accessible page h1, safety/triage copy, input/follow-up/result states and API request shape. No changes to frozen extraction or state rules for visual convenience. |
| 6.4 Symptom Watch | `components/surveillance/SurveillanceDashboard.jsx`, `SymptomSnapshot.jsx`, `SymptomDistribution.jsx`, `SurveillanceTrend.jsx`; `surveillance.css`; page if needed | Presentation only: retain latest-window defaults, shared navigator, crosshair, series toggles and observed-only hollow markers. Do not conflate page filters with chart display windows. |
| 6.4 cohort presentation | `components/surveillance/CohortOutcomes.jsx`, `CohortSummary.jsx`, `CohortVisualization.jsx`, `CohortOutcomeTable.jsx`, `CohortSankey.jsx`; `cohort-outcomes.css` | Preserve actual backend categories, proportions, exact counts, null Untested ascertainment and one flow-width scale. Keep functional Sankey/table alternatives. No frontend reclassification. |
| 6.5 documentation/evidence | New `docs/surveillance/phase-6-review.md` and `phase-6-evidence.json`; approved screenshots/diagrams; current README | Record exact changed files, regressions, data reconciliations, accessibility tasks and limitations, reproducibility evidence and portfolio narrative. No automatic release/deployment. |

**Preserve by default:** `frontend/lib/api.js`, `useResearch.js`, `lib/cohort-outcomes.js`, `lib/surveillance.js` counting/selection semantics, `components/germ-detective/state.js`, all production routers/repositories/surveillance services, dependency/configuration files, datasets and frozen/offline research code/results. A helper may receive a narrowly scoped presentation addition only when approved and tested; it must not alter its existing calculation behavior.

**Do not rename files/classes simply to remove the word “cartoon.”** That would enlarge the diff without delivering the requested visual improvement. Extract a new shared figure file only when at least two approved consumers have the same responsibility and semantics.

## 6. Refined Milestones and Expected Deliverables

| Gate | Deliverable | Measurable exit condition |
| --- | --- | --- |
| 6.0 | Approved design specification and feature matrix | Every existing route/control mapped; proposal distinguishes appearance from behavior; user selects the pilot and treatment of mascots/navigation/motion. |
| 6.1 | Reliable baseline checks | Loading/error content cannot satisfy the successful Explorer layout assertion; delayed success, failed fetch, effect cleanup and state transitions are tested. Native viewport evidence remains separate from mocked-observer tests. |
| 6.2 | Methods/provenance guide | Every Research Lab figure has a traceable source record and clear units/date/availability definitions. No API change required. Optional 6.2B typing receives separate authorization and compatibility tests. |
| 6.3 | Isolated Explorer visual pilot | No computed-style or behavior change outside the pilot root in reference pages; retained numeric values and table rows reconcile; required viewport/accessibility tasks pass or have explicit blockers. User reviews pilot before global rollout. |
| 6.4 | Per-page migration batches | Existing task matrix passes for each migrated page and shared-shell change; no protected source/hash change, new request pattern or scientific-definition drift. |
| 6.5 | Final English portfolio and verification package | Fresh checks, source reconciliations and accessibility evidence recorded; all remaining limits explicit; user reviews the result before any separate deployment request. |

Recommended order within 6.4: shared shell/global styles as one explicitly cross-page batch, then Home, Tracker, Map, Detective, Surveillance/cohort, and remaining Research sections. Reorder for risk if the feature matrix justifies it. Do not infer that “pilot approval” authorizes every later batch.

## 7. Risks and Mitigations

| Risk | Impact | Mitigation / stop condition |
| --- | --- | --- |
| Global token or Shared chart change leaks beyond the pilot | All pages change despite a narrow review. | Scope the pilot; compare reference computed styles and screenshots outside it. Treat shared shell changes as a cross-page batch. |
| Minimalism hides scientific context | Unknown evidence looks like a confirmed zero or clinical finding. | Keep synthetic status, units, coverage and date basis near results; provide methods/provenance disclosure and exact tables. Reject a design that removes essential qualifiers. |
| “Better-looking” chart changes the statistic | False trend or altered cohort outcomes. | Slice existing values only; no interpolation, re-averaging, dropped missing dates, merged categories or changed denominators. Stop on a source reconciliation mismatch. |
| Rounded ticks misrepresent discrete counts | Duplicate labels or false visual precision. | Generate appropriate tick positions as well as formatting. Raw counts use meaningful integer ticks; averages/correlations may legitimately be fractional. Full values remain in tooltips/tables. |
| Optional schema validation changes the wire response | Fields disappear, numbers are coerced, errors/status codes drift. | Separate scope; compare valid payloads structurally before/after, preserve extras and nulls; do not use a dumping step that drops keys. Any contract change stops the task for review. |
| Navigation simplification breaks deep links | Existing pages become difficult to reach. | Keep all route paths and active-link normalization; test direct load, reload, back/forward and keyboard links. Avoid a new hidden menu by default. |
| CSS-only focus/target regressions | Minimal controls become inaccessible. | Test actual focus visibility, hit areas, table scroll, screen reader and zoom; don't use low contrast or icon-only controls without names. |
| Stale async UI or duplicate fetching | Chart/table mismatch during fast selection. | Reuse existing request helper/hooks; test rapid selection and unmount; no data request from purely presentational components. |
| Frozen result corruption | Invalid research claims and loss of reproducibility. | Before/after hashes and all reproduction checks; never edit/generate frozen artifacts to make a design fit. |
| Huge migration diff | Hard-to-review bugs and accidental behavior changes. | One approved responsibility per batch; keep reference evidence and a known-good worktree snapshot. No opportunistic renaming/refactoring. Revert only the agent's scoped batch after approval, never unrelated work. |

## 8. Testing Strategy and Acceptance Criteria

The accepted Phase 5.6 evidence records 458 backend tests, 51 frontend unit tests and nine mounted checks. Those are a historical baseline here, **not newly rerun results** in this planning review and not a coverage percentage. Expected totals can increase; preserve every existing meaningful assertion.

For an approved implementation, run the full backend suite, frontend suite, production export and relevant mounted checks after substantive batches. At a final gate run all four research reproduction checks and compare protected hashes. Record command, working directory, exit code, counts, browser and limitations. Do not require a full build for each text-only caption edit when a narrower check establishes its correctness.

Mandatory final evidence:

- **Protected boundaries:** zero changed frozen/data/coverage/research/practice bytes; exactly the approved configuration/API behavior; no dependency addition without separate approval.
- **Data agreement:** source arrays and counts remain structurally/numerically identical. DOM text matches the documented presentation formatter, rather than using an arbitrary tolerance to excuse count differences. Every proportion retains numerator and denominator; null remains unavailable and genuine zero remains zero.
- **Routes/tasks:** six current destinations remain functional; all five research API section choices, surveillance/date/visit/cohort filters, shared trend interaction, Detective state flow and the existing map placeholder have a recorded task result. `.html`, canonical route and trailing-slash navigation remain compatible with the supported host, without changing export configuration.
- **Research compatibility:** preserve the existing 31-series, 60-baseline, 10,440-lag and 176-anomaly source census and all section-failure/provenance regressions. These are evidence-census expectations for the fixed bundle, not new epidemiological metrics.
- **Chart edge cases:** empty points, all-null, all-hidden, zero, one point, gaps, negative/normalized axes where applicable, series restore, crosshair/window changes and observed-only evidence have direct assertions. Unknown values never become zeros for presentation.
- **Request behavior:** no additional fetches caused solely by window slicing/legend toggling; configured origin and request-ID/error paths retained. A true research-parameter change may trigger its existing endpoint request.

### Accessibility and mobile validation

Test emulated widths **320, 375, 390, 430, 768, 1024 and 1440px** on every migrated route, not only the pilot. The page must fit without unexpected horizontal document scrolling; a named local table/Sankey scroll region is acceptable. Record viewport separately from fixed-container measurements and physical device dimensions.

Proposed measurable design gates: ordinary text contrast at least **4.5:1**, large text **3:1**, essential graphical marks/control boundaries **3:1** against their actual adjacent backgrounds; no color-only distinctions. These are project acceptance targets, not a claim that meeting these few checks establishes WCAG compliance. Verify declared colors numerically and rendered focus/selected/disabled contexts separately. Quiet grid lines need not compete with the evidence; essential series still must remain discernible.

Prefer **44×44 CSS px** interactive targets or equivalent non-overlapping padded activation areas, including legend/navigation controls. Small visual range thumbs must have a usable activation area and keyboard alternative; don't claim this target based solely on the painted circle. Compact spacing must not reduce usability.

Keyboard task sheet: skip link → navigation → filters → Apply/retry → legends → date/range controls → table disclosure/scroll region → provenance. Verify visible focus, no traps, logical order, Escape/focus return for any optional menu, unique names and selected/pressed state announcements. Pointer/touch tooltips must have an equivalent keyboard path and must not prevent page scrolling. Preserve the meaning of hollow observed markers and synthetic notices without relying on color.

Test 200% and 400% zoom, text spacing and reduced motion. Conduct and record at least one actual screen-reader task pass covering headings, form labels, error/status, chart alternative and table headers. If the tool/device is unavailable, record that gate as incomplete and seek explicit acceptance rather than asserting compliance. Physical touch-device validation is a separate result; browser emulation alone cannot establish it. A full conformance or clinical certification is outside this plan.

## 9. Phase 5.6 Technical Debt Plan

| Debt | Required handling in the reviewed plan | Optional implementation / closure |
| --- | --- | --- |
| R7 residual layout-test weakness | Address before trusting layout tests during migration, proposed 6.1. Preserve existing direct lifecycle/marker checks. | State-based wait with a bounded failure, loaded figure/table assertion, known failed request, actual ResizeObserver/viewport pass. A new test library is not assumed. |
| R8 broad payload/method contracts | Maintain current limitations; document schemas, source identity, methods and parameter relevance in 6.2. Reassess before new artifacts/consumers. | Separate 6.2B internal validation after explicit approval. No public contract or data change. Never close R8 solely because more generic tests pass. |
| R9 mobile density/ticks | Review in the visual pilot and retain exact tables/smoothing. Document any remaining density limit. | Shorter unit-aware ticks and optional Explorer-only display windows in 6.3. Select a default after representative comparisons; do not assume the existing surveillance 30-day policy applies to all research axes. |

R8 and R9 remain acceptable deferrals for the frozen synthetic prototype, as accepted in Phase 5.6. The new aesthetic direction is not authorization to change their semantics. R9's window changes must explicitly reconcile selected dates, axis labels, table scope and tooltip data, including empty windows and windows containing only unavailable values.

## 10. Deliverables, Learning and Approval Boundary

The companion [English learning guide](phase-6-learning-guide.md) explains the current request lifecycle, proposed presentation changes, token migration, chart semantics, contract validation and test patterns using actual project files. It includes independent practice exercises that do not edit frozen records.

This review adds only `phase-6-roadmap-review.md` and `phase-6-learning-guide.md`. The original roadmap, source, configuration, datasets, accepted evidence and research artifacts remain unchanged. No tests/builds were rerun merely to repeat the accepted results; this pass verifies the plan and documentation against source structure and checks file preservation. A review-start SHA-256 snapshot confirms all 982 existing files under backend/frontend/docs remain byte-identical (dependency/build/cache directories excluded). Local document links and English-only text were checked for both new documents.

**Recommended first approval:** milestone 6.0 documentation/design specification and baseline definition only. Approve 6.1 test changes, 6.2 documentation/optional validation, and 6.3 pilot source changes as explicit subsequent scopes. This recommendation is not an implementation permission request hidden inside the review: no Phase 6 implementation begins until the user explicitly approves it.
