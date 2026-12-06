# Germ Detective documentation

Germ Detective is the symptom-reading feature of Germ Lab: an educational tool, **not** a medical device. English only (Australia and US).

## Current (v4, English)

| Document | What it covers |
|---|---|
| [architecture-v4.md](architecture-v4.md) | System, request flow, module inputs/outputs, before vs after |
| [symptom-extractor-v4.md](symptom-extractor-v4.md) | Why v4, decisions, root causes, freeze, **model card** |
| [benchmark-v4.md](benchmark-v4.md) | v3 vs v4 results, metric definitions, error analysis ([raw output](benchmarks/benchmark-v4-raw.md)) |
| [annotation-guidelines-v4.md](annotation-guidelines-v4.md) | How symptoms are labelled (status, experiencer, temporality) |
| [blind-v2-protocol.md](blind-v2-protocol.md) | How the independent blind set must be written and run |
| [medical-safety.md](medical-safety.md) | Safety rules, the safety notice, **pending medical rules**, limitations |
| [language-scope.md](language-scope.md) | English-only scope, API compatibility (`locale`, `input_notice`) |
| [dependencies.md](dependencies.md) | Runtime / dev / research packages, clean-runtime check, C++ task |
| [testing.md](testing.md) | How to run tests and benchmarks, removed Chinese tests |
| [responsive-tables.md](responsive-tables.md) | Mobile layout of the data tables, measurements |
| [forbidden-copy.json](forbidden-copy.json) | Phrases the UI and API must never use (checked by tests) |

## Historical (v1–v3, mostly Chinese, kept as written)

Each file starts with a "Historical" note.

[research.md](research.md), [implementation-plan.md](implementation-plan.md), [architecture.md](architecture.md), [annotation-guidelines.md](annotation-guidelines.md), [error-analysis.md](error-analysis.md), [blind-benchmark.md](blind-benchmark.md), [medspacy-benchmark.md](medspacy-benchmark.md), and the raw files in [benchmarks/](benchmarks/) other than `benchmark-v4-raw.md`. The GERM LAB! redesign proposals in [../germ-lab/](../germ-lab/) are historical too.

## Pending

| Item | Status | Why |
|---|---|---|
| Blind v2 (independent validation of v4) | **Independent Validation Pending** | Needs an author who has not seen the rules or data ([blind-v2-protocol.md](blind-v2-protocol.md)) |
| Clinical review of rules, wording and PMR-1…7 | Pending | No clinician involved yet ([medical-safety.md](medical-safety.md) §4) |
| data.gov.il source PDFs for the covidpred research | Pending | The original Israeli Ministry of Health data documentation has not been retrieved and checked |
| C++ toolchain fix | Deferred | Needs administrator rights ([dependencies.md](dependencies.md)) |
