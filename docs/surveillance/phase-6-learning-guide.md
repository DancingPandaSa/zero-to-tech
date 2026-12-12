# Phase 6 — English Learning Guide

Planning companion to the [detailed roadmap review](phase-6-roadmap-review.md). Examples explain proposed patterns; no example in this guide has been implemented as Phase 6 code. The user accepted Phase 5.6; all validated scientific behavior remains the baseline.

## 1. What Changes, and What Stays Scientifically Fixed?

A research platform has at least three different kinds of truth:

1. **Source evidence:** encounters, symptoms, laboratory revisions and feed coverage, with explicit dates and identifiers.
2. **Analytical results:** validated counts, denominators, baseline comparisons, lag correlations and controlled benchmark outcomes.
3. **Presentation:** the title, line style, axis ticks, chosen display window, tooltip and data table.

Phase 6 proposes changes mainly to the third layer and to documentation/tests. A thinner card border is presentation. Changing which patients enter an ILI denominator is an analytical change and is outside the visual redesign. A polished editorial layout must make these layers easier to inspect, not blur them.

Also distinguish a planned feature from an implemented one: the current `InfectionMap.jsx` renders an empty-state placeholder. A more scientific visual frame does not make it a working surveillance map. Implementing map data and interactions would require a separate approved feature scope.

## 2. The Existing Frontend-to-Artifact Lifecycle

For Research Lab, the actual flow is:

```mermaid
flowchart TD
    Page[app/research/page.jsx] --> Lab[ResearchLab.jsx: section and catalog]
    Lab --> Explorer[DataExplorer.jsx: selected series]
    Explorer --> Hook[useResearch: request state and stale-result guard]
    Hook --> Client[lib/api.js: getResearchLab and request]
    Client --> Router[routers/research_lab.py: query validation]
    Router --> Service[research_lab_service.response: select existing results]
    Service --> Repo[research_lab_repository: validated snapshot and digest]
    Repo --> Artifact[Frozen JSON artifacts and manifests]
    Service --> Envelope[JSON data, request ID and provenance]
    Envelope --> Render[ResearchChart, Table and Provenance]
```

`app/research/page.jsx` composes the heading and ResearchLab. `ResearchLab.jsx` loads the catalog and selects Explorer/Baseline/Time Machine/Anomaly. `DataExplorer.jsx` stores a selected series identifier, such as `symptom.fever.patients`, then calls `useResearch("explorer", {series})`.

`useResearch.js` maintains loading/result/error state. Its effect uses a 120 ms timer and an `active` flag. Cleanup cancels the timer and prevents an older result from updating a no-longer-active selection. That flag does not necessarily cancel a request already sent; do not confuse stale-render protection with network cancellation.

`getResearchLab` validates the section name, encodes parameters with `surveillanceQuery`, and shares identical in-flight requests. The shared `request` constructs the configured URL, sends X-Request-ID and normalizes network/API errors. The map is cleared when a request settles, so it is not a persistent cache of historical research responses.

FastAPI's router validates the allowed section and LabQuery parameters, retrieves the request ID from middleware and calls the service. The service selects source results; it does not run a model or fit a detector. The repository reads allowlisted files, validates hashes and caches the parsed result with provenance. The response gives the frontend the data and scientific context to render.

**Why this matters for Phase 6:** a new caption or cleaner card receives this same response. It should not call `fetch` again, import raw research files into React or introduce another statistics implementation.

## 3. GET Parameters Are Selections, Not New Measurements

An existing example is:

```text
GET /api/research/lab/explorer?series=symptom.fever.patients
```

The path chooses Explorer; the query selects a known series. For Baseline, `window` and `multiplier` select existing experimental records. For Time Machine, lag, mode and date basis choose existing comparisons. A GET selection should not mutate the data or start a research training/generation task.

The catalog supplies valid choices, and `selected` in the service rejects unknown identifiers. User text does not become an arbitrary file path. Keep this allowlist boundary while changing navigation or controls.

A proposed **display window** is different: React may show a subset of already returned calendar points without changing the API selection. Hiding a legend series is also presentation state. Neither should silently change cohort inclusion or issue a new data request merely to change the visible area.

## 4. Next Pages, Client Components and Static Export

The `frontend/app/` pages compose route content. Components that use interactive state/effects, such as ResearchLab and SurveillanceDashboard, are client components. Global layout owns document landmarks and the shared header/footer.

`frontend/next.config.mjs` currently uses `output: "export"`: the build produces static page assets. The browser can still call the separate FastAPI service through the configured public API URL. This architecture does not require a server-rendered data request for a visual redesign.

