# Learning guide: the Scientific Minimalism design

Status: design approved. **All four stages are approved:** Virus Tracker with header and navigation, Symptom Watch,
Germ Detective, and Research Lab ([Stage 4 report](visual-pilot-stage-4/README.md)).
**Stage 5 (home and Infection Map) is approved (2026-12-12)** ([Stage 5 report](visual-pilot-stage-5/README.md)).
Implementation reports: [Stage 1](visual-pilot-stage-1/README.md), [Stage 2](visual-pilot-stage-2/README.md),
[Stage 3](visual-pilot-stage-3/README.md). Section 11 below walks through the real code.

Visual proposal (private canvas): page "Final · Scientific Minimalism" in the Germ Lab design artifact.

This guide explains *why* the design and the planned code changes look the way they do, so you can read the
implementation later and recognise each decision.

---

## 1. What changes and what does not

| Changes (presentation) | Does not change (behaviour and data) |
|---|---|
| Colours, type, spacing, borders, radii | API calls, contracts and responses |
| Page headers, navigation styling, icons | Metric definitions and calculations |
| KPI layout, chart styling, motion | Cohort filters, date filters, Apply buttons |
| Tone of interface copy | Medical safety notice, triage text, API text |
| Research Lab reading order | Research results, provenance, the four tabs and their controls |

Rule of thumb for the implementation: **if a change touches a calculation, a fetch or a reducer, it is out of scope.**

## 2. Where the design comes from

* **Proposal B (Scientific Editorial)** gives the foundation: top navigation, serif headings, figures with a
  caption, units, a source line and a table, and the Research Lab written like a paper.
* **Proposal A (Linear-inspired)** contributes the compact KPI strip, segmented controls and small radii.
* The result is one system, not two styles side by side.

## 3. Design tokens: one source of truth

All visual values live in `frontend/css/tokens.css`. Components never write their own hex values; they read
variables such as `--color-text` or `--color-covid`.

Why this matters here:

* The charts already read colours through CSS variables (`lib/surveillance.js`, `lib/cohort-outcomes.js`).
  Changing a token value recolours every chart, legend and Sankey flow without editing JavaScript.
* During migration, old names (`--color-ink`, `--border`, `--shadow-cartoon`) stay as **aliases** that point
  to new tokens. Unmigrated files keep working (Open-Closed Principle). The aliases are removed at the end, and a
  search proves none remain.
* `germ-detective.css` has its own `--gd-*` tokens. Mapping them onto the global tokens removes a second
  palette (Single Source of Truth).

> **Implementation note (Stage 1).** The pilot did *not* turn the old names into aliases yet. Aliasing would
> restyle every page at once, and Stage 1 had to leave unmigrated pages untouched. Instead the new values have their own
> prefix (`--gl-color-text`, `--gl-space-4`, ...), and only migrated pages read them. The aliasing step moves
> to the end of the migration, when every page uses the new look. See section 11.1.

## 4. Colour and accessibility, step by step

### 4.1 Contrast (WCAG 2.x)

Contrast ratio = (L1 + 0.05) / (L2 + 0.05), using relative luminance. Thresholds:

* Text: at least **4.5:1**.
* Graphics and input borders: at least **3:1**.
* Decorative dividers have no minimum, so `#E4E6EB` is used only for dividers, never for input outlines.

That is why your palette gained partners. `#747984` (4.37:1) became `#6B707B` (4.97:1). Influenza `#D99A60`
(2.40:1) stays as a fill, with `#B87A3D` for lines and `#9A5B22` for text.

### 4.2 Colour-vision deficiency (CVD)

Two series must look different to people with protanopia, deuteranopia or tritanopia. The check:

1. Simulate each colour with the Machado et al. (2009) matrices, in linear RGB.
2. Convert to OKLab, a perceptual colour space, and measure the distance ΔE (×100).
3. Targets: normal vision ΔE ≥ 15; simulated CVD ΔE ≥ 8.

Results:

