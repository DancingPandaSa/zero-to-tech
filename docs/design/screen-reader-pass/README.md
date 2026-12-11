# Screen-reader pass: Virus Tracker, Symptom Watch, Germ Detective

Date: 2026-12-10. Status: **audit complete; fixes for findings 1–7 and 9–13 applied and verified (section 6).** Nothing committed.

## 1. Method and its limits

This is an **automated pass over the accessibility tree**, not a listening test. Screen readers (VoiceOver, NVDA,
JAWS) read the accessibility tree that the browser builds from the page. The pass worked like this:

* The built site ran against a local backend, in headless Brave (Chromium).
* Each page was driven through its main states with the real controls (13 states in total).
* At each state the full tree was read (`Accessibility.getFullAXTree`) and written out in reading order. These are
  the files in [`transcripts/`](transcripts/), roughly what a screen reader's reading cursor would meet, in order.
* Automatic checks ran on each tree: headings, landmarks, names of controls and images, ARIA references,
  `aria-label` on elements with no role, focusable elements inside `aria-hidden`, table captions, and repeated names.
* Every change to a live region (`aria-live`, `role="status"`, `role="alert"`) was recorded while the controls were used.

What this cannot tell you: how a particular screen reader *speaks* the tree, for example its verbosity, how it
pronounces symbols, or whether it reads the children of a `role="img"` SVG. Screen readers differ on all of these.
VoiceOver was not switched on, because it takes over the machine's speech and changes a system setting. Section 5
lists what a short human VoiceOver session should confirm.

Raw results: [`axaudit.json`](axaudit.json).

## 2. What already works

| Area | Result |
|---|---|
| Page structure | Each page has one `h1` and no skipped heading levels. Banner, navigation ("Main"), main and contentinfo landmarks are present. `lang="en"` is set. |
| Germ Detective emergency path | The banner is announced at once (`role="alert"`, assertive) and comes first in reading order, before the input form. The warning signs are a real list. |
| Germ Detective results | "Analysis complete. 3 symptoms detected." and "3 follow-up questions." are announced politely. Each estimate reads "COVID-19, heading level 3, Not available, No validated model for this virus yet." |
| Germ Detective controls | Symptom cards say their state ("Fever: not chosen", "Fever: No"). Detected symptoms say status and evidence ("Fever: Yes, read from 'fever'"). Each follow-up radio group is named by its question. Test cards expose expanded or collapsed. |
| Errors | Germ Detective's failure is announced as an alert. The Virus Tracker's invalid date range is announced ("The start date must not be later than the end date.") and both fields are marked invalid. |
| Symptom Watch | Toggles expose pressed state. The two range sliders are named with their dates ("Chart start: 2026-11-01"). Each distribution bar has a text alternative. Charts have a description and a table view. The "—" values keep the name "Complete count unavailable". Every Sankey node and flow can be reached and is named with its count. |
| Virus Tracker | The KPI strip is a description list ("COVID-19 positivity, 1.0%, 1 positive of 98 test result items"). The series checkboxes expose checked state. The date slider updates a polite readout. |

## 3. Findings

Severity follows the usual audit scale: **serious** means information is lost to screen-reader users;
**moderate** means it is reachable but confusing or noisy; **minor** means polish.

