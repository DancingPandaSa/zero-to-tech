# Visual Pilot Stage 4: Research Lab

Status: **approved 2026-12-11, including the wording in section 3.** Nothing has been committed, pushed or deployed.

Evidence: [`evidence.json`](evidence.json). Screenshots: [`screenshots/`](screenshots/).
Earlier reports: [Stage 1](../visual-pilot-stage-1/README.md), [Stage 2](../visual-pilot-stage-2/README.md),
[Stage 3](../visual-pilot-stage-3/README.md). Learning guide: sections 11.18 to 11.21.

---

## 1. Summary

| Area | Result |
|---|---|
| Scope | Research Lab: page header, limitations notice, tabs, and all four tabs (Data Explorer, Baseline Lab, Time Machine, Anomaly Lab) with their controls, KPI cards, charts, readouts, tables, heatmap, distributions and loading, error and empty states. |
| Layout | Each tab now reads like a paper in seven numbered sections: Abstract, Methods, Data provenance, Results, Definitions, Reproducibility, Limitations. A "Contents" disclosure links to each one. This follows the approved "Final · Research Lab" mockup and learning-guide section 8. |
| Removed from view | The flask mascot, the cartoon card, the shadows and the tagline "Explore. Experiment. Understand." `ResearchMascot.jsx` is kept, but nothing imports it now. |
| Not touched | API calls, `useResearch`, `lib/research-lab.js` (number formatting and path drawing), chart geometry, the gap and marker logic, every statistic, and the definitions, limitations and provenance text (it still comes word for word from the API). No backend file changed. |
| Data | 13 flows were compared with the Stage 3 build: 6,165 table rows, plus every card, heatmap cell, bar, readout, marker count and path-gap count. All values are identical. The only differences are seven sentences that moved into Abstract or Methods (section 4). |
| Other pages | Home, Virus Tracker, Germ Detective, Symptom Watch and Infection Map have identical computed styles in all 20 combinations: direct load and after navigating from the Research Lab, at 1440 and 390 px. |
| Tests | Frontend 70/70, mounted research regressions 9/9, backend 458 passed, build OK, `git diff --check` clean. |
| Your work | Commit 71bd06d is the baseline. Phase 5.6 protected groups, frozen v4 modules and frozen manifests match. `practice3.py`, `practice_storage.py` and `practice_history.db` changed during this stage. Those are your edits: no application code or test imports them. |

## 2. Changed files (11 modified, 2 added, none removed)

| File | Change |
|---|---|
| `app/research/page.jsx` | `.gl-scope` page with the shared `PageHeader` (it replaces the cartoon `PageHeading` and the mascot). |
| `data/pageData.js` | New `researchData`: eyebrow, title, dek and meta line. |
| `components/research/copy.js` (new) | The seven section names, each tab's Abstract and Methods, and each phase's `--check` command. No definitions, limitations or provenance live here. |
| `components/research/Paper.jsx` (new) | `ResearchPaper`: the Contents disclosure and the seven sections. Definitions, Limitations and Data provenance render the API metadata. While it is loading they say "Shown when the results have loaded." Reproducibility shows the request ID of the response. |
| `components/research/ResearchLab.jsx` | Limitations notice in two paragraphs. The cartoon card and the duplicate tab h2 are gone, because the pressed tab and the paper headings name the section. |
| `components/research/Shared.jsx` | The scientific `StatePanel` appearance. Legend buttons and readouts show a line sample with the same dash as the chart. Each table gets a hidden `<caption>`. The ground-truth band gets a class. Lines are 2 px instead of 2.5 px. The old "Definitions, limitations & provenance" disclosure moved into the paper. |
| `DataExplorer.jsx`, `BaselineLab.jsx`, `TimeMachine.jsx`, `AnomalyLab.jsx` | Each tab is wrapped in `ResearchPaper`. The intro and method sentences moved into Abstract and Methods. Series colours are named tokens (`--rl-primary`, `--rl-reference`, `--rl-threshold`, `--rl-symptom`), and heatmap tints are classes. The heatmap group gets `role="group"`, so its label is announced. |
| `css/research-lab.css` | Rewritten with `--gl-*` tokens. Every rule is scoped to `.research-lab`. The first rule still sets the research-only influenza line `#B4501A` (required by `research-hardening.test.js`). Disclosures reuse the shared `.gl-scope` chevron and its reduced-motion rule. |
| `tests/scientific-design.test.js` | `research-lab.css` is added to the scoping test, `Shared.jsx` to the caption test, and `TimeMachine.jsx`/`Shared.jsx` to the labelled-container test. A new test checks the seven sections, the four `--check` commands and that the paper renders metadata fields. |
| `tests/browser/research-components.jsx` | The loading-state check now looks for "Loading research results" instead of "Opening". |

