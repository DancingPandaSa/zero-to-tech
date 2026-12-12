# Visual Pilot Stage 5: home and Infection Map

Status: **approved on 2026-12-12**, including the wording in section 3 and the hypothetical ward map. Nothing has been committed, pushed or deployed.

Evidence: [`evidence.json`](evidence.json). Screenshots: [`screenshots/`](screenshots/).
Earlier reports: [Stage 1](../visual-pilot-stage-1/README.md) to [Stage 4](../visual-pilot-stage-4/README.md).
Learning guide: section 11.22.

---

## 1. Summary

| Area | Result |
|---|---|
| Scope | The home page and the Infection Map page. These were the last two pages still in the cartoon style. |
| Home | The shared `PageHeader` replaces the cartoon header and the mascots. There is one flat entry per page, five in total: **Symptom Watch and Research Lab are added**. Each entry has an icon, the page name, one sentence and an optional status tag. |
| Infection Map | `PageHeader` and a plain panel holding a **hypothetical example** you asked for mid-stage: three schematic floor plans (emergency department, outpatient clinic, inpatient ward) showing which beds hold a patient with a positive COVID-19, influenza A or influenza B result. The page says in three places that the data is invented and no real patients are shown. Nothing is fetched; no API, calculation or data file changed. |
| Removed from view | The mascots, the emoji badge "🧪 Synthetic data", cartoon cards, shadows and the hover tilt. `Mascots.jsx` is kept. The cartoon `StatePanel` still uses it, but no page shows it now. |
| Other pages | Virus Tracker, Germ Detective, Symptom Watch and Research Lab have identical computed styles in 32 of 32 combinations: direct load, after navigating from home, and after navigating from the map, at 1440 and 390 px. |
| Tests | Frontend 73/73, build OK, `git diff --check` clean. No backend file changed. |

## 2. Changed files (7 modified, 3 added, none removed)

| File | Change |
|---|---|
| `app/page.jsx` | `.gl-scope` page with `PageHeader` and a list of links. Names, paths and icons come from `siteData.navigation`, so each page is named the same in the menu and on home. |
| `data/pageData.js` | `homeData` now holds only the header and one sentence per page, keyed by navigation id. `mapData` holds the header, section title, the "hypothetical example" notice and the legend title. |
| `css/home.css` | Rewritten with `--gl-*` tokens. Every rule is scoped to `.home-page`. |
| `app/map/page.jsx` | `.gl-scope` page with `PageHeader`. |
| `components/InfectionMap.jsx` | A `gl-panel` with an h2 "Ward map", the hypothetical-example notice, the legend and the three wards. |
| `components/WardMap.jsx` (new) | One ward: h3 and description, counts (occupied, then each positive result), the floor plan (rooms holding bed tiles) and a collapsible table with every bed's status. |
| `data/wardMapExample.js` (new) | The invented example: the five bed statuses (label and letter) and the three wards, written as one short code string per room. |
| `lib/wardMap.js` (new) | `wardCounts(ward, statuses)`: beds per status, total and occupied. It throws on a missing ward or an unknown status instead of counting it silently. |
| `css/map.css` | Rewritten and scoped to `.infection-map`: notice, legend, ward counts, floor plan, bed tiles and table. |
| `tests/scientific-design.test.js` | `home.css` and `map.css` are added to the scoping test. A new test checks that home lists every navigation page once, in order, that the map's "Example data" tag is text, and that neither page uses mascots, the cartoon header or emoji. A second test checks the map is labelled hypothetical, has the three wards, uses only known statuses with one distinct letter each, and has hidden labels and a table. A third tests `wardCounts` (normal, empty ward, unknown status, missing ward). |

## 3. Wording for your approval

