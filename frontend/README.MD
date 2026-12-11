# GERM LAB! — Frontend

"Little germs. Big discoveries." A learning project on the way from healthcare data analytics to full-stack development: a Next.js site with a respiratory-infection dashboard (synthetic data) and **Germ Detective**, an educational symptom-reading tool backed by the FastAPI app in `../backend`. English only (Australia and US).

It is **not** a medical device and contains no real patient data.

## 1. Technology

| Technology | Purpose |
|---|---|
| Next.js 16 (App Router, `output: "export"`) | Pages, routing, static build |
| React 19 | Components |
| Anime.js 4 | Animations (off when `prefers-reduced-motion` is set) |
| Plain CSS with design tokens | Styling (`css/`) |
| Native SVG | Charts (no chart library) |
| `node --test` | Unit tests (no test framework) |

## 2. Project structure

```
frontend/
├── app/                    App Router pages (one folder per route)
│   ├── layout.jsx          Shared header, navigation, global CSS
│   ├── page.jsx            /           Home
│   ├── dashboard/page.jsx  /dashboard  Virus Tracker
│   ├── detective/page.jsx  /detective  Germ Detective
│   └── map/page.jsx        /map        Infection Map (placeholder)
├── components/             React components
│   └── germ-detective/     Germ Detective pieces, state reducer, copy text
├── lib/
│   ├── api.js              The only place that calls the backend
│   ├── infectionStatistics.js  Dashboard aggregation (pure functions)
│   └── motion.js           Shared animation helpers
├── data/                   Page text and synthetic mock data
├── css/                    Styles by area; tokens.css holds the design tokens
├── scripts/generate-mock-infections.js   Regenerates data/mockInfections.json
├── tests/                  node --test unit tests
└── next.config.mjs         Static export setting
```

| Page | Route | Data |
|---|---|---|
| Home | `/` | Static text (`data/pageData.js`) |
| Virus Tracker | `/dashboard` | `data/mockInfections.json`, read locally; no API call |
| Germ Detective | `/detective` | Backend API through `lib/api.js` |
| Infection Map | `/map` | Placeholder; no data yet |

`components/Header.jsx` and `components/Nav.jsx` are shared through `app/layout.jsx`. The current page is marked with `aria-current="page"`.

The full system (frontend + backend, request flow) is described in [docs/germ-detective/architecture-v4.md](../docs/germ-detective/architecture-v4.md).

## 3. Getting started

Prerequisites: Node.js and npm. The Germ Detective page also needs the backend running (see [backend/README.md](../backend/README.md)).

```bash
cd frontend
npm install
cp .env.example .env.local      # sets NEXT_PUBLIC_API_URL=http://localhost:8000
npm run dev                     # http://localhost:3000
```

| Command | Purpose |
|---|---|
| `npm run dev` | Development server with hot reload |
| `npm run build` | Static build into `out/` |
| `npm test` | Unit tests |
| `npm run mock:infections` | Regenerate the synthetic dataset |

`NEXT_PUBLIC_API_URL` is inlined at build time, so set it before `npm run build`.

**Static hosting:** `output: "export"` writes `index.html`, `dashboard.html`, `detective.html` and `map.html` into `out/`. Hosts such as Vercel, Netlify or nginx (`try_files $uri $uri.html`) serve them at clean URLs. A plain file server (`python -m http.server --directory out`) needs the `.html` suffix when a page is opened directly. `out/` and `.next/` are build output and are not committed.

## 4. Virus Tracker (BI dashboard)

### Mock infection data

`data/mockInfections.json` holds **synthetic** respiratory-infection lab results for 2026-06-01 to 2026-11-30. It contains no real patients, staff, campuses or order numbers; every identifier starts with `MOCK-`, and campus, department and ward names are generic.

To change the data, edit `CONFIG` or the seasonal curves in `scripts/generate-mock-infections.js`, then run `npm run mock:infections`. The generator uses a fixed seed, so the output is identical every run; `npm test` checks that the committed file matches it.

**Grain:** one row in `labResults` = one result item of one lab order (a combined Flu A/B test produces two rows).

| Field | Example | Notes |
|---|---|---|
| `resultId` / `orderId` / `patientId` | `MOCK-R000001` | Synthetic identifiers |
| `age`, `sex` | `76`, `M` | `sex`: `M` or `F` |
| `visitType` | `inpatient` | `inpatient` / `emergency` / `outpatient` |
| `campusId`, `departmentId` | `MAIN`, `MED` | See `campuses`, `departments` |
| `wardId`, `admissionDate` | `6A`, `2026-08-01` | Inpatients only; `null` otherwise |
| `testCode`, `method` | `MOCK-FLUAG`, `rapid` | See `labTests`; `rapid` or `pcr` |
| `pathogenId` | `FLU_A` | `COVID19` / `FLU_A` / `FLU_B` / `RSV` |
| `result` | `Positive` | `Positive` or `Negative` |
| `collectedAt`, `reportedAt` | `2026-08-03T09:15:00+08:00` | ISO 8601, UTC+08:00 |

Other arrays: `campuses`, `departments`, `wards` (with `departmentId` / `campusId`, the basis for ward- and department-level data scopes), `visitTypes`, `pathogens`, `testMethods`, `labTests`, and `severeCases` (severe COVID-19 / influenza A cases with report status). Code joins on `id` fields, never on names.

Seasonal patterns (summer COVID-19 wave, autumn RSV, early-winter influenza) are illustrative only and are not epidemiological estimates.

### Date filters and metrics (Demo v1)

