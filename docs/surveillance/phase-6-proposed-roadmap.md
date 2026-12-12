# Phase 6 — Proposed Scientific Research Platform Roadmap

Status: **proposal for approval; no Phase 6 implementation authorized or begun.** Prepared December 8, 2026, Asia/Taipei.

## 1. Authority and Objective

The user confirmed during the acceptance review that no Phase 6 plan is currently approved. The Phase 6 section in `docs/germ-lab/roadmap.md` is a historical reference, not a current requirements baseline. Its optional datasets, new pages, infrastructure and dependencies are not carried forward automatically.

The newly requested planning direction is to evolve Germ Lab into a mature, minimalist scientific research platform, combining Linear-inspired restraint with Scientific Editorial principles. Improve consistency and portfolio readiness while making evidence, methodology and limitations easier to inspect. This is a presentation, documentation and engineering-quality proposal, not a new statistical research program.

## 2. Requirements Versus Recommendations

| Status | Requirements / decisions |
| --- | --- |
| Existing approved boundaries, still binding | Preserve functionality, routes, API contracts, metric definitions, source datasets, coverage metadata, research results and frozen v4. Keep synthetic/experimental distinctions and null/zero semantics. No unvalidated prediction or individual disease-risk claims. |
| User-confirmed objectives for this proposal | Minimalist scientific identity; simpler navigation, typography, cards and charts; consistency across existing pages; stronger transparency, provenance, methodology and reproducibility; healthcare data-engineering/full-stack portfolio readiness; evaluate Phase 5.6 Low debt. English website and technical documentation. |
| Recommendations awaiting implementation approval | Specific tokens/fonts/layouts, visual migration sequence, chart display windows, schema-validation work, documentation placement, usability acceptance thresholds and any removal/repositioning of decorative elements. |
| Not authorized | Source implementation, dependency installation, commit/push, deployment, new research models, live feeds, new public datasets, authentication or a framework rewrite. |

No mockup in this proposal constitutes approval to replace the Rubber Hose/RicoUI presentation immediately. The present design remains unchanged until a scoped migration is approved. Historical documents should remain traceable; an English current guide can supersede a historical non-English document without rewriting frozen history.

## 3. Proposed Visual Direction

**Linear-inspired minimalism:** restrained color, consistent spacing, compact navigation, clear controls and less ornamental chrome. **Scientific Editorial:** strong typographic hierarchy, figure captions, explicit units/denominators, readable methods and limitations, and source references close to the evidence. These are design principles rather than a copy of another product's interface or a claim of affiliation.

| Element | Proposed treatment | Preservation criterion |
| --- | --- | --- |
| Identity | Keep Germ Lab name; use a calm wordmark and reduce repeated decorative heroes. Consider mascots as a small supporting identity element rather than the dominant content. | Do not remove guidance, error/empty explanations or interactive functionality with the illustration. Mascot prominence is a review decision. |
| Surfaces | Warm near-white canvas, neutral panels, subtle dividers; reduce heavy outlines, offset shadows and saturated card fills. | Reuse/adjust shared design tokens after approval; no per-page palette duplication. Maintain visible focus and adequate contrast. |
| Typography | System sans for interface and data, tabular numerals; optionally a browser-available editorial serif for a limited title treatment. No font downloads/dependencies required by default. | Clear heading hierarchy, legible body text at mobile widths, English labels, scientific units and symbols intact. |
| Cards | Reserve bounded cards for groups that need comparison or action; use compact metric rows/definition lists elsewhere. | Retain all current metrics, comparisons, unavailable explanations and denominators. No miniature chart proliferation. |
| Charts | Quiet grids, stable semantic colors and solid/dashed styles; concise tooltips; descriptive titles/captions and exact tables. | Actual API values, gaps, observed-only evidence and experimental annotations remain distinguishable. Never smooth or merge source categories for aesthetics. |
| Motion | Restrained transitions; review existing number animation rather than introducing new effects. | Preserve functionality and respect reduced-motion preferences; any animation change is an explicit design choice. |
| Research context | Compact visible context: synthetic status, date basis, snapshot/as_of and coverage; detailed provenance/methods in consistent disclosures. | Scientific limitations stay discoverable and are not hidden behind decorative simplicity. |

Pathogen colors retain their meaning: COVID-19 green, Influenza A orange and Influenza B darker orange, differentiated by labels and styles. The Phase 5.6 darker orange is a useful candidate, not an automatic site-wide token change; recheck every proposed background and selected/disabled state.

## 4. Information Architecture and Page Scope

Start with all existing routes and functions, including `/`, `/dashboard`, `/detective`, `/map`, `/surveillance` and `/research`. Record current navigation and deep links before changing presentation. A restrained top bar with existing destinations is the default recommendation; visual grouping and a mobile menu can be reviewed without renaming/removing routes or hiding functions behind a new information architecture.

