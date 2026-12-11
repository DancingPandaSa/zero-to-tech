# Blind v2 protocol

**Status: Independent Validation Pending.** No blind v2 data exists. It must be written by someone who did not write the v4 rules or any development data. The agent that built v4 must not write it and must not call anything it wrote "blind".

## 1. Why a new blind set

Blind v1 (`backend/tests/fixtures/blind/`) was a genuine blind test for **v3 only**. Its error categories guided v4 (logged in `tests/fixtures/blind/USAGE-LOG.md`), so a v4 score on it is optimistic. An honest estimate of v4 on new text needs new sentences, from a different author, written after the rules were frozen.

## 2. Already done (before any data)

| Step | Record |
|---|---|
| v4 rules frozen | SHA-256 of `symptom_extractor.py`, `symptom_lexicon.py` and `services/nlp/*.py` in `backend/tests/fixtures/blind_v2/MANIFEST.json`. One re-freeze, before any data, recorded in `freeze_history` |
| Development data hashed | `symptom_dev_v4_en.jsonl` hash in the same manifest |
| Guidelines frozen | [annotation-guidelines-v4.md](annotation-guidelines-v4.md), SHA-256 in the manifest |
| Guard test | `test_blind_v2_is_pending_or_frozen` (`backend/tests/test_blind_set.py`): while `file` is null the status must be "Independent Validation Pending"; once a file is set, its hash must match. Before the single run, also confirm the rule files still match their frozen hashes (`sha256sum` against the manifest) |

## 3. Who can be the author

Someone who has **not** read `symptom_lexicon.py`, `services/nlp/`, any fixture file, the benchmark reports or the error analyses. Ideally a clinician or nurse (for realistic warning-sign wording), or two people annotating independently. Give them only [annotation-guidelines-v4.md](annotation-guidelines-v4.md) and this page.

## 4. What to write

- **60–100 English sentences**, as a worried person would type them (AU and US spelling and slang welcome; typos allowed).
- At least **25 warning-sign mentions** across at least 8 of the 12 warning signs, in everyday wording; some negated, some uncertain.
- At least 10 sentences about **someone else** (child, partner, coworker), 10 with **past or resolved** symptoms, 10 with **negation**, 6 with **uncertainty or a hypothetical**.
- At least 5 sentences with **no listed symptom** (to measure false alarms).
- No real patient data, no names, no identifying details.

## 5. File format (template)

One JSON object per line, saved as `backend/tests/fixtures/blind_v2/symptom_blind_v2.jsonl`:

```json
{"id": "b2-001", "lang": "en", "text": "My daughter can't stop throwing up and her lips look a bit blue", "expected": {"vomiting": "present", "bluish_lips": "uncertain"}, "context": {"vomiting": {"experiencer": "family", "temporality": "current"}, "bluish_lips": {"experiencer": "family", "temporality": "current"}}, "tags": ["family", "warning-sign"]}
{"id": "b2-002", "lang": "en", "text": "Had a fever last week but it's gone now, no cough", "expected": {"fever": "present", "cough": "absent"}, "context": {"fever": {"experiencer": "self", "temporality": "resolved"}}, "tags": ["resolved", "negation"]}
```

- `expected`: only symptoms that are mentioned. Status `present`, `absent` or `uncertain` (guidelines §1). Anything not listed counts as `unknown`.
- `context`: only when experiencer is not `self` or temporality is not `current`.
- `duration_days`: optional, only when the sentence states a duration.

## 6. Running it, once

1. The author fills in `author` (role only, no personal details is fine), `written_at`, `file` and `sha256` in `MANIFEST.json` and sets `status` to `"Frozen"`.
2. Commit the file and the manifest **before** running anything.
3. Run once from `backend/`: `python -m scripts.benchmark_extractor --versions v3 v4 --details > ../docs/germ-detective/benchmarks/blind-v2-raw.md` (after adding the file to `DATASETS` in the script).
4. Report the numbers as they are. Do **not** change rules because of a failure seen here. If rules are changed anyway, blind v2 becomes development data, and a blind v3 is needed.
