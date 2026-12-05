# Zero to Tech — Hospital Infection Dashboard

A modular healthcare dashboard built with HTML, CSS, JavaScript ES Modules, and Anime.js.

This project is part of my journey from healthcare data analytics to full-stack development and data engineering. It focuses on building maintainable applications, interactive data visualizations, and scalable software architecture.

## 1. Project Overview

The Hospital Infection Dashboard is a frontend prototype designed to visualize hospital infection statistics and explore the integration of business intelligence, artificial intelligence, and healthcare data.

The project follows a modular architecture, separating presentation, business logic, navigation, and animation into independent components.

## 2. Features

- **Infection Statistics** — Display infection case counts.
- **BI Dashboard** — Interactive statistical cards.
- **Animated Counters** — Smooth numerical transitions powered by Anime.js.
- **Card Animations** — Staggered entrance, fade-in, and scaling effects.
- **Navigation** — Animated transitions between BI & AI and MAP pages.
- **AI Question & Answer** — A frontend interface prepared for future AI integration.
- **Infection Map** — A placeholder for future hospital infection mapping.
- **Accessibility** — Support for reduced-motion preferences and accessible interface elements.
- **Modular Architecture** — Independent JavaScript modules with a single application entry point.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| HTML5 | Page structure and semantic elements |
| CSS3 | Layout, styling, and transitions |
| JavaScript (ES6+) | Application logic |
| ES Modules | Modular architecture and dependency management |
| Anime.js v4 | Interactive animations |
| Git | Version control |
| GitHub | Source code management |
| VS Code | Development environment |

## 4. Project Structure

    zero-to-tech/
    ├── README.md
    └── frontend/
        ├── index.html
        ├── style.css
        └── js/
            ├── main.js
            ├── cards.js
            ├── score.js
            ├── nav.js
            └── qa.js

### Module Responsibilities

| File | Responsibility |
|---|---|
| index.html | Application structure |
| style.css | Visual presentation and layout |
| main.js | Application entry point and initialization |
| cards.js | Card entrance animations |
| score.js | Animated numerical counters |
| nav.js | Navigation and page transitions |
| qa.js | Question-and-answer interface |

## 5. System Architecture

The application follows the Single Entry Point pattern.

    index.html
        │
        ├── style.css
        │
        └── main.js
              │
              ├── cards.js ── Anime.js
              ├── score.js ── Anime.js
              ├── nav.js   ── Anime.js
              └── qa.js

The main.js module coordinates application initialization, while each feature module manages its own functionality and dependencies.

### Architecture Principles

- Separation of Concerns
- Modular Architecture
- Single Entry Point
- Loose Coupling
- Reusability
- Maintainability
- Scalability

## 6. ES Modules

The application uses native JavaScript ES Modules to organize functionality.

The HTML file loads a single JavaScript entry point:

    <script type="module" src="./js/main.js"></script>

The main module imports individual feature modules:

    import { animateCards } from './cards.js';
    import { animateScores } from './score.js';
    import { initNavigation } from './nav.js';
    import { initQA } from './qa.js';

Modules that require animations import Anime.js directly:

    import { animate, stagger }
        from 'https://cdn.jsdelivr.net/npm/animejs@4/+esm';

This approach avoids unnecessary global variables and improves dependency management.

## 7. Getting Started

### Prerequisites

- A modern web browser
- Git
- Visual Studio Code
- A local HTTP server
- Internet access for the Anime.js CDN

### Run with VS Code

1. Clone the repository to your local machine.
2. Open the project in Visual Studio Code.
3. Install the Live Server extension.
4. Open frontend/index.html.
5. Select Open with Live Server.

### Run with Python

From the project root directory, execute:

    python3 -m http.server 8000 --directory frontend

Open the following URL in your browser:

http://localhost:8000

No npm installation or frontend build process is currently required.

## 8. Development Roadmap

### Phase 1 — Frontend Foundation

- [x] HTML structure
- [x] CSS styling
- [x] JavaScript modularization
- [x] Single application entry point
- [x] Card animations
- [x] Animated numerical counters
- [x] Navigation transitions

### Phase 2 — Interactive Dashboard

- [ ] Responsive layout improvements
- [ ] Interactive BI charts
- [ ] Data filtering
- [ ] Dark mode
- [ ] Loading animations
- [ ] AI typing effects
- [ ] Error handling improvements