Default range: November 2026; choose start/end dates or **All dates** for the full dataset. Dates are inclusive and use the source collection date (UTC+08:00), not browser time or report date.

Demo definitions confirmed by the requester:
- Positivity is positive result items / positive and negative result items, separately for COVID-19, Influenza A and Influenza B. Repeat tests count; each panel pathogen is a separate result item. No tests displays — rather than 0%.
- New cases count the earliest positive collection date per patient and pathogen across the entire dataset, before filtering by date. Subsequent positives are not new cases. This is first observed positivity within the synthetic dataset, not a lifetime-first diagnosis or a reinfection definition.
- The daily table includes zero days. Totals add pathogen-specific cases and do not deduplicate patients across pathogens. Includes inpatient, outpatient and emergency visits; RSV is excluded. No hospital-acquisition classification is inferred.

`lib/infectionStatistics.js` handles aggregation, `components/DateRangeFilter.jsx` handles date input, and `components/BIDashboard.jsx` renders the cards and daily table.

### Charts and tables

`components/InfectionTrends.jsx` renders native SVG charts. The daily combo chart shows test-result items and positive-result items (not new unique patients). The positivity chart shows COVID-19 and pooled influenza A/B rates; influenza uses summed positive items divided by summed test items. Zero denominators break lines. Checkboxes toggle series and the keyboard-accessible date slider shows exact values. Both charts follow the date filter; the first-positive daily case table remains in a disclosure. No staff ratio controls are offered because the dataset has no staff identity field.

On phones the data tables scroll sideways inside their own keyboard-focusable box, with the date column fixed ([responsive-tables.md](../docs/germ-detective/responsive-tables.md)).

## 5. Germ Detective (symptom clues, educational only)

`components/GermDetective.jsx` is the `/detective` page. Users type symptoms in English (Australian and US wording) or tap the symptom cards. Text in another language is not read; the page shows an English notice saying so. The backend (`POST /api/symptoms/analyze`) uses rules, not an LLM, to read each symptom as present, absent, uncertain or unknown. It asks at most three follow-up questions per round and shows CDC emergency warning signs first when one matches. Test information (`GET /api/knowledge/tests`) and prevention tips (`GET /api/knowledge/prevention`) come from `backend/data/medical_knowledge.json`, and every item cites a CDC source.

- **Safety notice:** `components/germ-detective/SafetyNotice.jsx` is always visible under the input, before and after an analysis; never collapsed or in a tooltip. See [medical-safety.md](../docs/germ-detective/medical-safety.md).
- **No probabilities:** there is no validated model, so COVID-19, Influenza A and Influenza B always show "Not available".
- **Research notes:** a collapsed section that explains why there is no percentage. It loads `GET /api/research/covidpred` only when opened. That endpoint returns population-level figures only, with no user input: the paper's AUROC compared with our re-check, a calibration chart and the spread across random seeds. Details are in `backend/models/covidpred-repro-v1/model-card.md`.
- **API calls:** all go through `lib/api.js` (`analyzeSymptoms`, `getTestInformation`, `getPreventionInformation`, `getCovidpredResearch`). Each request carries an `X-Request-ID`; errors become an `ApiError` with that ID so a failure can be found in the backend log.
- **Code layout:** `components/germ-detective/` holds the state reducer (`state.js`, tested in `tests/germDetectiveState.test.js`), the UI text (`copy.js`) and the UI pieces. The SVG mascots are shared by the whole site, in `components/Mascots.jsx`. Styles are in `css/germ-detective.css`.

## 6. Design system

- **Design tokens:** `css/tokens.css` is the only place that defines colours, borders, shadows and fonts (`--color-background`, `--color-surface`, `--color-ink`, `--color-covid`, `--color-influenza`, `--color-accent`, `--border-width`, `--border-radius`, `--shadow-cartoon`, `--font-heading`, `--font-body` …). COVID-19 is green and influenza is orange. Pastels are fills behind dark ink text, never text colours.
- **Shared building blocks:** `css/cartoon.css` (`.cartoon-card`, `.cartoon-button`, `.cartoon-input`, `.cartoon-badge`, focus ring), `components/PageHeading.jsx` (page hero with the page's only `<h1>`; tones butter, matcha, lavender, sky) and `components/StatePanel.jsx` (loading / empty / error).
- **Charts:** series colours were checked for colour-blind separation. The influenza line is also dashed, legends use ink text with a colour swatch, and every chart has a table view.

## 7. Tests

`npm test` runs `tests/*.test.js` with Node's built-in test runner:

| File | Checks |
|---|---|
| `mockInfections.test.js` | Data is valid, synthetic, and matches the generator |
| `infectionStatistics.test.js` | Positivity, new-case and daily-table rules |
| `germDetectiveState.test.js` | Germ Detective state reducer and request building |
| `researchChart.test.js` | Research chart geometry |
| `copyRules.test.js` | No reassuring or diagnostic wording; safety notice wording; no non-English UI text |

How to run every test and benchmark in the project: [docs/germ-detective/testing.md](../docs/germ-detective/testing.md).

## 8. Data privacy

This is a learning prototype using synthetic demonstration data. It contains no real patient records or personally identifiable information. Germ Detective does not store or log what users type. Any future integration with healthcare systems must comply with applicable data protection, information security and institutional privacy requirements.

## 9. History

The first version of this frontend (plain HTML, CSS and ES modules with a single `index.html`) was replaced by the Next.js app. It is kept in the git history only.

---

**From Zero to Tech — Building knowledge, one project at a time.**
