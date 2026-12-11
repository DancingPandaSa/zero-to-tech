# Visual Pilot Stage 1: Scientific Minimalism

Status: **complete and verified, waiting for approval.** Nothing has been committed, pushed or deployed.
Stage 2 has not started.

Machine-readable evidence: [`evidence.json`](evidence.json). Screenshots: [`screenshots/`](screenshots/).
Learning guide (updated with the real code): [`../scientific-minimalism-learning-guide.md`](../scientific-minimalism-learning-guide.md), section 11.

---

## 1. Summary

| Area | Result |
|---|---|
| Scope | Tokens, typography and spacing foundation, global header and navigation (Menu button below 900 px), Virus Tracker page (page header, KPI strip, charts, filter, empty and error states). |
| Not touched | Symptom Watch, Germ Detective, Research Lab, Infection Map page content. Mascot and emoji component files still exist. |
| Data | Chart geometry, readouts, tooltips, tables and KPI numbers are identical to the baseline for three date ranges. |
| Other pages | Every element inside `<main>` on the other five routes has identical computed styles before and after, including after client-side navigation from the Virus Tracker. Only the global header changed, as approved. |
| Tests | Frontend 62/62 (51 existing plus 11 new), backend 458 passed, mounted research regressions 9/9, four research reproducibility checks PASS, build OK, `git diff --check` clean. |
| Existing work | All 11 uncommitted diffs from before the pilot are byte-identical. No Research Lab source file changed. Frozen v4 modules and manifests match. |

## 2. Changed files

New (9):

| File | Purpose |
|---|---|
| `frontend/css/scientific.css` | Scoped foundation: page base, `.gl-scope` typography, page header, KPI strip, panel, notes, scoped restyle of shared controls. |
| `frontend/components/PageHeader.jsx` | Eyebrow, h1, dek and meta line. |
| `frontend/components/KpiStrip.jsx` | Compact KPI strip (`<dl>`) and `SeriesSwatch` (line sample with colour and dash). |
| `frontend/components/Icon.jsx`, `frontend/components/icons.js` | Line icons as data plus one renderer. These replace the emoji in the navigation and the detective in scientific state panels. |
| `frontend/lib/pathogenSummary.js` | KPI grouping logic, moved unchanged out of `PathogenSummary.jsx` so it can be tested. |
| `frontend/lib/format.js` | `formatNumber`: the same output as `AnimatedNumber`, with `null` shown as "—". |
| `frontend/lib/chartTheme.js` | Chart colours copied from the tokens for SVG attributes. A test fails if they drift. |
| `frontend/tests/scientific-design.test.js` | Tokens, contrast, CVD separation, nav data, formatting, KPI figures, CSS scoping (11 tests). |

Modified (15):

| File | Change |
|---|---|
| `frontend/css/tokens.css` | Appended the `--gl-*` block. Existing tokens are untouched. |
| `frontend/app/layout.jsx` | Imports `scientific.css`. The document title comes from `siteData.title`. |
| `frontend/components/Header.jsx`, `frontend/css/header.css` | Text brand "Germ Lab", white header with a divider. |
| `frontend/components/Nav.jsx`, `frontend/css/nav.css` | Icon and label links, current-page underline. Below 900 px: a Menu button that closes on Escape (focus returns to the button), outside click, link choice and route change. |
| `frontend/data/siteData.js` | Title "Germ Lab" (decision 4). Nav icons changed from emoji to icon ids. Routes are unchanged. |
| `frontend/data/pageData.js` | Virus Tracker header wording (decision 3). `homeData` is unchanged. |
| `frontend/app/dashboard/page.jsx` | `.gl-scope` wrapper and `PageHeader`, mascots removed. |
| `frontend/components/BIDashboard.jsx` | Filter panel, KPI strip, chart panels, table panel. Range logic is unchanged. |
| `frontend/components/PathogenSummary.jsx` | Renders `KpiStrip` from `summarizePathogenGroups`. |
| `frontend/components/InfectionTrends.jsx` | Colours from `chartTheme`, 2 px lines, influenza dash `6 4`, flat bars with a top edge, direct end labels, flat tooltip, positivity first, scroll containers labelled. Every calculation line is unchanged. |
| `frontend/components/StatePanel.jsx`, `frontend/css/state-panel.css` | New `appearance` prop. The default `"cartoon"` keeps the other pages as they were. |
| `frontend/css/bi.css` | Rewritten and scoped to `.bi-dashboard`. The shared date-filter block is kept byte-identical (see section 5). |