### Phase 3 — Backend Development

- [ ] Python backend
- [ ] FastAPI REST API
- [ ] PostgreSQL database integration
- [ ] API-based data retrieval
- [ ] Authentication and authorization
- [ ] Logging and monitoring

### Phase 4 — Data Engineering

- [ ] Healthcare data ingestion
- [ ] ETL pipelines
- [ ] Data transformation
- [ ] Data validation and quality checks
- [ ] Data modeling
- [ ] Automated reporting

### Phase 5 — AI Integration

- [ ] Large language model integration
- [ ] Natural language queries
- [ ] Healthcare knowledge retrieval
- [ ] AI-assisted data analysis
- [ ] Retrieval-Augmented Generation (RAG)

### Phase 6 — DevOps and Deployment

- [ ] Docker containerization
- [ ] Nginx configuration
- [ ] CI/CD with GitHub Actions
- [ ] Cloud deployment
- [ ] Automated testing
- [ ] Environment management

## 9. Learning Objectives

This project is designed to develop practical software engineering and data engineering skills through incremental development.

Key learning areas include:

- Frontend development
- JavaScript ES Modules
- Software architecture
- Dependency management
- REST API development
- Database integration
- Data engineering pipelines
- Healthcare data analytics
- AI application development
- Git and DevOps practices

## 10. Data Privacy and Security

This project is currently a learning prototype using demonstration data.

It does not contain real patient records or personally identifiable information.

Any future integration with healthcare systems must comply with applicable data protection, information security, and institutional privacy requirements.

### Mock Infection Data

`data/mockInfections.json` holds **synthetic** respiratory-infection lab results for 2026-06-01 to 2026-11-30. It contains no real patients, staff, campuses or order numbers; every identifier starts with `MOCK-`.

| Command | Purpose |
|---|---|
| `npm run mock:infections` | Regenerate the file (fixed seed, so output is identical every run) |
| `npm test` | Validate the data and check the file matches the generator |

To change the data, edit `CONFIG` or the seasonal curves in `scripts/generate-mock-infections.js`, then regenerate.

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
| `collectedAt`, `reportedAt` | `2026-08-03T09:15:00+08:00` | ISO 8601, Taiwan time |

Other arrays: `campuses`, `departments`, `wards` (with `departmentId` / `campusId`, the basis for ward- and department-level data scopes), `visitTypes`, `pathogens`, `testMethods`, `labTests`, and `severeCases` (severe COVID-19 / influenza A cases with report status).

Seasonal patterns (summer COVID-19 wave, autumn RSV, early-winter influenza) are illustrative only and are not epidemiological estimates.

### Mock Hospital Map Data

`data/mockHospitalMap.json` is a separate dataset for the MAP tab. It contains six fictional inpatient wards, 18 distinct synthetic patient cases (10 COVID-19 and 8 influenza), two manually assigned suspected clusters, and ward summaries for 2026-11-24 through 2026-11-30, using Melbourne local time.

- `wards`: fictional ward names, floors, bed capacities, and `mapRect` coordinates on a 1000 × 650 schematic canvas. These are not real hospital locations.
- `cases`: one row per distinct synthetic patient, including ward, pathogen, admission, symptom onset, detection time, symptoms, and optional `clusterId`.
- `clusters`: manually authored suspected-cluster scenarios with member case IDs; not an automated or clinical classification.
- `wardSummaries`: case counts over the fixed demo period, including wards with zero cases. These are new cases detected during the period, not current bed occupancy or active infections.
- `meta`: date range, counting definition, coordinate system, and simulation labels. Hospital acquisition is explicitly assigned for the demo, not inferred from admission timing.

For a future map component: `import hospitalMapData from "../data/mockHospitalMap.json";` then use `hospitalMapData.wards` for regions and join `wardSummaries` by `wardId`. The MAP component remains a placeholder so it can be built incrementally. This dataset does not modify `mockInfections.json` or the BI dashboard.

## 11. References

- [Anime.js](https://animejs.com/)
- [Anime.js Documentation](https://animejs.com/documentation/)
- [MDN — JavaScript Modules](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Modules)
- [Git Documentation](https://git-scm.com/doc)
- [GitHub Documentation](https://docs.github.com/)

---

**From Zero to Tech — Building knowledge, one project at a time.**