| Page | Proposed focus | Required unchanged behavior |
| --- | --- | --- |
| Home | Concise project purpose, evidence-first entry points and a portfolio case-study summary. | Existing destinations remain reachable; claims accurately describe a synthetic educational project. |
| Virus Tracker | Consistent filter row, compact metrics and clearer figure captions. | Test-item positivity and first-positive counts remain distinct; existing dates/filter behavior and data source remain. |
| Germ Detective | Clear form/result hierarchy, less ornamental framing. | Frozen extraction, safety guidance, follow-up/state behavior and existing service contracts remain intact. |
| Infection Map | Consistent legend, filters, map frame and explanatory context. | Synthetic locations, ward counts and existing interactions remain; no new geographic or transmission inference. |
| Symptom Watch | Harmonize snapshot, distribution, shared trends and cohort outcomes. | Keep Phase 3.1 shared navigator/crosshair behavior, observed evidence, Phase 4 cohort definitions and Sankey conservation. Aesthetic migration must not redesign their semantics. |
| Research Lab | Pilot the new editorial figure system and transparency disclosures. | Retain all four sections, parameter choices, source results, null/zero behavior, independent availability and exact data tables. |

New About/Ask pages, a sidebar, renamed destinations or route consolidations are not assumed. Prefer using existing Home/README/current documentation for portfolio context before proposing another page.

## 5. Proposed Milestones and Review Gates

These milestone numbers are a new proposal, not previously approved phases. Each ends with reviewable evidence and explicit permission to proceed.

| Milestone | Objective and deliverables | Dependencies | Acceptance / stop gate |
| --- | --- | --- | --- |
| 6.0 — Scope and design baseline | Inventory pages, controls, figures and tokens; feature/contract preservation checklist; desktop/mobile reference captures; one written style specification and representative static design proposal. | Accept Phase 5.6 with recorded Low debt; approve design direction and pilot scope. | User approves visual specification, retained functionality and pilot page. No implementation before this approval. |
| 6.1 — Verification foundation | Strengthen loaded-state layout assertions, document browser test execution, establish chart/table/null and route baselines; prepare accessibility task checklist. | Approved testing-only scope; existing tooling. | Tests demonstrably fail for the targeted condition; loaded/error states cannot masquerade as a layout pass. Record native viewport/keyboard checks separately from component adapters. |
| 6.2 — Research transparency | Current English guide to methods, data lineage, snapshot provenance and reproduction; source-to-figure map; review stable internal section validation for R8. | Known artifact contracts and approved documentation/validation scope. | Existing wire payloads and numerical outputs unchanged; exact source identity is distinguishable from integration version aliases; each experimental metric has date basis, numerator, denominator and limitations. |
| 6.3 — Research Lab visual pilot | Apply approved tokens/components to one bounded section first; compare before/after; propose R9 display-window and tick refinements using existing evidence. | Approved visual specification, 6.1 baseline, section-specific sign-off. | User reviews desktop/mobile pilot. Exact values, gaps, marker behavior, API selections and tables match; no change to counting or research results. |
| 6.4 — Controlled cross-page migration | Migrate shared shell and remaining pages one at a time using the approved pilot conventions; maintain a feature matrix. | Pilot accepted; per-page behavior mapped. | Every page retains its original workflows and deep links; no cross-page token regression; regression/build and targeted source checks pass at each bounded change. |
| 6.5 — Portfolio and acceptance | English case-study narrative, architecture/data-flow diagram, reproducible run guide, known-limitations record and final UI/accessibility evidence. | Cross-page migration accepted; evidence verified. | Clear healthcare data-engineering/full-stack story supported by actual files/tests. Explicitly distinguish synthetic experiments from clinical validation. User signs off before any separate release/deployment decision. |

The testing, documentation and pilot work can be scoped smaller before approval. Do not use a visual redesign as a reason to rewrite backend architecture, change research methodology or extract a large generic chart framework.

## 6. Deferred Low Findings: Proposed Treatment

### R8 — Broader contract protection

Current impact is future artifact-shape drift and generic method metadata, not demonstrated corruption of the frozen results. Deferral is acceptable while bundles are fixed, hashes are verified and the existing source census is retained. Reassess before introducing new artifacts, API consumers or schema versions.

Proposed action: document stable section shapes and method references first. If approved, introduce narrow internal validation for existing shapes without changing the public JSON contract. Add null/unavailable and malformed-shape cases; retain the same numbers, selected parameters and error/request-ID behavior. Do not silently add/rename response fields or reinterpret the existing version alias. Any external contract evolution requires a separately approved compatibility plan.

### R9 — Mobile figure density

Current impact is difficult scanning of a full 183-day daily line and fractional count ticks. Deferral preserves numerical integrity but weakens the scientific reading experience. Reassess during the Research Lab pilot.

Proposed action: review bounded display windows and concise unit-aware ticks using the existing API response and already precomputed daily/rolling values. Display slicing must remain separate from cohort selection and data aggregation. Decide the initial window after comparing representative sparse, missing and complete series; do not assume the existing Symptom Watch 30-day default automatically applies to every Research Lab figure. Preserve exact tables, visible missing-data gaps, calendar dates and accessible controls.

### R7 residual test strength