`NEXT_PUBLIC_API_URL` is browser-visible build configuration, not a secret. Keep credentials out of public variables. `next start` is not the serving workflow for this static export; use the project's documented development/static-host workflow. URL rewriting and CORS are deployment concerns, not solved by changing a card component.

The existing `Nav.jsx::isCurrent` treats `/map`, `/map/` and `/map.html` as the same active destination. A minimal navigation redesign must retain that behavior even if the icons, spacing or typography change.

## 5. Design Tokens Are an Interface Between Design and Code

`frontend/css/tokens.css` already defines roles such as surface, ink, alert, focus-related colors, line widths, shadows and typography. Components refer to these roles so one design decision can stay consistent across pages.

That is also why changing one global token can be risky. `app/layout.jsx` imports shared styles for every route. Detective's `--gd-*` aliases often point back to the global roles. Updating a border or font globally can alter pages that were not part of a pilot review.

The proposed safe pattern is a temporary **scoped pilot root**: override approved presentation roles inside one Research page wrapper, verify the pilot, then migrate the shared system in a reviewed cross-page batch. This is ordinary CSS scoping, not a new theme engine or persisted user preference. Do not leave two independent token systems growing indefinitely.

Keep semantic data colors separate from decorative surfaces. An orange pathogen mark must remain distinguishable and sufficiently contrasting even when pastel fills disappear. Removing a heavy shadow must not remove visible keyboard focus.

## 6. State Ownership Prevents Filter Confusion

State should live in the nearest component that must coordinate it:

| State | Current / proposed owner | Meaning |
| --- | --- | --- |
| Research section | `ResearchLab.jsx` | Which scientific tool is open. |
| Research series/experimental selection | Explorer/Baseline/Time/Anomaly component | Which existing API result is requested. |
| Research chart selected point / hidden series | `ResearchChart` currently | Inspection and display; no counting change. |
| Shared surveillance window and active date | `SurveillanceDashboard.jsx` | Coordinates two trends with one navigator/cursor. |
| Cohort query | `CohortOutcomes.jsx` with its applied page scope | Backend patient selection with its own dates/as_of/follow-up meaning. |
| Optional Explorer display window | Explorer-level presentation state | A view of already returned evidence; not a cohort filter. |

Do not create duplicate copies of the same applied date range in every child. Conversely, do not force unrelated dates into one global variable: visit date, specimen date, snapshot cutoff and display window have different meanings.

If a display window changes, the selected point must still refer to a visible date, or be deliberately clamped/reset with coherent tooltip/table labels. An old numeric index can point to a different day after slicing; tests should catch that. A global state library is not required to solve this local ownership problem.

## 7. Charts Must Preserve Scientific Meaning

`lib/research-lab.js::researchPath` starts a new SVG subpath after a null/undefined value. Connecting across the gap would imply evidence that does not exist. `researchNumber` displays unavailable values as N/A while preserving numeric zero.

Four examples:

- Complete count `0`: supported zero observations; render zero.
- Complete count `null` with observed evidence: complete total unavailable; do not plot the observed count as a complete connected line.
- Rate numerator `0`, denominator `0`: an undefined rate, not 0%.
- Seven-day average unavailable because one required day is unsupported: retain the gap; do not recalculate an average of the remaining six days in React.

SVG paths, axes and labels are presentation geometry. In `Shared.jsx`, the visible-series set determines the displayed paths/domain; primary detection markers must disappear with that series and stay clipped to the plot. An empty state needs a stable observer host across React transitions. These were fixed in Phase 5.6 and must remain tested during the redesign.

### Tick labels are not data points

Rounding five tick labels independently can produce duplicate labels, such as two ticks both reading `2`. Choose appropriate tick positions and labels together. Whole daily patient counts can use integer ticks. Rolling averages and correlation coefficients legitimately need decimals. A normalized Time Machine overlay is not a patient-count axis even when the source was a count.

A proposed small axis-format option should express the actual display unit. It should not infer mathematics from a long title string or round the underlying API values. Preserve the existing full-value formatting in tooltips/tables unless a separately reviewed presentation change is approved.

### Exact tables and figures must share the same selected evidence

For a windowed chart, label whether its nearby table shows the same window or the full source period. Both are possible, but the scope must be explicit. Compare original source values before display formatting; compare DOM text with the expected formatter. Do not use a loose numeric tolerance to excuse an incorrect integer count or denominator.

## 8. Backend Schemas and R8

Pydantic currently validates LabQuery and the response envelope. `LabResponse.data` permits general JSON. This flexibility avoids duplicating every historical artifact schema, but it provides weaker protection against a future malformed section payload.

The recommended first action is documentation: describe each stable section's fields, nullability, units and source identity. **Optional future internal validation** can then check a bounded shape without changing the API.