| Series set | Outcome |
|---|---|
| COVID-19 vs influenza | Passes (≥ 22 in every simulation). |
| The 7 old symptom colours | Failed on 5 pairs. Fever also reused the reserved alert red. |
| New symptom set | Every pair is ≥ 17.8 normal and ≥ 9.0 under every simulation. It needs your approval. |
| Influenza B line | Moves from `#9F4F16` to `#7A4E9C`, because the old brown was too close to the influenza orange. |

The new symptom set was found by a small search over colours that already pass contrast.

Colour is never the only cue. Every line also has a dash pattern, a legend button with a line sample, and a value
in the readout row.

Limit: simulation is not user testing. Forced-colors mode and 200% zoom are checked in the browser during the
pilot. The verification script used for these numbers is dependency-free Python (`validate_colors.py`, currently
in the session scratchpad); the plan keeps an equivalent check next to the tokens.

## 5. Typography and spacing

* Fonts are **system fonts only**. Nothing is downloaded. Headings use a serif stack ('Iowan Old Style',
  Palatino, Georgia), which gives the editorial "paper" feel. Body text uses `system-ui`. Numbers use tabular
  figures so columns line up.
* Spacing follows a 4-px scale (4, 8, 12, 16, 24, 32, 48, 64). A fixed scale keeps rhythm consistent without
  judging each gap by eye.

## 6. Components: why one KpiStrip

Today four places build their own KPI cards: `PathogenSummary`, `SymptomSnapshot`, research `Cards` and the
cohort summary. The plan uses **one** `KpiStrip` with the props `{label, value, detail, series?}`.

* **DRY:** one implementation to test and to fix.
* **Honesty:** the `detail` line always carries the denominator or the comparison, so a percentage never
  appears without its counts.
* **Static numbers:** the count-up animation is removed. `AnimatedNumber` keeps its accessible label, but the
  value is shown immediately. Moving numbers are decorative, and they briefly show wrong values.

## 7. Charts: honest drawing rules

These rules already exist in the code. The restyle must not break them.

* `null` means unavailable, so the **line breaks**. It is never drawn at 0 and never interpolated.
* A single supported value between gaps is drawn as a dot, so it doesn't disappear.
* Observed-only laboratory evidence is shown as **hollow markers that are never connected**.
* Rolling averages need seven complete calendar days. That is why Symptom Watch shows a gap from 20 to 26
  November: the symptom feed was partial on 20 November.

New presentation rules:

* Direct labels at the end of each line on wide screens, written in text colour.
* A readout row under the chart, announced with `aria-live`, replaces the floating SVG tooltip card.
  *(Stage 1 kept the tooltip, restyled flat, next to the readout, so the existing chart interactions stay
  exactly as they were.)*
* Each filter group states its scope:

| Filter group | Scope label |
|---|---|
| Page filters | "Changes every count" |
| Chart display window | "Charts only" |
| Cohort filters | "This section only" |

The display window and the cohort filters were easy to confuse before.

## 8. Research Lab as a paper

Each tab is presented in seven sections: Abstract, Methods, Data provenance, Results, Definitions,
Reproducibility, Limitations.

* Definitions, limitations and provenance come **verbatim from the API metadata**
  (`backend/services/research_lab_service.py`). The page does not write its own scientific claims.
* Abstract and Methods for each tab are assembled only from sentences that already exist in the UI or the
  metadata, and they quote the claim boundary ("no predictive capability established").
* The existing browser tests rely on `.rl-legend` buttons, the dash pattern `5 4`, marker circle counts and the
  `clip-path`. The design keeps all of them; for example, research charts keep a crosshair without a selection
  circle.

## 9. Responsive design

| Width | Layout |
|---|---|
| ≥ 900 px | Full top navigation with icons |
| < 900 px | A Menu button. The full navigation measured about 850 px wide, so it would overflow on a 768 px tablet. |
| < 600 px | One column, 16-px gutters, 44-px touch targets. KPI strips use two columns. Charts drop end labels; the legend and readout keep identity. |

Every mockup was rendered in a headless browser at 1440, 768, 390 and 375 px and checked for horizontal overflow.