Replace fixed waiting as a success criterion with explicit loaded chart/table assertions and a failing-fetch case in the approved testing milestone. Keep checks for empty-to-populated lifecycle, hidden markers, stable styles, true zero and null paths. Record the observer adapter's limits; it is not a native resize or screen-reader audit.

## 7. Research Methodology and Data Requirements

Phase 6 proposes **no new statistical method or model**. Its research-methodology work is documentation, traceability and faithful presentation of existing Phase 5.1–5.4 methods. Continue to distinguish descriptive summaries, retrospective correlation, controlled anomaly experiments and prediction. Never upgrade synthetic reproducibility or a polished interface into clinical validation.

Use the existing approved datasets, independent coverage manifests and frozen artifacts. Do not regenerate source data, improve correlations, infer patient linkage from daily aggregates, calculate individual risk or introduce real patient information. Preserve visit, onset, specimen, result and availability semantics; historical as_of behavior; revisions; right-censoring disclosures; incomplete follow-up; observed versus complete evidence; and all approved numerators/denominators.

A source-to-figure record should identify the endpoint/selection, artifact digest, date basis, unit, denominator, presentation transform and exact table alternative. Existing Time Machine display normalization must remain labelled and distinct from raw tables or leakage-free backtesting. No additional external data or licensing work is required by the proposed base scope.

## 8. Architecture and Dependencies

Keep FastAPI routers/schemas/services/repositories and the offline research boundary. Keep frontend requests in the shared API client with environment configuration, request IDs and standard error handling. Patient counting and classification remain backend responsibilities; frozen precomputed research remains offline. Presentation may format and slice values, not refit methods or change aggregation.

Reuse the installed Next/React stack, current chart/SVG conventions and shared design tokens. Consolidate only demonstrably repeated presentation patterns while migrating actual pages. Avoid speculative abstractions, parallel design systems, duplicate filter state and a new chart library by default. A new dependency, contract change, dataset version or deployment mechanism needs a separate decision.

The validated cache/provenance pairing and explicit process reset policy remain in force. New visual code must not trigger research execution or bypass artifact validation. No persistence/database/authentication migration is implied.

## 9. Testing and Acceptance Strategy

Maintain current regression coverage rather than treating exact test totals as an unchanging target. New tests should cover new risk, and no existing assertion may be weakened to make a redesign pass.

Proposed gates for an approved implementation:

1. Backend regressions, frontend tests, production build and all four research `--check` commands pass; protected hashes remain unchanged.
2. API-to-figure/table reconciliation for representative selections, including null, genuine zero, partial/unknown coverage, revised evidence and incomplete follow-up; no altered denominator or category conservation.
3. Existing routes, filters, shared trend behavior, cohort flows, detective state transitions and map interactions remain functional.
4. Test emulated 320, 375, 390, 430, 768, 1024 and 1440px widths; no unexpected page overflow. Tables may use clearly labelled local scroll regions. Record browser/version and distinguish physical-device testing.
5. Keyboard access, visible focus, accessible names, tooltip interaction, reduced motion, contrast, 200%/400% zoom and text spacing. Plan a real screen-reader check and record tool/device, tasks, failures and unperformed checks; do not claim compliance from screenshots alone.
6. Review scientific hierarchy and content consistency: figure titles/captions, units, snapshot dates, observed/unavailable labels, synthetic status and methodology links remain visible and understandable.
7. User reviews the pilot, each migration batch and final portfolio evidence before broader rollout. Deployment remains a separate approval.

## 10. Deliverables and Learning Objectives

Proposed deliverables are an approved visual specification, feature-preservation matrix, reusable token/component updates, per-page reviewed migrations, improved current English methodology/run documentation, a source-to-figure provenance map, targeted regressions, accessibility/responsive evidence and a final portfolio case study. None of these implementation deliverables has been started in this review.

Learning objectives: translate a design system into maintainable tokens; separate presentation from scientific calculations; trace a request through frontend/API/service/repository/artifact; distinguish availability and event dates; validate numerator/denominator and missing-data semantics; write meaningful component/contract tests; evaluate accessibility with actual tasks; and explain reproducibility, revisions and synthetic-data limits to a technical reviewer.

The portfolio narrative should show concrete engineering decisions and verified evidence, including a limitation or failed assumption and its correction. Avoid unsupported claims about impact, hospital deployment, clinical performance or independently validated prediction.

## 11. Known Limitations and Approval Decisions

A minimalist visual identity cannot fix data limitations, shared synthetic generation assumptions, autocorrelation, reporting delays or look-ahead bias. Scientific Editorial styling must not make experimental findings look clinically authoritative. Broad internal contracts and dense charts remain until their specific approved work is completed. Native/physical-device and assistive-technology evidence will depend on actual available testing resources.

Before implementation, approve or amend: this proposed scope and milestones; the pilot page/section; treatment of mascots, heavy outlines and animation; navigation presentation; R8 validation boundaries; R9 window/tick interaction; and the accessibility/release evidence required. Start with a bounded milestone rather than blanket approval for the whole redesign.

**Stop: this document is a planning/design proposal only. Wait for explicit user approval before writing Phase 6 source code.**