Be careful: validating and dumping through a new model can silently remove extra fields, add defaults, coerce strings to numbers or change null behavior. That would be a contract change even if the code looks cleaner. A compatibility test should compare valid public response structure and numbers before/after, excluding nondeterministic request IDs where appropriate. Malformed internal artifacts must follow the approved error envelope rather than leaking private file paths or silently using zero.

SOLID does not demand a new class for every JSON object. Add the smallest meaningful validation where it protects an actual consumer. No public schema or router change is automatically authorized by this learning example.

## 9. Provenance, Hashes and Caches

A SHA-256 digest identifies bytes. If the API returns cached data but hashes a newer on-disk file independently, those two claims can disagree. Phase 5.6 fixed that by caching the parsed data with the digest validated for the same byte read.

`research_lab_repository.py` keys snapshots by dataset root/artifact identity and exposes explicit cache reset. Warm responses may retain a previously validated snapshot with its original digest. Loading a replacement requires the documented reset/restart boundary; there is no supported atomic hot-swap across concurrent workers.

The current general `metadata.version` is an integration alias, not automatically a unique source-bundle content ID. Explain both in the UI/docs: the alias describes an integration contract; artifact names and digests identify returned source evidence. A checksum comparison supports integrity and reproducibility, not clinical validity, secure signing or proof of independent historical research decisions.

## 10. Testing That Establishes Something Useful

The accepted test totals are not a scientific quality score. Tests need a failure condition tied to the responsibility being changed.

The residual Explorer layout test currently waits a fixed 180 ms, then checks width. If the component were still showing a loading panel, width could pass. The proposed correction is a bounded wait for an explicit loaded chart/table, then a size assertion; separately force a failed request and verify the error. Sleeping longer does not fix the logic of that assertion.

Use three complementary levels:

1. **Pure helpers:** null path breaks, display-window boundaries and unit-aware tick formatting; fast Node tests without a browser.
2. **Mounted components:** actual React transitions, legends, tables, loading/error states and cleanup. The existing test-only Next/React bundle needs no new dependency. Its observer adapter does not prove native resize behavior.
3. **Real browser tasks:** native resize, keyboard, pointer/touch behavior, focus, scroll and page navigation, plus actual API integration. Emulated viewport tests are not physical-device tests and do not substitute for a screen reader.

Backend source-census tests protect fixed research values. Research `--check` commands reproduce existing outputs without writing them. Keep these separate from visual screenshots: a screenshot cannot prove correct denominators or cache provenance, and passing pytest cannot prove a tooltip is keyboard usable.

## 11. Accessibility as an Engineering Task

Use semantic HTML before inventing interaction: real buttons for actions, labelled selects/ranges, links for navigation, headings in order and properly headed tables. `StatePanel` already distinguishes status from alert; preserve that when changing its visual design.

Every chart should have a useful accessible description and exact table alternative. Legends need stable names and pressed states. Tooltips need an equivalent keyboard path; constant hover announcements should not overwhelm assistive technology. A thin, minimalist focus outline must still be visible against adjacent surfaces.

The reviewed plan proposes contrast/target-size/zoom gates and actual task checks. Record the screen reader/browser/device and the tasks completed. If VoiceOver or a physical device was not used, say so. “Has ARIA attributes” and “fits in a screenshot” do not establish complete accessibility compliance.

## 12. Independent Practice Without Touching Frozen Work

These are optional learning exercises, not instructions to run or install anything now. Use a separate scratch copy or approved practice directory later; preserve existing practice files and source artifacts.

1. Trace `series=symptom.fever.patients` from DataExplorer to the Python repository on paper. List each function's input and output and identify where a request ID is created.
2. With a toy array `[0, null, 2]`, sketch an SVG path that preserves the gap. Explain why an interpolated line tells a different story.
3. Slice a toy sequence of dated observations without recalculating them. Check a one-date window, an empty window and a selected date outside the new window.
4. Compare a pure integer-count tick scale with a correlation scale. Keep the data array unchanged and explain why the axis labels differ.
5. Sketch loading, loaded, unavailable and failed-request states. Design a test that cannot pass by accidentally observing the wrong state.
6. Draw a figure-caption contract with only title, unit, date basis and source reference. Explain why it should not receive a fetch function or patient-counting rule.
7. Explain the project to a healthcare data-engineering reviewer: source grain, identifiers, revisions, independent coverage, provenance, reproducibility and limits. Explain the full-stack part separately: validated API, request/error handling, React state, accessible figures and regression evidence.

The learning goal is to make each responsibility understandable and testable. Phase 6 implementation begins only after explicit approval of a bounded scope.
