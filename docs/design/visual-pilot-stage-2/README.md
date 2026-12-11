# Visual Pilot Stage 2: Symptom Watch

Status: **complete and verified, waiting for approval.** Nothing has been committed, pushed or deployed.
Stage 3 has not started.

Evidence: [`evidence.json`](evidence.json). Screenshots: [`screenshots/`](screenshots/).
Stage 1 report: [`../visual-pilot-stage-1/README.md`](../visual-pilot-stage-1/README.md). Learning guide: section 11.11 to 11.13.

---

## 1. Summary

| Area | Result |
|---|---|
| Scope | Symptom Watch: page header, page filters, feed coverage, daily snapshot, distribution, display window, both trend charts, symptom-to-laboratory outcomes (KPI strip, Sankey, bars, legend, tables), definitions, loading, error and empty states. |
| Palette | Approved seven-colour symptom palette and Influenza B #7A4E9C, applied on Symptom Watch only. |
| Not touched | Germ Detective, Research Lab, Infection Map, home page. No chart, API, filter or cohort logic. No mascot or emoji file deleted. |
| Data | Seven states compared with the Stage 1 build. All are byte-identical: every path, marker, readout, table row, KPI, bar and Sankey flow. |
| Other pages | Home, Germ Detective, Infection Map and Research Lab have identical computed styles, including after navigating from Symptom Watch. The Virus Tracker differs in one property (section 5). |
| Tests | Frontend 64/64, backend 458 passed, mounted research regressions 9/9, reproducibility PASS (15, 18, 18, 94), build OK, `git diff --check` clean. |
| Your work | The 11 uncommitted diffs from before Stage 1 are byte-identical. No Research Lab file changed. The frozen v4 modules and manifests match. |

## 2. Changed files (15 modified, none added or removed)