Docs (this folder and the learning guide) are the only other additions.

## 3. Screenshots

| View | Before | After |
|---|---|---|
| Virus Tracker 1440 | `before-dashboard-1440.jpg` | `after-dashboard-1440.jpg` |
| Virus Tracker 768 | `before-dashboard-768.jpg` | `after-dashboard-768.jpg` |
| Virus Tracker 390 | `before-dashboard-390.jpg` | `after-dashboard-390.jpg` |
| Other widths (after) | | `after-dashboard-1280`, `-901` (full nav), `-899` (Menu), `-375` |
| Menu open | | `after-nav-open-899.jpg`, `after-nav-open-390.jpg` |
| States | | `after-state-invalid-1280.jpg` (start after end), `after-state-no-tests-1280.jpg` (day without tests) |
| Focus | | `after-focus-date-1280.jpg` (keyboard focus on a date input) |
| Unmigrated pages (header only) | `before-surveillance-1440`, `before-research-1440`, `before-index-1440`, `before-detective-390`, `before-map-390` | same names with `after-` |

## 4. Design tokens

All new values are in `frontend/css/tokens.css` under the `--gl-` prefix, so they cannot collide with the cartoon
tokens that unmigrated pages still use.

| Group | Tokens | Values |
|---|---|---|
| Surfaces | background, surface, subtle, accent-tint | #F7F8FA, #FFFFFF, #F4F5F7, #EEF2F6 |
| Text | text, text-secondary, accent | #20242C (15.5:1 on white), #6B707B (4.97:1), #355C7D (7.05:1) |
| Lines | divider (decorative), grid, input-border (inputs, zero line, chart boundaries) | #E4E6EB, #EDEEF1, #8A8F99 (3.25:1) |
| Pathogens | covid / covid-text, influenza-line / influenza-fill / influenza-text, influenza-b-line, tests | #5289D8 / #2F6DB5, #B87A3D / #D99A60 / #9A5B22, #7A4E9C (Stage 2), #C9D3DE |
| Symptoms (Stage 2) | fever, cough, throat, nose, headache, fatigue, breath | #870C62, #207582, #AC61CB, #2C3EA8, #664610, #03A14A, #20242C |
| Status | alert (alias of `--color-alert` #B3261E), alert-tint, warning(-tint), success(-tint) | #FCEEEC, #8A5A00 / #FDF6E7, #2E6B45 / #EDF6F0 |
| Type | font-sans (system UI), font-serif (headings), font-mono; sizes xs to h1 | 12, 13, 14, 16, 17, 22, 30 (KPI), 36 px |
| Space | space-1 to space-8 | 4, 8, 12, 16, 24, 32, 48, 64 px |
| Shape and motion | radius-control, radius-panel, radius-pill, border, border-control, focus-ring, motion, control-height, touch-target | 4 px, 6 px, 999 px, 1 px divider, 1 px input-border, 2 px solid accent, 120 ms, 36 px, 44 px |

SVG attributes need literal colours, so `lib/chartTheme.js` copies seven tokens. `chart colours equal their
tokens` in the test file compares them on every `npm test`.

## 5. Component architecture and CSS scoping

```
app/dashboard/page.jsx  (.page.gl-scope)
├── PageHeader                       eyebrow · h1 · dek · meta           (presentation only)
└── BIDashboard  (.bi-dashboard)     range state → summarizeInfections   (unchanged logic)
    ├── DateRangeFilter              shared, unchanged; restyled only via .gl-scope
    ├── StatePanel appearance="scientific"
    ├── PathogenSummary → KpiStrip   numbers from lib/pathogenSummary.js, text from lib/format.js
    ├── InfectionTrends              calculations unchanged; colours from lib/chartTheme.js
    └── daily table panel            unchanged table markup
```

How the pilot is kept from restyling other pages:

1. **Opt-in scope.** Every selector in `scientific.css` is a `gl-` class, sits under `.gl-scope`, or is
   `body:has(.gl-scope)`. Only the Virus Tracker renders `.gl-scope`. A test parses the file and fails on any
   other selector.
2. **Shared components keep their class names.** `.cartoon-input`, `.cartoon-button` and `.date-range-filter`
   are restyled only as `.gl-scope .cartoon-input` and so on. The same component still looks like a cartoon
   on Symptom Watch.
3. **Page CSS is scoped to the page root.** Next.js keeps a stylesheet loaded after client-side navigation, so an
   unscoped rule in `bi.css` would reach the next page. Every rule in `bi.css` starts with `.bi-dashboard`
   (also tested), with one deliberate exception: the original `.date-range-filter` block. It has always
   reached Symptom Watch after navigating there from the Virus Tracker, so it stays byte-identical, and the
   Virus Tracker overrides it with higher specificity. Scope or remove it when Symptom Watch is migrated.
4. **Props default to the old behaviour.** `StatePanel` has `appearance = "cartoon"` by default. Its
   scientific rules all start with `.state-panel--scientific`, which is tested.
5. **The header and navigation are global**, as approved.

No dependency, framework or build setting was added. The only new runtime JavaScript is the Menu button state.

## 6. Accessibility results

Checked with a headless Chromium (Brave) driven through the DevTools protocol, at exact viewports:

| Check | Result |
|---|---|
| Text contrast (WCAG 1.4.3) | All text pairs ≥ 4.5:1, for example secondary text on white 4.97, on subtle 4.55, error text on white 6.54. |
| Non-text contrast (1.4.11) | Input borders 3.25, focus ring 6.64 to 7.05, COVID-19 line 3.54, influenza line 3.57 (on white), zero line 3.25, bar top edge 3.25. |
| Colour-vision deficiency | COVID-19 vs influenza OKLab ΔE: normal 24.1, protan 22.3, deutan 23.8, tritan 22.4 (target ≥ 15 / ≥ 8). The JavaScript test and the Python validator agree to two decimals. The design-phase validator re-run passes. |
| Not colour alone | Influenza is dashed (`6 4`) everywhere: lines, swatches, toggles, tooltip and readout. The lines carry direct end labels. KPI swatches repeat the chart's colour and dash. |
| Keyboard | Tab order: skip link → brand → 5 nav links → start date → end date → All dates → 2 series checkboxes → positivity chart region → date slider → testing chart region → table disclosures. Every stop shows a 2 px ring. Arrow keys move the slider. |
| Menu (below 900 px) | `aria-expanded` and `aria-controls` are correct. Enter opens it; Escape closes it and returns focus to the button; an outside click closes it; choosing a link navigates and closes it. `aria-current="page"` is on the current link. |
| Touch targets at 390 px | Menu button, nav links, date inputs, buttons, series toggles and disclosures are all ≥ 44 px tall. |
| Names and roles | Filter panel and figures have labels, the charts have `role="img"` with labels, scroll containers are labelled focusable regions, KPIs are a labelled `<dl>`, the readouts are `aria-live`, and states use `role="status"` or `role="alert"`. |
| Chart and table agree | The readout, the tooltip text, the hover titles and both tables match the baseline text exactly. |

Two problems the re-check found were fixed during the pilot:

* The test-count bar fill (#C9D3DE) is 1.52:1 on white. The cartoon version used an ink outline and number labels.
  The bars now have a 2 px top edge in #8A8F99 (3.25:1), and the legend swatch matches. The approved fill
  token is unchanged.
* Secondary text on the error tint was 4.39:1, so error-panel body text now uses the primary text colour.

**Not claimed:** full WCAG conformance. No screen-reader session (VoiceOver, NVDA) and no physical phone or tablet test
was performed. Both are recommended before release.

## 7. Regression evidence

| Check | Before | After |
|---|---|---|
| `npm test` | 51 pass | 62 pass, 0 fail |
| Backend `pytest` | 458 passed, 1 warning | 458 passed, 1 warning |
| Mounted research regressions | 9/9 | 9/9 |
| Research reproducibility (`--check`) | surveillance 15, baselines 18, lead-lag 18, anomalies 94 | identical, all exit 0 |
| `next build` | success | success, 8 static routes |
| Layout at 1440, 1280, 901, 899, 768, 390, 375 | no page overflow | no page overflow, no clipped controls, no console errors |
| Non-pilot pages, 1440 and 390, direct and after navigation | n/a | `<main>` computed styles identical in all 20 cases. `body` differs only in height (shorter header). |

## 8. Data integrity

The Virus Tracker was compared against the baseline build for 2026-11-01 to 2026-11-30, 2026-06-01 to
2026-07-20, and the full six months. The comparison covered:

* every `path d` (including line breaks at days without tests), circle centre, bar rectangle, hover title and
  axis label;
* the selected-day readouts, the tooltip text and both daily tables;
* the KPI numbers.

All are identical.

| Range | COVID-19 | Influenza A+B |
|---|---|---|
| November | 1.0%, 1 of 98 | 17.2%, 42 of 244 |
| Jun 1 to Jul 20 | 10.9%, 10 of 92 | 3.6%, 6 of 166 |
| Full period | 7.7%, 35 of 454 | 7.6%, 79 of 1,034 |

The behaviour around missing data and filters is also unchanged:

* A day without tests shows "—" and "No tests in this period", never 0%. Lines break at it.
* A start date after the end date shows the existing inline alert plus "No date range selected".
* Influenza stays pooled by counts.
* No API, metric or date rule changed. The Virus Tracker reads the bundled synthetic dataset, so it has no loading phase.

## 9. Protected work

* Git status, diff and protected hashes were recorded before the first edit.
* All 11 uncommitted diffs from before the pilot are byte-identical afterwards. These include the Research Lab
  frontend and backend files and the deleted Phase 5.5 PNGs.
* None of the files changed by the pilot had uncommitted changes when the pilot started, so there was no conflict.
* Phase 5.6 hash groups: research code and results 188/188, practice 6/6, Phase 5.5 work 17/17,
  configuration 8/8, frozen v4 7/7 and frozen manifests 2/2 all match.
* The source and coverage group differs in exactly two files, both changed by approved decisions: `siteData.js`
  (title and icon ids) and `pageData.js` (Virus Tracker wording).
* No AGENTS.md exists in the repository. The Phase 5.6 evidence also notes this.

## 10. Differences from the design document

| Design document | Implementation | Reason |
|---|---|---|
| Old token names become aliases of new tokens | New `--gl-*` tokens alongside the old ones | Aliasing would restyle every unmigrated page. Stage 1 requires no restyling outside the pilot. |
| Readout row replaces the SVG tooltip | Tooltip kept and restyled, readout kept | Preserve the existing chart interactions. |
| Phones drop the end labels | End labels stay inside the horizontally scrolling 600 px chart | The chart keeps its fixed minimum width, so labels never collide. |
| Light bars without outline | Light bars with a 2 px top edge | WCAG 1.4.11 (section 6). |

## 11. Limitations

* No screen-reader or physical-device audit (section 6).
* The page base uses `body:has(.gl-scope)`. Browsers without `:has()` (older than about 2023) keep the cream
  background on the Virus Tracker, and the page still works.
* On phones the charts keep a 600 px minimum width and scroll sideways, so SVG text renders at about 8 px. This is
  unchanged from before. Exact values are in the readout and the tables.
* The home page still shows "GERM LAB!" (`homeData.title`), and the other pages keep mascots and emoji. They are
  outside Stage 1.
* `AnimatedNumber`, `Mascots.jsx` and the emoji data still exist. The Virus Tracker no longer uses them, but
  other pages do.
* `frontend/out/` (git-ignored) holds the last verification build, made with `NEXT_PUBLIC_API_URL=http://127.0.0.1:8031`.
  Rebuild with your usual settings before serving it.
* The browser checks are scripted (in the scratchpad, not in the repository). They are evidence for this stage,
  not a permanent test suite.

## 12. Proposed next steps (after your approval)

1. Stage 2: Symptom Watch. Wire the seven-colour symptom palette and the Influenza B colour (#7A4E9C). Scope or remove the
   legacy `.date-range-filter` block in `bi.css`.
2. A screen-reader pass (VoiceOver on macOS and iOS) on the Virus Tracker and the Menu.
3. Decide whether to move the browser checks into `frontend/tests/browser/` as a permanent regression page.
4. Later stages, as planned: Germ Detective, then Research Lab after you have committed your own work there.