| Where | Before | After |
|---|---|---|
| Home eyebrow / title | "Welcome to the lab" / "GERM LAB!" | none / "Germ Lab" |
| Home subtitle → dek | "Little germs. Big discoveries. Pick an experiment to start." | "Synthetic infection data, explored with care. Educational use only." |
| Home meta | none | "Five tools · Synthetic data · Not medical advice" |
| Virus Tracker entry | unchanged | "Daily COVID-19 and influenza test results, positivity and trends." |
| Germ Detective entry | "Describe symptoms and see which clues the detective finds — plus tests, prevention and research notes." | "Describe symptoms in plain English and see what the tool detects, with sourced tests and prevention." |
| Infection Map entry | "Where infections show up, ward by ward. Under construction." | "Infection distribution by ward, shown with a hypothetical example." + tag "Example data" |
| Symptom Watch entry (new) | none | "Daily patients with documented symptoms and laboratory-positive specimens in a synthetic dataset." |
| Research Lab entry (new) | none | "Precomputed, versioned analyses of a synthetic surveillance dataset, with their methods and limitations." |
| "Open →" on each card | shown | removed (the whole card is the link) |
| Map eyebrow / title / subtitle | "Experiment 03" / "Infection Map" / "Infection distribution by ward." | none / "Infection Map" / "Infection distribution by ward." |
| Map meta | none | "Hypothetical example · Not real patients" |
| Map section | "Ward map" + "🧪 Synthetic data" | "Ward map" |
| Map placeholder → notice | "Map content goes here." + "The ward map is still being built in the lab." | **Hypothetical example.** "Every bed and result on this page is invented to show how the map works. No real patients are shown." |
| Legend | none | "Legend": C COVID-19 · A Influenza A · B Influenza B · – No positive result · (dashed) Empty |
| Ward names and descriptions | none | "Emergency department": "Triage, resuscitation, treatment bays and isolation." · "Outpatient clinic": "Consulting rooms and the waiting area." · "Inpatient ward": "Four shared rooms and two single isolation rooms." |
| Ward counts | none | "Occupied: 12 of 14 · COVID-19: 4 · Influenza A: 2 · Influenza B: 1" (per ward) |
| Table toggle | none | "{Ward}: every bed as a table" |

The new Symptom Watch and Research Lab sentences are shortened from those pages' approved page-header deks.

## 4. Screenshots

| View | Files |
|---|---|
| Before | `before-{home,map}-{1440,390}.jpg` |
| After | `after-{home,map}-{1440,768,390,375}.jpg` |

No horizontal overflow and no console errors at any width.

## 5. Accessibility results

| Check | Result |
|---|---|
| Text contrast (measured in the browser against each element's real background) | Home and map visible text: no failures; the lowest is 4.67:1, for secondary text on the page background. The status tag uses the main text colour, because grey on a tint is below 4.5:1. The script also flags the clipped 1 px screen-reader labels inside bed tiles; those are not visible, and the script cannot parse the tiles' `color-mix()` background, so the tiles were computed separately (next row). |
| Bed tiles (computed, WCAG 2.x) | Letters on the 14 % tints: 12.7 to 13.3:1. Coloured borders: at least 3.5:1 against white and 3.0:1 against their own tint (COVID-19 3.04, Influenza A 3.06, Influenza B 5.05). "–" on white: 4.97:1; plain border 3.25:1. |
| Keyboard, at 1280 px | Home has five Tab stops, one per page in navigation order. Each is named and shows the 2 px focus ring. The map page has three Tab stops, one per "every bed as a table" toggle, each ringed. When a table is open its scroll region is also focusable. |
| Touch targets at 390 and 375 px | Every link is at least 44 px tall. |
| Headings | Home has an h1. The map page has an h1, an h2 "Ward map", then one h3 per ward. |
| Not colour alone | Each positive bed has its own letter (C, A, B) and a thick border; a bed with no positive result shows "–"; an empty bed has a dashed outline. Screen readers hear each bed as text ("Bed 2: Influenza A"), the counts are text, and every ward has a table. "Example data" on home is text. |
| Motion | No decorative motion. The 120 ms border-colour hover transition is turned off under `prefers-reduced-motion`. |

Not claimed: full WCAG conformance. No screen-reader session and no physical-device test was performed.

## 6. Limitations and open items

* The map is a **hypothetical example**, not a working feature. There is no ward data in the API or the synthetic dataset, so nothing
  connects the map to the other pages' numbers. Turning it into a real map needs a data contract first; that is outside this stage.
* The floor plans are schematic: rooms wrap to fit the screen, so their positions are not a real building layout.
* The cards' page names are not headings. A screen-reader user moves between them with Tab or the links list, not by heading.
  Each link's name is the page name followed by its sentence.
* `Mascots.jsx` and the cartoon `PageHeading` are now used by no page, apart from the cartoon `StatePanel` default, which
  no page uses either. They were kept; deleting them is your decision.
* `frontend/out/` (git-ignored) holds a verification build pointing at a temporary API address (port 8031). Rebuild with
  your usual settings before serving it, for example on port 3011.