*Stage 1 note:* the Virus Tracker charts keep their 600 px minimum width and scroll sideways inside a labelled
region on phones, so their end labels stay (they can't collide at that width). The implemented page was checked at
1440, 1280, 901, 899, 768, 390 and 375 px.

## 10. How the work is split (Separation of Concerns)

| Phase | Scope | Why this order |
|---|---|---|
| 1. Pilot | Tokens, shared CSS, header and navigation, page header, state panel, Virus Tracker | The smallest page proves the system first. |
| 2 | Symptom Watch | Mostly CSS, because colours already come from tokens. |
| 3 | Germ Detective | It has its own 600-line stylesheet and safety-critical copy, tested by `copyRules.test.js`. |
| 4 | Research Lab | It has your uncommitted work, so it goes last, after you commit or stash it yourself. |

Each phase ends with the existing tests (`npm test`, the mounted research regression page, unchanged backend
tests), data-equality checks, a keyboard and screen-reader pass, and your review.

I do not commit, push or deploy.

## 11. Implementation walkthrough: Visual Pilot Stage 1

Each example shows the real code, **what** it does, **why** it is written that way, and which principle it
follows. File paths are relative to `frontend/`.

### 11.1 Tokens with their own prefix (`css/tokens.css`)

```css
--gl-color-text: #20242C;
--gl-color-text-secondary: #6B707B;
--gl-color-covid: #5289D8;
--gl-color-influenza-line: #B87A3D;
--gl-space-4: 16px;
--gl-focus-ring: 2px solid var(--gl-color-accent);
```

* **What:** every colour, size and spacing value of the new design, as named CSS variables.
* **Why the `gl-` prefix:** the cartoon pages still read `--color-ink`, `--border` and so on. New names can't
  change them by accident, so both designs can live side by side during the migration.
* **Principle:** *Open-Closed*. The token file was extended (a block appended), not edited. *Single Source of
  Truth*: a component never writes `#20242C`; it writes `var(--gl-color-text)`.

### 11.2 Opting a page in (`app/dashboard/page.jsx`, `css/scientific.css`)

```jsx
<div className="page gl-scope">
    <PageHeader eyebrow={dashboardData.eyebrow} title={dashboardData.title} dek={dashboardData.dek} meta={dashboardData.meta} />
    <BIDashboard />
</div>
```

```css
body:has(.gl-scope) { background: var(--gl-color-background); background-image: none; }
.gl-scope .cartoon-input { border: var(--gl-border-control); border-radius: var(--gl-radius-control); }
```

* **What:** the class `gl-scope` switches one page to the new look. `body:has(.gl-scope)` changes the page
  background only while such a page is on screen.
* **Why:** `scientific.css` is loaded on every route (by `app/layout.jsx`). Without a scope it would restyle
  every page. A test (`every rule in scientific.css is a gl- class or inside .gl-scope`) reads the stylesheet
  and fails if someone adds an unscoped rule.
* **Why the shared input keeps its class name:** `DateRangeFilter` is also used by Symptom Watch. Changing
  its markup would change that page too. The scoped selector restyles it only inside the pilot.
* **Principle:** *Open-Closed* again, because existing components are restyled from outside and not modified.

### 11.3 A stylesheet that stays loaded (`css/bi.css`)

In a Next.js app, CSS imported by a component stays in the page after you navigate away. This was measured:
after going from the Virus Tracker to Symptom Watch, the old `.date-range-filter` rule from `bi.css` was
still styling Symptom Watch's filter. So:

```css
.bi-dashboard .trend-toggle { border: var(--gl-border-control); }      /* every new rule: scoped */
.date-range-filter { background: var(--color-butter); }                /* old shared block: unchanged on purpose */
```

* **What:** new rules only match inside `.bi-dashboard`. The one old shared block is kept byte-for-byte, so
  Symptom Watch looks exactly as before.
* **Evidence:** a script compared the computed styles of every element on the five other pages, on a direct
  load and after navigating from the Virus Tracker. They were identical in all 20 cases.
* **Principle:** *least surprise* and *traceability*. The comment above the block says why it is still there
  and when to remove it.

### 11.4 Logic out of the component (`lib/pathogenSummary.js`)

```js
export function summarizePathogenGroups(daily) {
    return pathogenGroups.map((group) => {
        const days = daily.map((day) => ({ date: day.date,
            tests: group.pathogens.reduce((sum, id) => sum + day.tests[id], 0),
            positives: group.pathogens.reduce((sum, id) => sum + day.positives[id], 0) }));
        const total = days.reduce((sum, day) => sum + day.tests, 0);
        const positives = days.reduce((sum, day) => sum + day.positives, 0);
        return { ...group, total, positives, positivity: total ? positives / total * 100 : null, ... };
    });
}
```

* **What:** the same lines that used to sit inside `PathogenSummary.jsx`, moved unchanged into a plain
  function. Influenza A and B are pooled by adding counts, not by averaging percentages.
* **Why:** a React component is hard to test without a browser. A plain function can be tested in one line:
  the test checks that November gives 1 of 98 and 42 of 244, the same as `summarizeInfections`'s own
  per-pathogen totals.
* **Principle:** *Single Responsibility*. The library computes, `lib/format.js` formats ("—" for `null`,
  never 0%), and `PathogenSummary` only words the result. *Separation of Concerns*: data → text → layout.

### 11.5 One presentational KPI component (`components/KpiStrip.jsx`)

```jsx
<dl className="gl-kpi" aria-label={label}>
  {items.map((item) => (
    <div key={item.id} className="gl-kpi__item">
      <dt className="gl-kpi__label">{item.series && <SeriesSwatch {...item.series} />}{item.label}</dt>
      <dd className="gl-kpi__value">{item.value}</dd>
      {item.detail && <dd className="gl-kpi__detail">{item.detail}</dd>}
    </div>
  ))}
</dl>
```

* **What:** a label, a value and a detail line per item, in a description list so screen readers pair each
  label with its value.
* **Why it calculates nothing:** it receives finished strings. The same component can show Symptom Watch or
  Research figures later without knowing anything about them (*Interface Segregation*: the props are only
  what a KPI needs).
* **Honesty rule in code:** `PathogenSummary` always fills `detail` with the numerator and denominator
  ("42 positive of 244 test result items"), so a percentage never appears alone.

### 11.6 Chart colours that can't drift (`lib/chartTheme.js`)

```js
export const virusTrackerChart = { covid: "#5289D8", flu: "#B87A3D", tests: "#C9D3DE", border: "#8A8F99", ... };
export const virusTrackerDashes = { covid: undefined, flu: "6 4" };
```

* **What:** literal colours for SVG attributes such as `stroke={colors.covid}`.
* **Why literals:** SVG presentation attributes keep working without the stylesheet, which is useful for
  exports and tests. The cost is a second copy of each value, so a test compares each one with its token and
  fails on any difference.
* **Why the dash:** colour alone is not enough. Influenza is dashed in the chart, the legend, the KPI swatch
  and the tooltip.

### 11.7 Restyling a chart without touching its numbers (`components/InfectionTrends.jsx`)

Unchanged: `rate`, `linePath` (it breaks the line at `null`), `xAt`, `yAt`, `maxTests`, `maxRate` and `detail`.
Changed: colours, stroke widths, panel order, headings, and new end labels:

```js
function endLabels(rows, keys, max) {
    const labels = keys.map((key) => {
        const last = rows.findLastIndex((day) => day[key] !== null);
        return last < 0 ? null : { key, y: yAt(rows[last][key], max) };
    }).filter(Boolean).sort((a, b) => a.y - b.y);
    if (labels.length === 2 && labels[1].y - labels[0].y < LABEL_GAP) labels[1].y = labels[0].y + LABEL_GAP;
    return labels;
}
```

* **What:** writes "COVID-19" and "Influenza A+B" at the right edge, level with each line's last real value,
  and pushes the labels apart when they would overlap.
* **Why the view box grew (1080 → 1160):** room for the labels. The plot area did not move (it still ends at
  x = 1032), so every point is drawn at exactly the same coordinates as before. The hover handler now divides
  by the same `VIEW_WIDTH` constant, so hovering still picks the right day.
* **How we know nothing moved:** the before and after builds were compared path by path, circle by circle and
  bar by bar for three date ranges. They were identical.
* **Accessibility fix:** the light bar fill is only 1.52:1 on white, so each bar gets a 2 px top edge in
  #8A8F99 (3.25:1).

### 11.8 A default that protects other pages (`components/StatePanel.jsx`)

```jsx
export default function StatePanel({ kind = "empty", title, children, appearance = "cartoon" }) {
    const scientific = appearance === "scientific";
    ...
    {scientific ? <Icon name={ICON[kind]} className="gl-icon state-panel__icon" /> : <Detective mood={MOOD[kind]} size={72} />}
```

* **What:** one new prop. The Virus Tracker passes `appearance="scientific"`; the other four pages pass
  nothing and keep the detective.
* **Principle:** *Liskov Substitution* in a small way. Every existing caller gets exactly the old behaviour,
  and the `role` (`status` or `alert`) is the same in both appearances.

### 11.9 The Menu button (`components/Nav.jsx`)

* **What:** below 900 px the links collapse behind a "Menu" button with `aria-expanded` and `aria-controls`.
  Escape closes the menu and returns focus to the button; an outside click, choosing a link, or a route change
  also closes it.
* **Why 900 px:** the full navigation measured about 850 px wide, so it overflowed on a 768 px tablet.
* **Why the listeners exist only while it is open:** nothing listens to every key press on the page when the
  menu is closed. This is the only new runtime JavaScript in the pilot.

### 11.10 Where each responsibility lives

| Concern | File |
|---|---|
| Visual values | `css/tokens.css` (`--gl-*`) |
| Page opt-in and shared-control restyle | `css/scientific.css` |
| Virus Tracker layout | `css/bi.css` (scoped to `.bi-dashboard`) |
| Statistics | `lib/infectionStatistics.js` (unchanged), `lib/pathogenSummary.js` (moved unchanged) |
| Number text | `lib/format.js` |
| Chart colours for SVG | `lib/chartTheme.js` (tested against tokens) |
| Copy | `data/pageData.js`, `data/siteData.js` |
| Presentation | `PageHeader`, `KpiStrip`, `StatePanel`, `Icon` |

### 11.11 Stage 2: re-pointing variables instead of editing chart code (`css/scientific.css`)

```css
.gl-scope {
    --color-symptom-fever: var(--gl-color-symptom-fever);
    --color-influenza-b-line: var(--gl-color-influenza-b-line);
}
```

* **What:** Symptom Watch's chart code colours marks with `var(--color-symptom-fever)` and similar. Inside a
  `.gl-scope` page, those names now point at the approved palette.
* **Why not change the global value:** Research Lab uses `--color-influenza-b-line` and
  `--color-covid-line` too. A global change would recolour a page that is out of scope. CSS custom
  properties inherit down the tree, so a value set on `.gl-scope` reaches only that page's marks.
* **Principle:** *Dependency Inversion* in CSS form. The charts depend on a named variable, not on a colour,
  so the colour can be swapped without touching `lib/surveillance.js`. A test checks both sides: the scoped
  values are the approved ones, and the global ones are unchanged.

### 11.12 Robust dividers for any number of KPIs (`css/scientific.css`)

```css
.gl-kpi__item::after {
    content: ""; position: absolute; inset: 0 -1px -1px 0;
    border-right: var(--gl-border); border-bottom: var(--gl-border);
}
```

* **Problem:** Stage 1 drew dividers by letting a grey background show through 1 px grid gaps. With 9 KPIs
  in rows of 4, the empty cells of the last row turned grey.
* **Fix:** each item draws its own right and bottom rule into the gap. Rules on the outer edge fall outside the
  strip and are clipped by `overflow: hidden`, so the result is correct for any count.
* **Lesson:** a shared component's CSS trick must hold for every consumer, not only the first page. The
  comparison script showed exactly one changed property on the Virus Tracker, as expected.

### 11.13 Scope labels make filters honest

Symptom Watch has three control groups that do different things. Each heading now carries a tag:
"Changes every count" (page filters), "Charts only" (display window) and "This section only" (cohort
filters). Only the wording and the tags changed; the existing Apply buttons still decide when data reloads.

### 11.14 Stage 3: removing decoration without touching medical content (Germ Detective)

* **What changed:** the cartoon header, mascots, emoji, step numbers (①–⑦), nicknames ("Covy", "Fluffy") and
  pop-in animations stopped rendering. Their files and data (`Mascots.jsx`, `TEST_ICONS`, `PREVENTION_ICONS`,
  `AnimatedNumber.jsx`, `lib/motion.js`) are still in the repository; they are simply no longer imported here.
* **What did not change:** the safety notice, the emergency banner and its warning signs, every "Not available"
  reason, the research notes, the reducer, the request body and the API calls. `copyRules.test.js` still checks
  every string against `docs/germ-detective/forbidden-copy.json`, and now also checks the new page header.
* **How we know:** a script drove both builds through 12 flows (the three examples, answering and skipping the
  follow-up questions, two warning-sign cases, symptom cards only, a correction followed by "Update analysis", and
  one flow with synthetic estimates) and compared every value shown. All 12 were identical.
* **Principle:** *Separation of Concerns*. Decoration lived in its own components and spans, so it could be
  removed without editing logic. The one place they were mixed was the percentage: `AnimatedNumber` both
  formatted the number and animated it. It is replaced by `formatNumber` from `lib/format.js`, which returns
  the same text, so the value is now shown at once.

### 11.15 Heading levels follow the page, not the component

Before Stage 3 the tool's name was an `h2` inside the component and the page had a hidden `h1`. Now the page
header shows a visible `h1`, so every section heading moves up one level (`h3` → `h2`, `h4` → `h3`). Screen-reader
users who jump by heading now get the same outline sighted users see: page title, then sections, then items.

### 11.16 Contrast depends on the background, so measure it in place

The secondary grey (`--gl-color-text-secondary`) passes on white (4.95:1) and on the page background (4.67:1),
but on the alert and accent tints it drops to about 4.4:1, just under 4.5:1. Unit tests check token pairs. The
browser check measured each text element against its actual background, and that is how this case was found.
On tinted surfaces, secondary text now uses the main text colour.

**Lesson:** a colour token passing its contrast test does not mean every place it is used passes.

### 11.17 A scoped stylesheet also fixes old leaks

The old Germ Detective stylesheet had one unscoped rule, `.gd-virus { animation: gd-bob … }`. Next.js keeps a
page's CSS loaded after client-side navigation, so the home page's mascots started bobbing only after you had
visited Germ Detective. The rewritten file scopes every rule to `.germ-detective`, and a test now enforces this.
The home page looks the same however you reach it.

### 11.18 Stage 4: a tab written like a paper (`components/research/Paper.jsx`)

```jsx
<ResearchPaper tab="baseline" catalog={catalog} state={state}>
    {/* controls */}
    <ResearchState state={state}>{d => /* cards, charts, tables */}</ResearchState>
</ResearchPaper>
```

* **What:** every Research Lab tab is wrapped in `ResearchPaper`, which renders Contents and seven numbered
  sections. The tab's own content becomes section 4, Results. The tab components did not change otherwise.
* **Where the words come from:** Definitions, Limitations and Data provenance are the API's `metadata` fields,
  rendered as they arrive. Abstract and Methods (`copy.js`) reuse sentences the tabs already showed. Two short
  texts come from the approved mockup. No new scientific claim is written in the frontend.
* **While loading or after an error:** there is no metadata yet, so those sections say "Shown when the results
  have loaded." instead of showing stale or invented text.
* **Principle:** *Single Responsibility* and *Open–Closed*. The paper layout is one component that knows nothing
  about baselines or correlations. Each tab supplies its results, and adding a fifth tab means adding one
  `tabCopy` entry, not editing the layout.

### 11.19 Naming chart colours by role, not by hue (`css/research-lab.css`)

```css
.research-lab {
    --rl-primary: var(--gl-color-accent);       /* observation, signal */
    --rl-reference: var(--gl-color-reference);  /* historical mean (dashed) */
    --rl-threshold: var(--gl-color-threshold);  /* threshold (dashed) */
}
```

```jsx
series={[{ key: "value", label: "Observation", color: "var(--rl-primary)" }, …]}
```

* **What:** the tabs used to pass literal colours (`"#286C89"`) or borrowed pathogen variables
  (`--color-covid-line` for a historical mean). Now they pass a role, and the stylesheet decides the colour.
* **Why:** a historical mean is not COVID-19. Borrowing a pathogen colour made the mean look like a pathogen
  series. On the Time Machine, the symptom line and the COVID-19 line were also both blue. The symptom line now
  uses the near-black text colour.
* **How we checked:** every pair was run through the Stage 1 validator (contrast on white, ΔE under simulated
  colour blindness). The weakest pair is 14.3, against a target of 8. Every series after the first is also dashed.

### 11.20 Moving sentences is a change you can test

Moving a sentence from Results into Abstract could silently drop or alter it. The comparison script therefore
treats moved sentences explicitly. It removes them from the "before" Results, and a second check confirms that each
one appears word for word in the "after" Abstract or Methods of the same flow, with its live count (60, 10,440, 22, 8). Everything
else, 6,165 table rows across 13 flows, had to stay identical, and it did.

**Lesson:** when a redesign rearranges text, decide which differences you expect before comparing, and make
the script prove each expected difference instead of ignoring it.

### 11.21 Reuse the shared rule instead of re-drawing it

The first version of `research-lab.css` drew its own disclosure chevron. It looked identical, but it was more
specific than the shared `.gl-scope details > summary::before` rule. So it also overrode the shared
`prefers-reduced-motion` rule, and the chevron kept animating for people who asked for less motion. Deleting the
copy fixed it. A second copy of a rule does not inherit the first one's fixes.

### 11.22 Stage 5: a map that does not rely on colour (`components/WardMap.jsx`)

The Infection Map shows a **hypothetical** example: three wards drawn as rooms holding bed tiles. The data lives in
`data/wardMapExample.js`, one short code string per room (`"NCNAN.NB"`), so the example is easy to read and change.
The page says three times that it is invented: in the header meta line, in a notice and in the home tag.

```jsx
<li className={`ward-bed ward-bed--${bed.status}`}>
    <span aria-hidden="true">{byId[bed.status].mark}</span>
    <span className="ward-visually-hidden">{bed.name}: {byId[bed.status].label}</span>
</li>
```

* **What:** each tile carries a letter (C, A, B, –), a border style (thick for a positive result, dashed for an
  empty bed) and the pathogen colour. A screen reader hears "Bed 2: Influenza A". Each ward also has its counts as
  text and a collapsible table of every bed.
* **Why:** the three pathogen colours alone fail for some readers and in greyscale print. With the letter and the
  border, a tile can be read with no colour at all; the colour only makes a cluster easier to spot.
* **Counting:** `lib/wardMap.js` counts beds by status and throws on an unknown status, so a typo in the example
  data fails a test instead of silently disappearing from the counts.
* **How we checked:** the tile tints use `color-mix()`, which the in-browser contrast script cannot parse, so the
  tiles were computed separately: letters at least 12.7:1, coloured borders at least 3.0:1 against their tint.

## 12. Glossary

| Term | Meaning |
|---|---|
| Token | A named design value (a CSS custom property) used instead of a raw number or hex code. |
| WCAG contrast | A ratio of brightness between text and background; higher is easier to read. |
| OKLab ΔE | A distance between two colours that roughly matches how different they look. |
| CVD simulation | Recomputing a colour as a person with a colour-vision deficiency would see it. |
| Direct label | A series name written next to its line instead of only in a legend. |
| Display window | Which dates a chart shows. It does not change any count. |
| Cohort filter | Which patients are included. It changes the counts. |
| Scope class | A class (`gl-scope`) that opts one page into new styles, so the rest of the site is unaffected. |
| `:has()` | A CSS selector that matches a parent by what it contains; used here as `body:has(.gl-scope)`. |
