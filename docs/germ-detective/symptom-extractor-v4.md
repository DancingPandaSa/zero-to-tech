# Symptom extractor v4

v4 is the English-only, pure-Python, rule-based symptom extractor used by `POST /api/symptoms/analyze`. This page records why v4 exists, what changed from v3, and what it can and cannot do (model card, §6). Results are in [benchmark-v4.md](benchmark-v4.md); annotation rules in [annotation-guidelines-v4.md](annotation-guidelines-v4.md).

## 1. Why v4

The v3 blind run (blind v1, 2026-12-06) showed the main weakness: **warning-sign recall 11/30 (37%)**, 6/15 on English. The error analysis ([blind-benchmark.md](blind-benchmark.md), Chinese, historical) sorted 51 errors into six categories. v4 targets those categories with general rules, and drops Chinese because the product is now English-only for Australian and US users ([language-scope.md](language-scope.md)).

## 2. Decisions

| Decision | Choice | Alternatives considered | Reason |
|---|---|---|---|
| Engine | Keep our own pure-Python rules | medspaCy / spaCy at runtime | Already compared in [medspacy-benchmark.md](medspacy-benchmark.md): our rules scored better on untuned data, need no compiled dependencies (none build on Python 3.14 here), and every decision traces to one lexicon line |
| Language | English only | Keep Chinese | Product scope; one language halves the rules to maintain. Chinese input now gets an explicit notice instead of silent partial reading |
| Structure | Split one 389-line file into `services/nlp/` (4 modules) behind the unchanged `symptom_extractor.py` | Keep one file; split further (one file per cue type) | Each module now has one job and one input/output; callers and tests import nothing new. Four modules, not ten: small, cohesive files without fragments |
| Vocabulary | One data module, `symptom_lexicon.py`; v4 additions marked `# v4` | Separate files per symptom / per region | One place to look; diffs against v3 stay readable |
| Use of blind v1 | Its **error categories** guided v4; its sentences were not copied | Ignore it; or tune on it | Using categories is allowed by the brief; logged in `tests/fixtures/blind/USAGE-LOG.md`. v4 scores on blind v1 are reported as contaminated |
| v3 preservation | Byte-identical copies in `backend/research/extractor_versions/v3/` (and v2), hash-checked, loadable | Rely on git history only | Published numbers can be re-run anytime: `test_v3_reproduces_its_published_blind_v1_result` |

## 3. Root causes (from the v3 error analysis) and the v4 response

| v3 category | Root cause | v4 change (general, not per sentence) |
|---|---|---|
| A. Vocabulary (34 errors, 19 warning signs) | Lexicon held formal phrases only; no AU/UK words, no paraphrases, no typos; some terms hard-coded "my" | English symptom terms 176 → 336 (+160): clinical (pyrexia, dyspnoea/dyspnea, pharyngitis), everyday and slang (knackered, pooped, burning up, puffed, snotty nose), AU/UK vs US (nappies/diapers, wee, "a temperature", mum/nan/missus/mate/flatmate), paraphrases of the 12 warning signs, frequent typos; `...` gaps instead of a fixed "my" |
| B. Negation (6) | Question then answer split into two clauses; contrast ("it isn't X"); verb-phrase negation | Answer rule: a clause that is only "nah/no/none" **after a question mark** negates the previous clause. New cues "it isn't", "wouldn't call it". "isn't/doesn't" negate only *inside* a gapped term ("my nose isn't running") so "my son is not eating and has a fever" keeps the fever. **Pseudo-negation** list blanked before the search ("haven't stopped", "no relief") |
| C. Uncertainty (1) | "Could be" missing; a trailing "maybe" sat in its own clause | New cues (could be, probably, hard to say if, no idea whether, hypothetical "if / what if / in case"); a clause that is only a hedge makes the previous clause uncertain; "as if / even if" blanked |
| D. Label granularity (2) | Guidelines did not say whether "severe X" also counts as "X" | Guidelines v4 §1.6: annotate the most specific phrase (matches the longest-match rule) |
| E. Experiencer (2) | "my little boy" (word between "my" and the noun); people named inside the symptom phrase | Family words without "my" (little boy, youngest, bub…), "my … year-old"; the person is the closest one **before the end** of the symptom phrase ("we can't wake her" → her); time phrases ("as a toddler") are not people |
| F. Temporality (6) | "back in 2019", "when he was a baby", "Cough's gone", "hasn't stopped" read as "stopped" | Life-stage and year cues ("in 2019", onset-aware so "since 2024" stays current); "'s gone", "all better", "settled"; **not-resolved** list blanked ("hasn't stopped", "lips have gone purple") |
| (new) Normalisation | "cant", "dont" broke the cues; "stuffed-up" vs "stuffed up" | Apostrophe-less contractions restored; a space in a term also matches a hyphen |
| (new) False "fever" | "a temperature of 37.5" would read as fever once "a temperature" was added | "Not a symptom" phrases blanked before matching; the number is still read by the measurement module |