| File | Change |
|---|---|
| `app/surveillance/page.jsx` | `.gl-scope` page with `PageHeader`; mascots removed. |
| `data/pageData.js` | New `surveillanceData` copy (eyebrow, title, dek, meta). |
| `components/surveillance/SurveillanceDashboard.jsx` | Panels, tags and scope labels ("Changes every count", "Charts only"); professional state titles; scientific state panels. |
| `components/surveillance/SymptomSnapshot.jsx` | Snapshot cards become `KpiStrip`. The "—" with the name "Complete count unavailable", the observed and coverage line, and the comparison are unchanged. |
| `components/surveillance/SymptomDistribution.jsx`, `SurveillanceTrend.jsx` | Panels and tags; 2 px lines; readout swatches show colour and dash. |
| `components/surveillance/CohortOutcomes.jsx`, `CohortSummary.jsx`, `CohortVisualization.jsx` | "This section only" label; heading "Symptom-to-laboratory outcomes"; cohort cards become `KpiStrip`; scientific states. |
| `components/KpiStrip.jsx` | Optional `note` (second detail line); `SeriesSwatch` `width`. |
| `css/scientific.css` | Legacy series variables re-pointed inside `.gl-scope`; KPI dividers drawn per item; scoped section headings and pressed or disabled buttons. |
| `css/surveillance.css`, `css/cohort-outcomes.css` | Rewritten with `--gl-*` tokens; every rule is scoped to `.sw-dashboard`. |
| `css/bi.css` | The legacy unscoped date-filter block is removed, as planned in Stage 1. Both pages that use the filter are now migrated. |
| `tests/scientific-design.test.js` | Page-stylesheet scoping (3 files), the variable re-pointing (with Research's global values unchanged), and all palette pairs. |

## 3. How the palette reaches the charts without touching chart code

`lib/surveillance.js` and `lib/cohort-outcomes.js` colour marks with strings like `var(--color-symptom-fever)`.
Research Lab reads some of the same global variables (`--color-covid-line`, `--color-influenza-b-line`,
`--color-symptom-nose`), so changing them globally would recolour Research Lab. Instead:

```css
.gl-scope {
    --color-symptom-fever: var(--gl-color-symptom-fever);   /* #870C62 */
    --color-influenza-b-line: var(--gl-color-influenza-b-line);   /* #7A4E9C */
    ...
}
```

Custom properties inherit, so every mark inside a migrated page resolves to the approved colour. Research Lab
is outside the scope and still resolves to the original values. A test checks both sides.

## 4. Screenshots

| View | Files |
|---|---|
| Before / after, full page | `before-surveillance-{1440,768,390}.jpg`, `after-surveillance-{1440,1280,901,899,768,390,375}.jpg` |
| After, readable segments | `after-sw-1440-top.jpg` (filters, coverage, snapshot, distribution), `after-sw-1440-outcomes.jpg` (cohort KPI, Sankey, legend), `after-sw-375-0.jpg`, `after-sw-375-1700.jpg` |
| Virus Tracker after the KPI divider change | `before-dashboard-1440.jpg`, `after-dashboard-1440.jpg`, `after-dashboard-390.jpg` |
| Unmigrated pages, unchanged | `after-research-1440.jpg`, `after-detective-390.jpg` |

## 5. Shared-component change that also touches the Virus Tracker

Symptom Watch has 9 and 7 KPIs. With the Stage 1 technique (a grey grid background showing through 1 px gaps),
an incomplete last row showed grey filler cells. Each KPI item now draws its own right and bottom rule with a
pseudo-element; rules on the outer edge are clipped. The Virus Tracker's only computed-style difference is the
strip's background (grey → white). Its dividers look the same (`after-dashboard-1440.jpg`).

## 6. Accessibility results

| Check | Result |
|---|---|
| Line and bar contrast | All symptom, laboratory and outcome colours are ≥ 3:1 on white and on the bar track. The lowest is fatigue at 3.10:1 on the track and 3.39:1 on white. |
| Text contrast | Tags 4.55, hidden-series legend text 4.97, alert 6.54, Sankey labels 15.55 and counts 4.97. |
| Colour-vision deficiency | All 21 symptom pairs and the COVID-19 / Influenza A / Influenza B trio are ≥ 15 ΔE for normal vision and ≥ 8 for simulated CVD (unit test). Every series also has its own dash pattern. |
| Not colour alone | Dashes on lines, legend buttons and readout swatches. Hidden series are struck through. Unavailable outcomes are hatched and say "Not established". |
| Keyboard | 60 Tab stops checked: every one is named and shows a 2 px focus ring. Order: header, filters, Apply, table, display window, series toggles, chart regions, cohort filters, mode buttons, Sankey nodes and flows. |
| Touch targets at 390 px | All 61 visible controls are ≥ 44 px tall. |
| States | Loading, error and empty states use `role="status"` or `role="alert"` with the scientific appearance. The "—" values keep the name "Complete count unavailable". |

Not claimed: full WCAG conformance. No screen-reader session and no physical-device test was performed.

## 7. Data integrity

States compared, at 1440 px, against the Stage 1 build with the same backend:

1. default;
2. visit type Emergency, applied;
3. selected day 2026-11-20, a partial symptom feed: nine "—" values with "1 observed · partial coverage";
4. daily counts with a 90-day window, which shows the hollow observed-only markers (29 markers);
5. all seven symptom series over the full window;
6. cohort index symptom Fever, applied;
7. cohort bar mode.

All seven are byte-identical. Fingerprints show that the states really differ.

The following are unchanged:

* rolling averages and their gaps;
* missing-day gaps;
* the hollow, unconnected observed-only markers;
* the Sankey scale and its conservation check;
* the cohort and page filters, including the Apply buttons;
* the API calls.

## 8. Limitations

* No screen-reader or physical-device audit.
* Six non-pathogen outcomes share the secondary grey, which is the existing `outcomeColor` fallback. They are told apart by label,
  position and the table, not by colour.
* Sankey flows are drawn at 28 % opacity. They are decorative; nodes, labels, the readout and the tables carry
  the counts.
* The date-range preset buttons have no `type` attribute, but they sit outside any form, so nothing submits. This predates Stage 2 and is left unchanged.
* `frontend/out/` (git-ignored) holds a verification build pointing at a temporary API address. Rebuild with your usual settings before serving it.

## 9. Proposed next steps (after your approval)

1. Stage 3: Germ Detective. It has its own 600-line stylesheet, mascots and safety-critical copy, which
   `copyRules.test.js` protects.
2. A screen-reader pass on the Virus Tracker and Symptom Watch.
3. Stage 4: Research Lab, after you commit your own work there.