## 3. Wording for your approval

The page header copy and the Data Explorer Abstract and Methods are copied word for word from the approved Final mockup.
The other texts below are new or changed. Each states only what the code or the API already does.

| Where | Before | After |
|---|---|---|
| Page eyebrow / title | "Synthetic surveillance research" / "The Research Lab" | "Research Lab" / "Synthetic surveillance research" (mockup) |
| Subtitle → dek | "Explore. Experiment. Understand." | "Precomputed, versioned analyses of a synthetic surveillance dataset. Every result is shown with its methods, provenance, definitions and limitations." (mockup) |
| Meta line | none | "Synthetic data · Phases 5.1–5.4 · Educational, not clinical" (new) |
| Loading | "Opening the research notebook…" | "Loading research results…" (matches Stage 3's "Loading research notes…") |
| Notice heading | "Research, with limits." | "Research, with limits" (shown as a label; the notice text is unchanged) |
| Data Explorer Abstract | none | "Describes the synthetic dataset before any modelling: daily patient, symptom, test-volume and positivity series, their coverage and their day-of-week patterns." (mockup) |
| Data Explorer Methods | none | "For each series the API returns the daily complete value, a strict trailing seven-day mean, supported weekday summaries, feed coverage and the original denominators. Nothing is fitted or recalculated in the browser; the page draws the values the API returns." (mockup) |
| Time Machine Methods | "… No maximum-lag selection." (heatmap note) | "Pearson and Spearman coefficients are shown for every declared lag from −14 to +14 calendar days, each with its paired n. No maximum-lag selection." I checked it: the API returns 29 lags, −14 to +14, each with `pearson`, `spearman` and `n_pairs`. |
| Reproducibility | none | "Regenerate and verify: `python -m research.<module> --check`" (surveillance, baselines, leadlag, anomalies, as in the Phase 5.6 review), "Run from: `backend/`", the request ID, and "Regenerates every declared artifact in memory and compares it with the stored bytes; writes nothing." I checked it: all four `--check` modes only compare bytes. |
| Paper scaffolding | none | Section names, "Contents · 7 sections", "Shown when the results have loaded." |

These sentences moved and their wording is unchanged: the Baseline Lab sentences "All 60 experimental configurations…" (Abstract) and
"Preceding dates only…" (Methods); the Time Machine sentence "10,440 existing lag records…" (Abstract); the Anomaly Lab sentence "22 frozen scenarios…" (Abstract);
and "No tuning or regeneration is performed. Null decisions are excluded… no grace period." (Anomaly Lab Methods).
Live counts still come from the catalog.

I deliberately left out the mockup's "Python 3.14.2" environment line. The page cannot know which interpreter will run the check.

## 4. Data integrity

Both builds ran against the same local backend. Each flow used the real controls and then extracted every
value shown in Results:

* control labels, values and options;
* KPI cards and evidence lines;
* chart titles, notes, legends, axis ticks, marker and band counts, and the number of segments in each path (gaps stay gaps);
* the readout at the first, middle and last observation of every chart;
* every table's header and cells (read from the DOM, open or closed);
* heatmap cells, distribution bars (text and `meter` value and max);
* the API definitions, limitations, phase, version, availability, artifacts and SHA-256 values.

The 13 flows:

1. Data Explorer: default, and the fourth series option.
2. Baseline Lab: default; 56 days with 3 SD; the sixth series option.
3. Time Machine: default; lag +3 with Spearman; availability basis with influenza A and trailing mean; lag −14 with influenza B and test positivity.
4. Anomaly Lab: default; development split; the sixth configuration; the zero-variance fixture (its note keeps its text; only the separator before it moved).

Every flow is identical apart from the moved sentences. Those appear word for word in the new Abstract or Methods.
The definitions, limitations and provenance match the old disclosure in every flow. There were no console errors.

## 5. Colour

Series colours were checked with the Stage 1 colour validator: WCAG contrast on white, and OKLab ΔE under
normal vision and simulated protanopia, deuteranopia and tritanopia.

| Use | Colour | Contrast | Closest pair (ΔE, worst case) |
|---|---|---|---|
| Observation, signal, coefficient, pairs | `#355C7D` (accent) | 7.05:1 | vs detection marker: 14.3 (protan) |
| Historical / trailing mean (dashed) | `#8A8F99` (reference) | 3.25:1 | vs accent: 17.8 |
| Upper / decision threshold (dashed) | `#9A5B22` (threshold) | 5.39:1 | vs reference: 15.5 |
| Time Machine symptom series | `#20242C` (text) | 15.55:1 | vs COVID-19 `#5289D8`: 37.6; influenza A `#B4501A`: 24.9; influenza B `#7A4E9C`: 24.7 |
| Detection markers | `#B3261E` (alert) | 6.54:1 | as above |
| Ground-truth band | `#EED9AE` fill | area only | the line on it is 5.09:1 |

Every pair passes the target of 8 under simulated CVD. Every series after the first is also dashed. Each legend button and the
readout show the same line sample, so identity never rests on colour alone. Before this stage, the Time Machine symptom line
(`#286C89`) and the COVID-19 line were both blue. Now the symptom line is near-black.

Heatmap: the sign is printed in each cell. The tint only repeats it (accent tint for zero or positive, warm tint for negative,
grey for N/A). Small text on the tints uses the main text colour, because grey on tints is below 4.5:1 (found in Stage 3).

## 6. Screenshots

| View | Files |
|---|---|
| Top of page, before and after | `before-top-1440.jpg`, `after-top-1440.jpg`, `after-top-375.jpg` |
| Full page per tab, before | `before-{data,baseline,time,anomaly}-{1440,390}.jpg` |
| Full page per tab, after | `after-{data,baseline,time,anomaly}-{1440,768,390,375}.jpg` |
| Details | `after-heatmap-1440.jpg`, `after-anomaly-results-1440.jpg` |

No horizontal overflow at 1440, 768, 390 or 375 px on any tab. The mounted regression page also checks 288–768 px.

## 7. Accessibility results

| Check | Result |
|---|---|
| Text contrast (measured in the browser against each element's real background, all disclosures open) | 9,214 text elements across four tabs, with no failures. The lowest is 4.67:1, for secondary text on the page background. |
| Keyboard, at 1280 px | 72 Tab stops across the four tabs: tabs, Contents, selects, legend buttons, sliders and table disclosures. Every stop is named and shows the 2 px focus ring. |
| Touch targets at 390 and 375 px | Every button, select, slider and summary is at least 44 px tall. The seven Contents links are at least 24 px tall. |
| Headings | h1 page title → h2 numbered sections → h3 figures. The section numbers are `aria-hidden`, so the headings are announced as "Abstract", "Methods" and so on. |
| Tables | Every table has a caption. Each table region keeps its label. |
| Labels | The heatmap group now has `role="group"`. Without a role, its `aria-label` was ignored. |
| Live regions | Unchanged: each chart readout is `aria-live="polite"`. |
| Motion | No decorative motion. Disclosure chevrons use the shared transition, which is turned off under `prefers-reduced-motion`. |

Not claimed: full WCAG conformance. No screen-reader session and no physical-device test was performed.

## 8. Limitations and open items

* There was no screen-reader or physical-device audit.
* The chart readouts are always `aria-live="polite"`. Changing a select resets every readout on the tab, so a screen
  reader may read them out. Symptom Watch fixed this pattern with `useInteractionLive` (live only while you interact).
  I left it as it was because it is existing behaviour from your Phase 5.6 work. It is a small follow-up if you want it.
* The paper layout puts Abstract, Methods and Data provenance above Results. On the Data Explorer, the first chart
  now starts 1,479 px down the page at 1440 px (it was 922 px) and 2,176 px down at 390 px. The Contents disclosure
  links straight to Results. If you would rather see results first, Data provenance could move below Results.
* KPI and axis numbers keep their existing formatting (for example "1706" and "3.7500"). The mockup showed "1,706".
  Changing it would change `lib/research-lab.js` output, which this stage left alone.
* `ResearchMascot.jsx` and the cartoon `PageHeading` are no longer used by this page. They were kept; deleting them is your decision.
* `frontend/out/` (git-ignored) holds a verification build pointing at a temporary API address. Rebuild with your
  usual settings before serving it.

## 9. Proposed next steps (after your approval)

1. Optionally, the readout announcement follow-up from section 8.
2. A human VoiceOver check across all migrated pages (checklist in [`../screen-reader-pass/README.md`](../screen-reader-pass/README.md)).
3. Decide whether the unused mascot and emoji files should be deleted.