| # | Severity | Page | Finding | Where |
|---|---|---|---|---|
| 1 | Serious | Germ Detective | The three calibration rows in the research notes are focusable `div`s with an `aria-label` but no role. Most screen readers ignore that label, so a row reads only "0.1–0.2, 45,420 people": the two values it compares are lost unless the user opens "Show as a table". | `components/germ-detective/ResearchNotes.jsx:41` |
| 2 | Serious | Germ Detective | Correcting a detected symptom gives no feedback. The pressed button keeps its name. The change lands on the symptom card far above ("Fever: No"), and "Update analysis" appears below without an announcement. | `DetectedSymptoms.jsx`, `GermDetective.jsx` |
| 3 | Moderate | Symptom Watch | Two button groups ("Date range presets", "Trend display") have an `aria-label` but no role, so the group name is lost. "Daily counts" and "7-day average" are heard without context. | `components/surveillance/SurveillanceDashboard.jsx:88, 96` |
| 4 | Moderate | All three | 8 data tables have no caption or label (1 on the Virus Tracker, 6 on Symptom Watch, 1 in the research notes). Some sit in a named scroll region or under a summary, but in a screen reader's table list they appear as "table, 31 rows" with no name. The Virus Tracker's daily-cases table already has a caption. | `InfectionTrends.jsx:140`, `SurveillanceTrend.jsx:68`, `SymptomDistribution.jsx:20`, `CohortOutcomeTable.jsx`, `CohortSummary.jsx`, `ResearchNotes.jsx:70` |
| 5 | Moderate | Symptom Watch | Each Sankey node and flow has an `aria-label` and an identical `<title>`. The title becomes the description, so many screen readers read each of the 22 items twice. | `components/surveillance/CohortSankey.jsx:17, 25` |
| 6 | Moderate | Virus Tracker | Moving the date slider updates two polite live regions (the positivity readout and the test-count line). Each move announces both, after the slider value itself. | `components/InfectionTrends.jsx:115, 139` |
| 7 | Moderate | Symptom Watch | Applying the page filters produced 8 polite announcements: loading messages, two chart readouts, the cohort count, then everything again with the new data. The chart readouts are `role="status"`, so they also speak whenever the data reloads, not only when the user moves through the chart. | `SurveillanceTrend.jsx`, `CohortVisualization.jsx` |
| 8 | Moderate | Virus Tracker | The positivity chart is `role="img"`, yet its daily points (60+ items) and axis tick numbers ("0", "%", "15", "45") stay in the tree. Some screen readers treat the image as one item; others step into every point. This needs the VoiceOver check. | `components/InfectionTrends.jsx:97–103` |
| 9 | Minor | Virus Tracker, Symptom Watch | The date-range error is announced but not linked to the fields (`aria-describedby`). Going back to a field says "invalid" without the reason. | `components/DateRangeFilter.jsx` |
| 10 | Minor | Symptom Watch | The display-window landmark is named "Shared trend date-range navigator", but its visible heading is "Chart display window". Landmark navigation hears a different name. | `SurveillanceDashboard.jsx:86` |
| 11 | Minor | Germ Detective | 7 to 10 disclosures are all named "Sources", and two are "Show as a table". In a list of controls they can't be told apart. | `components/germ-detective/SourceList.jsx`, `ResearchNotes.jsx` |
| 12 | Minor | Germ Detective | The error alert includes the 32-character request ID, which is spoken in full as part of the alert. | `components/germ-detective/StatusPanels.jsx` |
| 13 | Minor | Symptom Watch | Bar labels say "1 patients". | `components/surveillance/SymptomDistribution.jsx:12` |
| 14 | Minor | Several | "·" separators and "→" in Sankey names are read as "middle dot" and "right arrow" by some screen readers. | meta lines, `CohortSankey.jsx` |

Not counted as findings:

* The repeated "Year / Month / Day" fields are the browser's own date-input parts.
* The repeated "Yes / No / Not sure" radios are inside groups named by their question.
* The empty assertive alert at the end of each page is Next.js's route announcer.

## 4. Fixes (approved and applied; results in section 6)

All are small and keep data and behaviour unchanged. None touches Research Lab or the backend.

1. **Finding 1:** add `role="img"` to each calibration row, so its existing label is read. Name both figures with
   `aria-labelledby`, pointing at their headings.
2. **Finding 2:** after a correction, announce it through the existing polite region, for example "Fever changed
   to No. Select Update analysis to analyse again." The new text is checked against the forbidden-copy patterns.
3. **Finding 3:** add `role="group"` to the two `sw-presets` containers.
4. **Finding 4:** add a visually hidden `<caption>` to each table, using its existing visible title.
5. **Finding 5:** remove the duplicate `<title>` from the focusable Sankey nodes and flows. Mouse users keep the
   hover readout.
6. **Finding 6:** keep `aria-live` on the positivity readout only. The test-count line stays visible but silent.
7. **Finding 7:** stop the chart readouts announcing on data reloads. They would speak only when the user moves
   through the chart; the loading and completion statuses remain.
8. **Findings 9 to 13:** link the date error with `aria-describedby`; name the landmark from its visible heading;
   give each "Sources" disclosure a hidden suffix ("Sources: Wash your hands"); move the error code and request ID
   out of the alert region (still shown right below it); write "1 patient".
9. **Finding 8 and the symbols in finding 14:** no change until a real VoiceOver check shows whether they are
   actually a problem.

After the fixes, the plan is to re-run this audit, the data-equality comparisons, the unit tests, and the build.

## 5. Short VoiceOver checklist (for a human, about 15 minutes)

Turn on VoiceOver (Cmd+F5) in Safari:

1. **Germ Detective:** type "I have a fever and shortness of breath and chest pain." and press Analyse symptoms.
   The emergency banner should interrupt with "Get medical help now".
2. **Germ Detective:** use VO+U (rotor), Headings. The outline should match section 2.
3. **Virus Tracker:** move to the positivity chart with VO+Right. Note whether it reads as one image or steps
   through every day (finding 8).
4. **Virus Tracker:** move the date slider. Note how many things are spoken per step (finding 6).
5. **Symptom Watch:** press Apply filters. Note how many announcements follow (finding 7).
6. **Symptom Watch:** Tab into the Sankey. Note whether each item is read once or twice (finding 5).

Not claimed: full WCAG conformance.

## 6. Results after the fixes

| Finding | Result in the accessibility tree |
|---|---|
| 1 | Each calibration row reads, for example, "Score band 0.1–0.2, 45,420 people: Model said (average score) 14.6%, Actually tested positive 4.8%". The two figures are named after their headings. |
| 2 | Correcting a detected symptom announces "Fever changed to No. Select Update analysis to analyse again." |
| 3 | "Date range presets" and "Trend display" are named groups. The cohort bar chart container ("Whole observed cohort outcome distribution", in bar mode) had the same problem and is fixed too. |
| 4 | All 8 tables are named, for example "Symptom distribution", "Sankey flows", "Daily testing data" and "Does a score match reality?". |
| 5 | Each Sankey node and flow has one name and no duplicate description. Mouse users keep the hover readout. |
| 6 | Moving the Virus Tracker slider announces one readout. The test-count line is still visible. |
| 7 | Applying Symptom Watch filters now speaks 2 loading messages instead of 8 items. The chart readouts are live only while the pointer or keyboard focus is inside their section (`components/surveillance/useInteractionLive.js`). |
| 9 | The date-range error is linked to both date fields. |
| 10 | The display-window landmark is named "Chart display window", from its heading. |
| 11 | Each disclosure says what it belongs to, for example "Sources: Wash your hands" and "Show as a table: Retrain it 20 times, get 20 answers". The suffix is visually hidden. |
| 12 | The alert speaks "The analysis could not be completed. Cannot reach the Germ Lab server." The error code, request ID and "Try again" are shown just below the alert, still readable. |
| 13 | "1 patient". |

Verification against the build from before the fixes, using the same backend:

* **Data equality:**
  * Virus Tracker: 4 states identical, covering the KPIs, every chart mark, the readouts, the tables and the date error.
  * Symptom Watch: 7 states compared. The only difference is the bar label text "1 patients" → "1 patient"; widths and counts are unchanged.
  * Germ Detective: 12 flows compared. The only difference is the new correction announcement.
* **Other pages:** home, Infection Map and Research Lab have identical computed styles, loaded directly and after navigation.
* **Germ Detective checks:** contrast found 0 failures in 672 text elements. Keyboard: 90 stops per state, all named and showing a focus ring. All controls are at least 44 px at 390 and 375 px. No horizontal overflow.
* **Tests:**
  * frontend 69/69, including new regression tests: tables have captions, labelled containers have roles, Sankey items have no duplicate `<title>`, and corrections announce the stored answer;
  * backend 458 passed, mounted 9/9, `git diff --check` clean;
  * your 11 original uncommitted diffs are byte-identical.

Changed files:

* `components/germ-detective/`: `ResearchNotes.jsx`, `DetectedSymptoms.jsx`, `SourceList.jsx`, `KnowledgeSections.jsx`, `TriageBanner.jsx`, `StatusPanels.jsx`, `copy.js` (new `announceCorrection`), `state.js` (new `correctedAnswer`, used by both the reducer and the announcement);
* `components/GermDetective.jsx`;
* `components/surveillance/`: `SurveillanceDashboard.jsx`, `SurveillanceTrend.jsx`, `CohortVisualization.jsx`, `CohortSankey.jsx`, `CohortSummary.jsx`, `CohortOutcomeTable.jsx`, `SymptomDistribution.jsx`, and the new `useInteractionLive.js`;
* `components/InfectionTrends.jsx`, `components/DateRangeFilter.jsx`, `css/germ-detective.css` (error layout);
* `tests/germDetectiveState.test.js`, `tests/scientific-design.test.js`.

Still open: finding 8 (the Virus Tracker chart's inner points) and the symbols in finding 14 wait for the VoiceOver check in section 5.
