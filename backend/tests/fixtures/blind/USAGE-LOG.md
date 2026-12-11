# Blind set v1: usage log

The data file and `MANIFEST.json` in this folder are frozen and unchanged (their hashes are checked by
`tests/test_blind_set.py`). This log records how the set has been used since, as `MANIFEST.json`'s
policy requires, without editing the manifest itself.

| Date | Rules | Use | Consequence |
|---|---|---|---|
| 2026-12-06 09:09 | v3 (frozen) | Single blind run; raw output in `docs/germ-detective/benchmarks/blind-v1-raw.txt` | Valid blind result for **v3 only** |
| 2026-12-06 | v2 baseline | Single run for comparison | Baseline only |
| 2026-12-06 | v4 development | Its **error categories** (A–F in `docs/germ-detective/blind-benchmark.md`) guided v4. Its sentences were not copied into v4 development data, but the error analysis quoted some phrasings ("can't catch my breath", "Cough's gone"), and v4 vocabulary covers several of them | **Not independent for v4.** v4 scores on this set are reported as a contaminated development reference, never as a blind result |

The independent check for v4 is blind set v2 (`tests/fixtures/blind_v2/`), currently **Independent Validation Pending**.