## 4. Architecture (one responsibility each)

```
services/symptom_extractor.py   public entry: extract(text) → ExtractionResult; merges mentions
  ├─ services/nlp/text.py          normalise, compile terms (gaps, hyphens), clauses, non-English check
  ├─ services/nlp/status.py        present/absent/uncertain; pseudo-cues; answers and hedges
  ├─ services/nlp/context.py       experiencer timeline; temporality per clause
  └─ services/nlp/measurements.py  duration, temperature (FEVER_THRESHOLD_C = 38.0)
services/symptom_lexicon.py      all vocabulary and cue lists (data only)
```

Input/output per module are in each file's docstring. Full system view: [architecture-v4.md](architecture-v4.md).

**Behaviour-preserving refactor first.** Step A split the modules and removed Chinese only. It produced identical output to archived v3 on all 160 English fixture sentences before any v4 rule was added. Only then were the v4 rules added (step B).

## 5. Freeze

v4 was frozen at 2026-12-06 10:14 (+08:00) and **re-frozen at 10:23 before any blind v2 data existed**: the clean-runtime smoke test showed "My son can't catch **his** breath" was missed because several terms hard-coded "my". Possessive-neutral terms were added (lexicon only). Both hashes are in `backend/tests/fixtures/blind_v2/MANIFEST.json` (`freeze_history`).

## 6. Model card

| | |
|---|---|
| **Name / version** | Germ Lab rule-based symptom extractor, `RULES_VERSION = "v4"` |
| **Type** | Deterministic pattern rules (no machine learning, no training data, no external NLP library) |
| **Intended use** | Education and research: turning a short English symptom description into structured clues the user can check and correct |
| **Not for** | Diagnosis, triage decisions, clinical documentation, other languages, long medical histories |
| **Inputs** | Up to 1000 characters of English text |
| **Outputs** | Per symptom (20 ids): status, evidence words, experiencer, temporality; duration in days; measured temperature; `unsupported_text` flag |
| **Development data** | All written by the same agent that wrote the rules: dev v1 (60 EN), challenge (30 EN), context dev (20 EN), dev v4 (111 EN, category-tagged); blind v1 (50 EN) used as category reference |
| **Evaluation** | [benchmark-v4.md](benchmark-v4.md). **No independent result exists**: blind v2 is *Independent Validation Pending* |
| **Known failure modes** | Phrasings not in the lexicon (e.g. "breathing really fast", "complains his tummy hurts all the time"); one symptom belonging to two people; long multi-sentence stories; sarcasm; "Fever, no." read as present; implicit time ("on my birthday") |
| **Safety design** | Uncertain and hypothetical warning signs still trigger; unknown is never absent; non-English text is flagged, not guessed; see [medical-safety.md](medical-safety.md) |
| **Ethics / data** | No real patient data was used. Logs never contain the message text |
| **Owner / review** | Personal portfolio project; no clinical review yet |
