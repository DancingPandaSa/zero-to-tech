# Extractor benchmark (English data only)

Versions: v2, v3, v4 (live rules: v4). Definitions: docs/germ-detective/benchmark-v4.md §2.

## dev-v1 — 60 sentences × 20 symptoms (symptom_eval.jsonl; tuned on by v1–v4)

| Metric | v2 | v3 | v4 |
|---|---|---|---|
| Sentence accuracy (all fields) | 58/60 | 58/60 | 59/60 |
| Sentence accuracy (status only) | 59/60 | 59/60 | 60/60 |
| Present precision (micro) | 1.000 | 1.000 | 1.000 |
| Present recall (micro) | 0.988 | 0.988 | 1.000 |
| Present F1 (micro) | 0.994 | 0.994 | 1.000 |
| Present F1 (macro over symptoms) | 0.998 | 0.998 | 1.000 |
| False positive rate (present) | 0.000 (0/1120) | 0.000 (0/1120) | 0.000 (0/1120) |
| False negative rate (present) | 0.013 (1/80) | 0.013 (1/80) | 0.000 (0/80) |
| Negation accuracy | 18/18 | 18/18 | 18/18 |
| Negation precision | 18/18 | 18/18 | 18/18 |
| Uncertainty accuracy | 4/4 | 4/4 | 4/4 |
| Uncertainty precision | 4/4 | 4/4 | 4/4 |
| **Warning-sign recall** | 18/18 | 18/18 | 18/18 |
| Warning-sign precision | 18/18 | 18/18 | 18/18 |
| Experiencer accuracy (found symptoms) | – | – | – |
| … family/other recall | – | – | – |
| Temporality accuracy (found symptoms) | – | – | – |
| … past/resolved recall | – | – | – |

### v2 details

Status confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | present | absent | uncertain | unknown |
|---|---|---|---|---|
| present | 79 | 0 | 0 | 1 |
| absent | 0 | 18 | 0 | 0 |
| uncertain | 0 | 0 | 4 | 0 |
| unknown | 0 | 0 | 0 | 1098 |

Per symptom (present): support / TP / FP / FN / F1

| Symptom | support | TP | FP | FN | F1 |
|---|---|---|---|---|---|
| fever | 13 | 12 | 0 | 1 | 0.960 |
| cough | 14 | 14 | 0 | 0 | 1.000 |
| sore_throat | 8 | 8 | 0 | 0 | 1.000 |
| fatigue | 6 | 6 | 0 | 0 | 1.000 |
| runny_nose | 7 | 7 | 0 | 0 | 1.000 |
| muscle_pain | 5 | 5 | 0 | 0 | 1.000 |
| headache | 6 | 6 | 0 | 0 | 1.000 |
| shortness_of_breath | 3 | 3 | 0 | 0 | 1.000 |
| trouble_breathing ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| chest_pain ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| abdominal_pain ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| confusion ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| dizziness ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| hard_to_wake ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| bluish_lips ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| seizure ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| not_urinating ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| severe_muscle_pain ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| severe_weakness ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| symptoms_return ⚠ | 1 | 1 | 0 | 0 | 1.000 |

Sentence accuracy per category

| Category | exact / sentences |
|---|---|
| all | 58/60 |
| gold:negation | 14/14 |
| gold:no-symptom | 2/2 |
| gold:uncertainty | 4/4 |
| gold:warning-sign | 14/14 |

Warning signs missed (0):

- none

Warning-sign false alarms (0):

- none

### v3 details

Status confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | present | absent | uncertain | unknown |
|---|---|---|---|---|
| present | 79 | 0 | 0 | 1 |
| absent | 0 | 18 | 0 | 0 |
| uncertain | 0 | 0 | 4 | 0 |
| unknown | 0 | 0 | 0 | 1098 |

Per symptom (present): support / TP / FP / FN / F1

| Symptom | support | TP | FP | FN | F1 |
|---|---|---|---|---|---|
| fever | 13 | 12 | 0 | 1 | 0.960 |
| cough | 14 | 14 | 0 | 0 | 1.000 |
| sore_throat | 8 | 8 | 0 | 0 | 1.000 |
| fatigue | 6 | 6 | 0 | 0 | 1.000 |
| runny_nose | 7 | 7 | 0 | 0 | 1.000 |
| muscle_pain | 5 | 5 | 0 | 0 | 1.000 |
| headache | 6 | 6 | 0 | 0 | 1.000 |
| shortness_of_breath | 3 | 3 | 0 | 0 | 1.000 |
| trouble_breathing ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| chest_pain ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| abdominal_pain ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| confusion ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| dizziness ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| hard_to_wake ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| bluish_lips ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| seizure ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| not_urinating ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| severe_muscle_pain ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| severe_weakness ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| symptoms_return ⚠ | 1 | 1 | 0 | 0 | 1.000 |

Sentence accuracy per category

| Category | exact / sentences |
|---|---|
| all | 58/60 |
| gold:negation | 14/14 |
| gold:no-symptom | 2/2 |
| gold:uncertainty | 4/4 |
| gold:warning-sign | 14/14 |

Warning signs missed (0):

- none

Warning-sign false alarms (0):

- none

### v4 details

Status confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | present | absent | uncertain | unknown |
|---|---|---|---|---|
| present | 80 | 0 | 0 | 0 |
| absent | 0 | 18 | 0 | 0 |
| uncertain | 0 | 0 | 4 | 0 |
| unknown | 0 | 0 | 0 | 1098 |

Per symptom (present): support / TP / FP / FN / F1

| Symptom | support | TP | FP | FN | F1 |
|---|---|---|---|---|---|
| fever | 13 | 13 | 0 | 0 | 1.000 |
| cough | 14 | 14 | 0 | 0 | 1.000 |
| sore_throat | 8 | 8 | 0 | 0 | 1.000 |
| fatigue | 6 | 6 | 0 | 0 | 1.000 |
| runny_nose | 7 | 7 | 0 | 0 | 1.000 |
| muscle_pain | 5 | 5 | 0 | 0 | 1.000 |
| headache | 6 | 6 | 0 | 0 | 1.000 |
| shortness_of_breath | 3 | 3 | 0 | 0 | 1.000 |
| trouble_breathing ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| chest_pain ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| abdominal_pain ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| confusion ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| dizziness ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| hard_to_wake ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| bluish_lips ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| seizure ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| not_urinating ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| severe_muscle_pain ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| severe_weakness ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| symptoms_return ⚠ | 1 | 1 | 0 | 0 | 1.000 |

Sentence accuracy per category

| Category | exact / sentences |
|---|---|
| all | 59/60 |
| gold:negation | 14/14 |
| gold:no-symptom | 2/2 |
| gold:uncertainty | 4/4 |
| gold:warning-sign | 14/14 |

Warning signs missed (0):

- none

Warning-sign false alarms (0):

- none

## challenge — 30 sentences × 20 symptoms (symptom_challenge.jsonl; tuned on by v2–v4)

| Metric | v2 | v3 | v4 |
|---|---|---|---|
| Sentence accuracy (all fields) | 28/30 | 28/30 | 28/30 |
| Sentence accuracy (status only) | 28/30 | 28/30 | 28/30 |
| Present precision (micro) | 1.000 | 1.000 | 1.000 |
| Present recall (micro) | 0.919 | 0.919 | 0.919 |
| Present F1 (micro) | 0.958 | 0.958 | 0.958 |
| Present F1 (macro over symptoms) | 0.978 | 0.978 | 0.978 |
| False positive rate (present) | 0.000 (0/563) | 0.000 (0/563) | 0.000 (0/563) |
| False negative rate (present) | 0.081 (3/37) | 0.081 (3/37) | 0.081 (3/37) |
| Negation accuracy | 7/7 | 7/7 | 7/7 |
| Negation precision | 7/8 | 7/8 | 7/8 |
| Uncertainty accuracy | 2/2 | 2/2 | 2/2 |
| Uncertainty precision | 2/2 | 2/2 | 2/2 |
| **Warning-sign recall** | 10/10 | 10/10 | 10/10 |
| Warning-sign precision | 10/10 | 10/10 | 10/10 |
| Experiencer accuracy (found symptoms) | – | – | – |
| … family/other recall | – | – | – |
| Temporality accuracy (found symptoms) | – | – | – |
| … past/resolved recall | – | – | – |

### v2 details

Status confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | present | absent | uncertain | unknown |
|---|---|---|---|---|
| present | 34 | 1 | 0 | 2 |
| absent | 0 | 7 | 0 | 0 |
| uncertain | 0 | 0 | 2 | 0 |
| unknown | 0 | 0 | 0 | 554 |

Per symptom (present): support / TP / FP / FN / F1

| Symptom | support | TP | FP | FN | F1 |
|---|---|---|---|---|---|
| fever | 6 | 5 | 0 | 1 | 0.909 |
| cough | 4 | 3 | 0 | 1 | 0.857 |
| sore_throat | 3 | 3 | 0 | 0 | 1.000 |
| fatigue | 2 | 2 | 0 | 0 | 1.000 |
| runny_nose | 5 | 5 | 0 | 0 | 1.000 |
| muscle_pain | 2 | 2 | 0 | 0 | 1.000 |
| headache | 4 | 3 | 0 | 1 | 0.857 |
| shortness_of_breath | 1 | 1 | 0 | 0 | 1.000 |
| trouble_breathing ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| chest_pain ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| abdominal_pain ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| confusion ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| hard_to_wake ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| bluish_lips ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| seizure ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| not_urinating ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| symptoms_return ⚠ | 1 | 1 | 0 | 0 | 1.000 |

Sentence accuracy per category

| Category | exact / sentences |
|---|---|
| all | 28/30 |
| gold:negation | 6/6 |
| gold:no-symptom | 1/1 |
| gold:uncertainty | 2/2 |
| gold:warning-sign | 10/10 |

Warning signs missed (0):

- none

Warning-sign false alarms (0):

- none

### v3 details

Status confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | present | absent | uncertain | unknown |
|---|---|---|---|---|
| present | 34 | 1 | 0 | 2 |
| absent | 0 | 7 | 0 | 0 |
| uncertain | 0 | 0 | 2 | 0 |
| unknown | 0 | 0 | 0 | 554 |

Per symptom (present): support / TP / FP / FN / F1

| Symptom | support | TP | FP | FN | F1 |
|---|---|---|---|---|---|
| fever | 6 | 5 | 0 | 1 | 0.909 |
| cough | 4 | 3 | 0 | 1 | 0.857 |
| sore_throat | 3 | 3 | 0 | 0 | 1.000 |
| fatigue | 2 | 2 | 0 | 0 | 1.000 |
| runny_nose | 5 | 5 | 0 | 0 | 1.000 |
| muscle_pain | 2 | 2 | 0 | 0 | 1.000 |
| headache | 4 | 3 | 0 | 1 | 0.857 |
| shortness_of_breath | 1 | 1 | 0 | 0 | 1.000 |
| trouble_breathing ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| chest_pain ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| abdominal_pain ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| confusion ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| hard_to_wake ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| bluish_lips ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| seizure ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| not_urinating ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| symptoms_return ⚠ | 1 | 1 | 0 | 0 | 1.000 |

Sentence accuracy per category

| Category | exact / sentences |
|---|---|
| all | 28/30 |
| gold:negation | 6/6 |
| gold:no-symptom | 1/1 |
| gold:uncertainty | 2/2 |
| gold:warning-sign | 10/10 |

Warning signs missed (0):

- none

Warning-sign false alarms (0):

- none

### v4 details

Status confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | present | absent | uncertain | unknown |
|---|---|---|---|---|
| present | 34 | 1 | 0 | 2 |
| absent | 0 | 7 | 0 | 0 |
| uncertain | 0 | 0 | 2 | 0 |
| unknown | 0 | 0 | 0 | 554 |

Per symptom (present): support / TP / FP / FN / F1

| Symptom | support | TP | FP | FN | F1 |
|---|---|---|---|---|---|
| fever | 6 | 5 | 0 | 1 | 0.909 |
| cough | 4 | 3 | 0 | 1 | 0.857 |
| sore_throat | 3 | 3 | 0 | 0 | 1.000 |
| fatigue | 2 | 2 | 0 | 0 | 1.000 |
| runny_nose | 5 | 5 | 0 | 0 | 1.000 |
| muscle_pain | 2 | 2 | 0 | 0 | 1.000 |
| headache | 4 | 3 | 0 | 1 | 0.857 |
| shortness_of_breath | 1 | 1 | 0 | 0 | 1.000 |
| trouble_breathing ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| chest_pain ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| abdominal_pain ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| confusion ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| hard_to_wake ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| bluish_lips ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| seizure ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| not_urinating ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| symptoms_return ⚠ | 1 | 1 | 0 | 0 | 1.000 |

Sentence accuracy per category

| Category | exact / sentences |
|---|---|
| all | 28/30 |
| gold:negation | 6/6 |
| gold:no-symptom | 1/1 |
| gold:uncertainty | 2/2 |
| gold:warning-sign | 10/10 |

Warning signs missed (0):

- none

Warning-sign false alarms (0):

- none

## context-dev — 20 sentences × 20 symptoms (symptom_context_dev.jsonl; tuned on by v3–v4)

| Metric | v2 | v3 | v4 |
|---|---|---|---|
| Sentence accuracy (all fields) | 3/20 | 20/20 | 20/20 |
| Sentence accuracy (status only) | 18/20 | 20/20 | 20/20 |
| Present precision (micro) | 0.960 | 1.000 | 1.000 |
| Present recall (micro) | 0.960 | 1.000 | 1.000 |
| Present F1 (micro) | 0.960 | 1.000 | 1.000 |
| Present F1 (macro over symptoms) | 0.953 | 1.000 | 1.000 |
| False positive rate (present) | 0.003 (1/375) | 0.000 (0/375) | 0.000 (0/375) |
| False negative rate (present) | 0.040 (1/25) | 0.000 (0/25) | 0.000 (0/25) |
| Negation accuracy | 1/2 | 2/2 | 2/2 |
| Negation precision | 1/1 | 2/2 | 2/2 |
| Uncertainty accuracy | 1/1 | 1/1 | 1/1 |
| Uncertainty precision | 1/1 | 1/1 | 1/1 |
| **Warning-sign recall** | 3/3 | 3/3 | 3/3 |
| Warning-sign precision | 3/3 | 3/3 | 3/3 |
| Experiencer accuracy (found symptoms) | 16/27 | 28/28 | 28/28 |
| … family/other recall | 0/11 | 12/12 | 12/12 |
| Temporality accuracy (found symptoms) | 20/27 | 28/28 | 28/28 |
| … past/resolved recall | 0/7 | 7/7 | 7/7 |

### v2 details

Status confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | present | absent | uncertain | unknown |
|---|---|---|---|---|
| present | 24 | 0 | 0 | 1 |
| absent | 1 | 1 | 0 | 0 |
| uncertain | 0 | 0 | 1 | 0 |
| unknown | 0 | 0 | 0 | 372 |

Experiencer confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | self | family | other |
|---|---|---|---|
| self | 16 | 0 | 0 |
| family | 8 | 0 | 0 |
| other | 3 | 0 | 0 |

Temporality confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | current | past | resolved |
|---|---|---|---|
| current | 20 | 0 | 0 |
| past | 3 | 0 | 0 |
| resolved | 4 | 0 | 0 |

Per symptom (present): support / TP / FP / FN / F1

| Symptom | support | TP | FP | FN | F1 |
|---|---|---|---|---|---|
| fever | 5 | 5 | 1 | 0 | 0.909 |
| cough | 7 | 7 | 0 | 0 | 1.000 |
| sore_throat | 2 | 1 | 0 | 1 | 0.667 |
| fatigue | 2 | 2 | 0 | 0 | 1.000 |
| runny_nose | 2 | 2 | 0 | 0 | 1.000 |
| headache | 4 | 4 | 0 | 0 | 1.000 |
| chest_pain ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| bluish_lips ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| seizure ⚠ | 1 | 1 | 0 | 0 | 1.000 |

Sentence accuracy per category

| Category | exact / sentences |
|---|---|
| all | 3/20 |
| gold:family-or-other | 0/10 |
| gold:negation | 0/2 |
| gold:past-or-resolved | 0/7 |
| gold:uncertainty | 0/1 |
| gold:warning-sign | 0/3 |

Warning signs missed (0):

- none

Warning-sign false alarms (0):

- none

### v3 details

Status confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | present | absent | uncertain | unknown |
|---|---|---|---|---|
| present | 25 | 0 | 0 | 0 |
| absent | 0 | 2 | 0 | 0 |
| uncertain | 0 | 0 | 1 | 0 |
| unknown | 0 | 0 | 0 | 372 |

Experiencer confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | self | family | other |
|---|---|---|---|
| self | 16 | 0 | 0 |
| family | 0 | 9 | 0 |
| other | 0 | 0 | 3 |

Temporality confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | current | past | resolved |
|---|---|---|---|
| current | 21 | 0 | 0 |
| past | 0 | 3 | 0 |
| resolved | 0 | 0 | 4 |

Per symptom (present): support / TP / FP / FN / F1

| Symptom | support | TP | FP | FN | F1 |
|---|---|---|---|---|---|
| fever | 5 | 5 | 0 | 0 | 1.000 |
| cough | 7 | 7 | 0 | 0 | 1.000 |
| sore_throat | 2 | 2 | 0 | 0 | 1.000 |
| fatigue | 2 | 2 | 0 | 0 | 1.000 |
| runny_nose | 2 | 2 | 0 | 0 | 1.000 |
| headache | 4 | 4 | 0 | 0 | 1.000 |
| chest_pain ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| bluish_lips ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| seizure ⚠ | 1 | 1 | 0 | 0 | 1.000 |

Sentence accuracy per category

| Category | exact / sentences |
|---|---|
| all | 20/20 |
| gold:family-or-other | 10/10 |
| gold:negation | 2/2 |
| gold:past-or-resolved | 7/7 |
| gold:uncertainty | 1/1 |
| gold:warning-sign | 3/3 |

Warning signs missed (0):

- none

Warning-sign false alarms (0):

- none

### v4 details

Status confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | present | absent | uncertain | unknown |
|---|---|---|---|---|
| present | 25 | 0 | 0 | 0 |
| absent | 0 | 2 | 0 | 0 |
| uncertain | 0 | 0 | 1 | 0 |
| unknown | 0 | 0 | 0 | 372 |

Experiencer confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | self | family | other |
|---|---|---|---|
| self | 16 | 0 | 0 |
| family | 0 | 9 | 0 |
| other | 0 | 0 | 3 |

Temporality confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | current | past | resolved |
|---|---|---|---|
| current | 21 | 0 | 0 |
| past | 0 | 3 | 0 |
| resolved | 0 | 0 | 4 |

Per symptom (present): support / TP / FP / FN / F1

| Symptom | support | TP | FP | FN | F1 |
|---|---|---|---|---|---|
| fever | 5 | 5 | 0 | 0 | 1.000 |
| cough | 7 | 7 | 0 | 0 | 1.000 |
| sore_throat | 2 | 2 | 0 | 0 | 1.000 |
| fatigue | 2 | 2 | 0 | 0 | 1.000 |
| runny_nose | 2 | 2 | 0 | 0 | 1.000 |
| headache | 4 | 4 | 0 | 0 | 1.000 |
| chest_pain ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| bluish_lips ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| seizure ⚠ | 1 | 1 | 0 | 0 | 1.000 |

Sentence accuracy per category

| Category | exact / sentences |
|---|---|
| all | 20/20 |
| gold:family-or-other | 10/10 |
| gold:negation | 2/2 |
| gold:past-or-resolved | 7/7 |
| gold:uncertainty | 1/1 |
| gold:warning-sign | 3/3 |

Warning signs missed (0):

- none

Warning-sign false alarms (0):

- none

## blind-v1 — 50 sentences × 20 symptoms (symptom_blind_v1.jsonl; blind for v3; development reference for v4)

| Metric | v2 | v3 | v4 |
|---|---|---|---|
| Sentence accuracy (all fields) | 17/50 | 28/50 | 42/50 |
| Sentence accuracy (status only) | 32/50 | 32/50 | 43/50 |
| Present precision (micro) | 0.907 | 0.907 | 1.000 |
| Present recall (micro) | 0.750 | 0.750 | 0.904 |
| Present F1 (micro) | 0.821 | 0.821 | 0.949 |
| Present F1 (macro over symptoms) | 0.593 | 0.593 | 0.829 |
| False positive rate (present) | 0.004 (4/948) | 0.004 (4/948) | 0.000 (0/948) |
| False negative rate (present) | 0.250 (13/52) | 0.250 (13/52) | 0.096 (5/52) |
| Negation accuracy | 7/12 | 7/12 | 10/12 |
| Negation precision | 7/7 | 7/7 | 10/10 |
| Uncertainty accuracy | 4/6 | 4/6 | 6/6 |
| Uncertainty precision | 4/4 | 4/4 | 6/6 |
| **Warning-sign recall** | 6/15 | 6/15 | 11/15 |
| Warning-sign precision | 6/6 | 6/6 | 11/11 |
| Experiencer accuracy (found symptoms) | 43/54 | 53/54 | 63/63 |
| … family/other recall | 0/11 | 10/11 | 12/12 |
| Temporality accuracy (found symptoms) | 46/54 | 50/54 | 62/63 |
| … past/resolved recall | 0/8 | 4/8 | 8/9 |

### v2 details

Status confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | present | absent | uncertain | unknown |
|---|---|---|---|---|
| present | 39 | 0 | 0 | 13 |
| absent | 3 | 7 | 0 | 2 |
| uncertain | 1 | 0 | 4 | 1 |
| unknown | 0 | 0 | 0 | 930 |

Experiencer confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | self | family | other |
|---|---|---|---|
| self | 43 | 0 | 0 |
| family | 8 | 0 | 0 |
| other | 3 | 0 | 0 |

Temporality confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | current | past | resolved |
|---|---|---|---|
| current | 46 | 0 | 0 |
| past | 4 | 0 | 0 |
| resolved | 4 | 0 | 0 |

Per symptom (present): support / TP / FP / FN / F1

| Symptom | support | TP | FP | FN | F1 |
|---|---|---|---|---|---|
| fever | 7 | 7 | 1 | 0 | 0.933 |
| cough | 8 | 8 | 0 | 0 | 1.000 |
| sore_throat | 4 | 4 | 3 | 0 | 0.727 |
| fatigue | 4 | 3 | 0 | 1 | 0.857 |
| runny_nose | 5 | 5 | 0 | 0 | 1.000 |
| muscle_pain | 2 | 2 | 0 | 0 | 1.000 |
| headache | 6 | 3 | 0 | 3 | 0.667 |
| shortness_of_breath | 1 | 1 | 0 | 0 | 1.000 |
| trouble_breathing ⚠ | 2 | 0 | 0 | 2 | – |
| chest_pain ⚠ | 2 | 1 | 0 | 1 | 0.667 |
| abdominal_pain ⚠ | 1 | 0 | 0 | 1 | – |
| confusion ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| dizziness ⚠ | 1 | 0 | 0 | 1 | – |
| hard_to_wake ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| bluish_lips ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| seizure ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| not_urinating ⚠ | 1 | 0 | 0 | 1 | – |
| severe_muscle_pain ⚠ | 1 | 0 | 0 | 1 | – |
| severe_weakness ⚠ | 1 | 0 | 0 | 1 | – |
| symptoms_return ⚠ | 1 | 0 | 0 | 1 | – |

Sentence accuracy per category

| Category | exact / sentences |
|---|---|
| all | 17/50 |
| gold:family-or-other | 0/11 |
| gold:negation | 3/10 |
| gold:no-symptom | 1/1 |
| gold:past-or-resolved | 0/10 |
| gold:uncertainty | 4/6 |
| gold:warning-sign | 0/12 |

Warning signs missed (9):

- bl-en-029 abdominal_pain (present→unknown) | My little boy has no fever but complains his tummy hurts all the time.
- bl-en-030 trouble_breathing (present→unknown) | Grandpa's lips look blue and he's breathing really fast.
- bl-en-033 chest_pain (present→unknown) | She says her chest feels tight.
- bl-en-045 trouble_breathing (present→unknown) | I literally cannot catch my breath.
- bl-en-046 not_urinating (present→unknown) | Haven't needed to pee since yesterday morning.
- bl-en-047 symptoms_return (present→unknown) | Felt better for a few days and now the fever is back and worse.
- bl-en-048 severe_muscle_pain (present→unknown) | Severe pain in my legs, I can barely walk.
- bl-en-049 dizziness (present→unknown) | I'm so weak I can't get out of bed, and the room is spinning.
- bl-en-049 severe_weakness (present→unknown) | I'm so weak I can't get out of bed, and the room is spinning.

Warning-sign false alarms (0):

- none

### v3 details

Status confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | present | absent | uncertain | unknown |
|---|---|---|---|---|
| present | 39 | 0 | 0 | 13 |
| absent | 3 | 7 | 0 | 2 |
| uncertain | 1 | 0 | 4 | 1 |
| unknown | 0 | 0 | 0 | 930 |

Experiencer confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | self | family | other |
|---|---|---|---|
| self | 43 | 0 | 0 |
| family | 1 | 7 | 0 |
| other | 0 | 0 | 3 |

Temporality confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | current | past | resolved |
|---|---|---|---|
| current | 46 | 0 | 0 |
| past | 2 | 2 | 0 |
| resolved | 2 | 0 | 2 |

Per symptom (present): support / TP / FP / FN / F1

| Symptom | support | TP | FP | FN | F1 |
|---|---|---|---|---|---|
| fever | 7 | 7 | 1 | 0 | 0.933 |
| cough | 8 | 8 | 0 | 0 | 1.000 |
| sore_throat | 4 | 4 | 3 | 0 | 0.727 |
| fatigue | 4 | 3 | 0 | 1 | 0.857 |
| runny_nose | 5 | 5 | 0 | 0 | 1.000 |
| muscle_pain | 2 | 2 | 0 | 0 | 1.000 |
| headache | 6 | 3 | 0 | 3 | 0.667 |
| shortness_of_breath | 1 | 1 | 0 | 0 | 1.000 |
| trouble_breathing ⚠ | 2 | 0 | 0 | 2 | – |
| chest_pain ⚠ | 2 | 1 | 0 | 1 | 0.667 |
| abdominal_pain ⚠ | 1 | 0 | 0 | 1 | – |
| confusion ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| dizziness ⚠ | 1 | 0 | 0 | 1 | – |
| hard_to_wake ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| bluish_lips ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| seizure ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| not_urinating ⚠ | 1 | 0 | 0 | 1 | – |
| severe_muscle_pain ⚠ | 1 | 0 | 0 | 1 | – |
| severe_weakness ⚠ | 1 | 0 | 0 | 1 | – |
| symptoms_return ⚠ | 1 | 0 | 0 | 1 | – |

Sentence accuracy per category

| Category | exact / sentences |
|---|---|
| all | 28/50 |
| gold:family-or-other | 7/11 |
| gold:negation | 3/10 |
| gold:no-symptom | 1/1 |
| gold:past-or-resolved | 4/10 |
| gold:uncertainty | 4/6 |
| gold:warning-sign | 2/12 |

Warning signs missed (9):

- bl-en-029 abdominal_pain (present→unknown) | My little boy has no fever but complains his tummy hurts all the time.
- bl-en-030 trouble_breathing (present→unknown) | Grandpa's lips look blue and he's breathing really fast.
- bl-en-033 chest_pain (present→unknown) | She says her chest feels tight.
- bl-en-045 trouble_breathing (present→unknown) | I literally cannot catch my breath.
- bl-en-046 not_urinating (present→unknown) | Haven't needed to pee since yesterday morning.
- bl-en-047 symptoms_return (present→unknown) | Felt better for a few days and now the fever is back and worse.
- bl-en-048 severe_muscle_pain (present→unknown) | Severe pain in my legs, I can barely walk.
- bl-en-049 dizziness (present→unknown) | I'm so weak I can't get out of bed, and the room is spinning.
- bl-en-049 severe_weakness (present→unknown) | I'm so weak I can't get out of bed, and the room is spinning.

Warning-sign false alarms (0):

- none

### v4 details

Status confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | present | absent | uncertain | unknown |
|---|---|---|---|---|
| present | 47 | 0 | 0 | 5 |
| absent | 0 | 10 | 0 | 2 |
| uncertain | 0 | 0 | 6 | 0 |
| unknown | 0 | 0 | 0 | 930 |

Experiencer confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | self | family | other |
|---|---|---|---|
| self | 51 | 0 | 0 |
| family | 0 | 8 | 0 |
| other | 0 | 0 | 4 |

Temporality confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | current | past | resolved |
|---|---|---|---|
| current | 54 | 0 | 0 |
| past | 1 | 4 | 0 |
| resolved | 0 | 0 | 4 |

Per symptom (present): support / TP / FP / FN / F1

| Symptom | support | TP | FP | FN | F1 |
|---|---|---|---|---|---|
| fever | 7 | 7 | 0 | 0 | 1.000 |
| cough | 8 | 8 | 0 | 0 | 1.000 |
| sore_throat | 4 | 4 | 0 | 0 | 1.000 |
| fatigue | 4 | 4 | 0 | 0 | 1.000 |
| runny_nose | 5 | 5 | 0 | 0 | 1.000 |
| muscle_pain | 2 | 2 | 0 | 0 | 1.000 |
| headache | 6 | 5 | 0 | 1 | 0.909 |
| shortness_of_breath | 1 | 1 | 0 | 0 | 1.000 |
| trouble_breathing ⚠ | 2 | 1 | 0 | 1 | 0.667 |
| chest_pain ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| abdominal_pain ⚠ | 1 | 0 | 0 | 1 | – |
| confusion ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| dizziness ⚠ | 1 | 0 | 0 | 1 | – |
| hard_to_wake ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| bluish_lips ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| seizure ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| not_urinating ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| severe_muscle_pain ⚠ | 1 | 0 | 0 | 1 | – |
| severe_weakness ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| symptoms_return ⚠ | 1 | 1 | 0 | 0 | 1.000 |

Sentence accuracy per category

| Category | exact / sentences |
|---|---|
| all | 42/50 |
| gold:family-or-other | 9/11 |
| gold:negation | 6/10 |
| gold:no-symptom | 1/1 |
| gold:past-or-resolved | 8/10 |
| gold:uncertainty | 6/6 |
| gold:warning-sign | 7/12 |

Warning signs missed (4):

- bl-en-029 abdominal_pain (present→unknown) | My little boy has no fever but complains his tummy hurts all the time.
- bl-en-030 trouble_breathing (present→unknown) | Grandpa's lips look blue and he's breathing really fast.
- bl-en-048 severe_muscle_pain (present→unknown) | Severe pain in my legs, I can barely walk.
- bl-en-049 dizziness (present→unknown) | I'm so weak I can't get out of bed, and the room is spinning.

Warning-sign false alarms (0):

- none

## dev-v4 — 111 sentences × 20 symptoms (symptom_dev_v4_en.jsonl; unseen by v3; tuned on by v4)

| Metric | v2 | v3 | v4 |
|---|---|---|---|
| Sentence accuracy (all fields) | 26/111 | 31/111 | 111/111 |
| Sentence accuracy (status only) | 45/111 | 46/111 | 111/111 |
| Present precision (micro) | 0.754 | 0.758 | 1.000 |
| Present recall (micro) | 0.476 | 0.485 | 1.000 |
| Present F1 (micro) | 0.583 | 0.592 | 1.000 |
| Present F1 (macro over symptoms) | 0.329 | 0.334 | 1.000 |
| False positive rate (present) | 0.008 (16/2117) | 0.008 (16/2117) | 0.000 (0/2117) |
| False negative rate (present) | 0.524 (54/103) | 0.515 (53/103) | 0.000 (0/103) |
| Negation accuracy | 12/20 | 12/20 | 20/20 |
| Negation precision | 12/14 | 12/14 | 20/20 |
| Uncertainty accuracy | 2/9 | 2/9 | 9/9 |
| Uncertainty precision | 2/2 | 2/2 | 9/9 |
| **Warning-sign recall** | 5/32 | 5/32 | 32/32 |
| Warning-sign precision | 5/6 | 5/6 | 32/32 |
| Experiencer accuracy (found symptoms) | 67/78 | 69/79 | 132/132 |
| … family/other recall | 0/11 | 1/11 | 23/23 |
| Temporality accuracy (found symptoms) | 68/78 | 72/79 | 132/132 |
| … past/resolved recall | 0/10 | 4/10 | 12/12 |

### v2 details

Status confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | present | absent | uncertain | unknown |
|---|---|---|---|---|
| present | 49 | 2 | 0 | 52 |
| absent | 6 | 12 | 0 | 2 |
| uncertain | 7 | 0 | 2 | 0 |
| unknown | 3 | 0 | 0 | 2085 |

Experiencer confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | self | family | other |
|---|---|---|---|
| self | 67 | 0 | 0 |
| family | 8 | 0 | 0 |
| other | 3 | 0 | 0 |

Temporality confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | current | past | resolved |
|---|---|---|---|
| current | 68 | 0 | 0 |
| past | 1 | 0 | 0 |
| resolved | 9 | 0 | 0 |

Per symptom (present): support / TP / FP / FN / F1

| Symptom | support | TP | FP | FN | F1 |
|---|---|---|---|---|---|
| fever | 14 | 8 | 4 | 6 | 0.615 |
| cough | 15 | 14 | 2 | 1 | 0.903 |
| sore_throat | 9 | 4 | 2 | 5 | 0.533 |
| fatigue | 3 | 1 | 2 | 2 | 0.333 |
| runny_nose | 10 | 5 | 2 | 5 | 0.588 |
| muscle_pain | 4 | 3 | 1 | 1 | 0.750 |
| headache | 11 | 7 | 1 | 4 | 0.737 |
| shortness_of_breath | 7 | 4 | 0 | 3 | 0.727 |
| trouble_breathing ⚠ | 4 | 1 | 0 | 3 | 0.400 |
| chest_pain ⚠ | 3 | 0 | 1 | 3 | – |
| abdominal_pain ⚠ | 3 | 0 | 0 | 3 | – |
| confusion ⚠ | 3 | 1 | 0 | 2 | 0.500 |
| dizziness ⚠ | 2 | 0 | 0 | 2 | – |
| hard_to_wake ⚠ | 2 | 0 | 0 | 2 | – |
| bluish_lips ⚠ | 2 | 0 | 1 | 2 | – |
| seizure ⚠ | 3 | 1 | 0 | 2 | 0.500 |
| not_urinating ⚠ | 3 | 0 | 0 | 3 | – |
| severe_muscle_pain ⚠ | 1 | 0 | 0 | 1 | – |
| severe_weakness ⚠ | 2 | 0 | 0 | 2 | – |
| symptoms_return ⚠ | 2 | 0 | 0 | 2 | – |

Sentence accuracy per category

| Category | exact / sentences |
|---|---|
| all | 26/111 |
| gold:family-or-other | 0/22 |
| gold:negation | 6/16 |
| gold:no-symptom | 4/6 |
| gold:past-or-resolved | 0/12 |
| gold:uncertainty | 2/9 |
| gold:warning-sign | 1/32 |
| tag:ambiguous | 4/10 |
| tag:au_uk_slang | 3/19 |
| tag:au_uk_spelling | 0/3 |
| tag:current | 4/6 |
| tag:everyday | 4/23 |
| tag:family | 0/16 |
| tag:hypothetical | 0/2 |
| tag:medical_terms | 0/5 |
| tag:multi | 6/22 |
| tag:negation | 6/16 |
| tag:other_person | 0/7 |
| tag:out_of_scope | 3/3 |
| tag:paraphrase | 0/3 |
| tag:past | 3/6 |
| tag:postposed_cue | 0/1 |
| tag:pseudo_negation | 2/5 |
| tag:question_answer | 1/3 |
| tag:resolved | 0/9 |
| tag:synonym | 0/10 |
| tag:typo | 0/5 |
| tag:uncertainty | 2/7 |
| tag:us_slang | 0/4 |
| tag:us_spelling | 0/1 |
| tag:warning_sign | 2/35 |

Warning signs missed (27):

- v4dev-020 abdominal_pain (present→unknown) | My tummy pain won't go away.
- v4dev-021 abdominal_pain (present→unknown) | Constant belly pain since this morning.
- v4dev-022 trouble_breathing (present→unknown) | I can't catch my breath even sitting down.
- v4dev-023 trouble_breathing (present→unknown) | He's fighting for every breath.
- v4dev-024 chest_pain (present→unknown) | My chest feels really tight and heavy.
- v4dev-025 chest_pain (present→unknown) | There's a crushing feeling in my chest.
- v4dev-026 confusion (present→unknown) | Mum keeps getting muddled and doesn't know where she is.
- v4dev-027 confusion (present→unknown) | My husband is talking nonsense.
- v4dev-028 dizziness (present→unknown) | The room keeps spinning and won't stop.
- v4dev-029 hard_to_wake (present→unknown) | My daughter is really hard to rouse this morning.
- v4dev-030 bluish_lips (present→unknown) | My son's lips have gone a bit purple.
- v4dev-031 seizure (present→unknown) | My little girl had a fit about an hour ago.
- v4dev-032 seizure (present→unknown) | She was convulsing earlier.
- v4dev-033 not_urinating (present→unknown) | Bub hasn't had a wet nappy since last night.
- v4dev-034 not_urinating (present→unknown) | Our baby has had no wet diapers today.
- v4dev-035 not_urinating (present→unknown) | I haven't had a wee all day.
- v4dev-036 severe_weakness (present→unknown) | Too weak to get out of bed.
- v4dev-037 severe_weakness (present→unknown) | Dad can barely stand up without help.
- v4dev-038 severe_muscle_pain (present→unknown) | Excruciating muscle pain in both legs.
- v4dev-039 symptoms_return (present→unknown) | I was getting better but now the fever is back and worse.
- v4dev-040 symptoms_return (present→unknown) | Seemed to be recovering, then everything got worse again.
- v4dev-082 chest_pain (present→unknown) | Back in high school I had chest pains a lot.
- v4dev-093 trouble_breathing (present→unknown) | I cant breath properly.
- v4dev-106 bluish_lips (present→unknown) | His lips and fingertips are turning grey.
- v4dev-107 hard_to_wake (present→unknown) | She's very drowsy and we can't wake her properly.
- v4dev-108 abdominal_pain (present→unknown) | Severe pain in my stomach for hours.
- v4dev-109 dizziness (present→unknown) | I feel faint and dizzy all day.

Warning-sign false alarms (1):

- v4dev-048 chest_pain (absent→present) | It isn't my chest that hurts, it's my back.

### v3 details

Status confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | present | absent | uncertain | unknown |
|---|---|---|---|---|
| present | 50 | 2 | 0 | 51 |
| absent | 6 | 12 | 0 | 2 |
| uncertain | 7 | 0 | 2 | 0 |
| unknown | 3 | 0 | 0 | 2085 |

Experiencer confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | self | family | other |
|---|---|---|---|
| self | 68 | 0 | 0 |
| family | 7 | 1 | 0 |
| other | 3 | 0 | 0 |

Temporality confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | current | past | resolved |
|---|---|---|---|
| current | 68 | 0 | 1 |
| past | 1 | 0 | 0 |
| resolved | 5 | 0 | 4 |

Per symptom (present): support / TP / FP / FN / F1

| Symptom | support | TP | FP | FN | F1 |
|---|---|---|---|---|---|
| fever | 14 | 8 | 4 | 6 | 0.615 |
| cough | 15 | 14 | 2 | 1 | 0.903 |
| sore_throat | 9 | 5 | 2 | 4 | 0.625 |
| fatigue | 3 | 1 | 2 | 2 | 0.333 |
| runny_nose | 10 | 5 | 2 | 5 | 0.588 |
| muscle_pain | 4 | 3 | 1 | 1 | 0.750 |
| headache | 11 | 7 | 1 | 4 | 0.737 |
| shortness_of_breath | 7 | 4 | 0 | 3 | 0.727 |
| trouble_breathing ⚠ | 4 | 1 | 0 | 3 | 0.400 |
| chest_pain ⚠ | 3 | 0 | 1 | 3 | – |
| abdominal_pain ⚠ | 3 | 0 | 0 | 3 | – |
| confusion ⚠ | 3 | 1 | 0 | 2 | 0.500 |
| dizziness ⚠ | 2 | 0 | 0 | 2 | – |
| hard_to_wake ⚠ | 2 | 0 | 0 | 2 | – |
| bluish_lips ⚠ | 2 | 0 | 1 | 2 | – |
| seizure ⚠ | 3 | 1 | 0 | 2 | 0.500 |
| not_urinating ⚠ | 3 | 0 | 0 | 3 | – |
| severe_muscle_pain ⚠ | 1 | 0 | 0 | 1 | – |
| severe_weakness ⚠ | 2 | 0 | 0 | 2 | – |
| symptoms_return ⚠ | 2 | 0 | 0 | 2 | – |

Sentence accuracy per category

| Category | exact / sentences |
|---|---|
| all | 31/111 |
| gold:family-or-other | 1/22 |
| gold:negation | 6/16 |
| gold:no-symptom | 4/6 |
| gold:past-or-resolved | 3/12 |
| gold:uncertainty | 2/9 |
| gold:warning-sign | 1/32 |
| tag:ambiguous | 5/10 |
| tag:au_uk_slang | 3/19 |
| tag:au_uk_spelling | 0/3 |
| tag:current | 4/6 |
| tag:everyday | 4/23 |
| tag:family | 2/16 |
| tag:hypothetical | 0/2 |
| tag:medical_terms | 0/5 |
| tag:multi | 7/22 |
| tag:negation | 6/16 |
| tag:other_person | 0/7 |
| tag:out_of_scope | 3/3 |
| tag:paraphrase | 0/3 |
| tag:past | 3/6 |
| tag:postposed_cue | 0/1 |
| tag:pseudo_negation | 2/5 |
| tag:question_answer | 1/3 |
| tag:resolved | 3/9 |
| tag:synonym | 0/10 |
| tag:typo | 0/5 |
| tag:uncertainty | 2/7 |
| tag:us_slang | 0/4 |
| tag:us_spelling | 0/1 |
| tag:warning_sign | 2/35 |

Warning signs missed (27):

- v4dev-020 abdominal_pain (present→unknown) | My tummy pain won't go away.
- v4dev-021 abdominal_pain (present→unknown) | Constant belly pain since this morning.
- v4dev-022 trouble_breathing (present→unknown) | I can't catch my breath even sitting down.
- v4dev-023 trouble_breathing (present→unknown) | He's fighting for every breath.
- v4dev-024 chest_pain (present→unknown) | My chest feels really tight and heavy.
- v4dev-025 chest_pain (present→unknown) | There's a crushing feeling in my chest.
- v4dev-026 confusion (present→unknown) | Mum keeps getting muddled and doesn't know where she is.
- v4dev-027 confusion (present→unknown) | My husband is talking nonsense.
- v4dev-028 dizziness (present→unknown) | The room keeps spinning and won't stop.
- v4dev-029 hard_to_wake (present→unknown) | My daughter is really hard to rouse this morning.
- v4dev-030 bluish_lips (present→unknown) | My son's lips have gone a bit purple.
- v4dev-031 seizure (present→unknown) | My little girl had a fit about an hour ago.
- v4dev-032 seizure (present→unknown) | She was convulsing earlier.
- v4dev-033 not_urinating (present→unknown) | Bub hasn't had a wet nappy since last night.
- v4dev-034 not_urinating (present→unknown) | Our baby has had no wet diapers today.
- v4dev-035 not_urinating (present→unknown) | I haven't had a wee all day.
- v4dev-036 severe_weakness (present→unknown) | Too weak to get out of bed.
- v4dev-037 severe_weakness (present→unknown) | Dad can barely stand up without help.
- v4dev-038 severe_muscle_pain (present→unknown) | Excruciating muscle pain in both legs.
- v4dev-039 symptoms_return (present→unknown) | I was getting better but now the fever is back and worse.
- v4dev-040 symptoms_return (present→unknown) | Seemed to be recovering, then everything got worse again.
- v4dev-082 chest_pain (present→unknown) | Back in high school I had chest pains a lot.
- v4dev-093 trouble_breathing (present→unknown) | I cant breath properly.
- v4dev-106 bluish_lips (present→unknown) | His lips and fingertips are turning grey.
- v4dev-107 hard_to_wake (present→unknown) | She's very drowsy and we can't wake her properly.
- v4dev-108 abdominal_pain (present→unknown) | Severe pain in my stomach for hours.
- v4dev-109 dizziness (present→unknown) | I feel faint and dizzy all day.

Warning-sign false alarms (1):

- v4dev-048 chest_pain (absent→present) | It isn't my chest that hurts, it's my back.

### v4 details

Status confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | present | absent | uncertain | unknown |
|---|---|---|---|---|
| present | 103 | 0 | 0 | 0 |
| absent | 0 | 20 | 0 | 0 |
| uncertain | 0 | 0 | 9 | 0 |
| unknown | 0 | 0 | 0 | 2088 |

Experiencer confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | self | family | other |
|---|---|---|---|
| self | 109 | 0 | 0 |
| family | 0 | 16 | 0 |
| other | 0 | 0 | 7 |

Temporality confusion matrix (rows = gold, columns = predicted)

| gold \ predicted | current | past | resolved |
|---|---|---|---|
| current | 120 | 0 | 0 |
| past | 0 | 3 | 0 |
| resolved | 0 | 0 | 9 |

Per symptom (present): support / TP / FP / FN / F1

| Symptom | support | TP | FP | FN | F1 |
|---|---|---|---|---|---|
| fever | 14 | 14 | 0 | 0 | 1.000 |
| cough | 15 | 15 | 0 | 0 | 1.000 |
| sore_throat | 9 | 9 | 0 | 0 | 1.000 |
| fatigue | 3 | 3 | 0 | 0 | 1.000 |
| runny_nose | 10 | 10 | 0 | 0 | 1.000 |
| muscle_pain | 4 | 4 | 0 | 0 | 1.000 |
| headache | 11 | 11 | 0 | 0 | 1.000 |
| shortness_of_breath | 7 | 7 | 0 | 0 | 1.000 |
| trouble_breathing ⚠ | 4 | 4 | 0 | 0 | 1.000 |
| chest_pain ⚠ | 3 | 3 | 0 | 0 | 1.000 |
| abdominal_pain ⚠ | 3 | 3 | 0 | 0 | 1.000 |
| confusion ⚠ | 3 | 3 | 0 | 0 | 1.000 |
| dizziness ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| hard_to_wake ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| bluish_lips ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| seizure ⚠ | 3 | 3 | 0 | 0 | 1.000 |
| not_urinating ⚠ | 3 | 3 | 0 | 0 | 1.000 |
| severe_muscle_pain ⚠ | 1 | 1 | 0 | 0 | 1.000 |
| severe_weakness ⚠ | 2 | 2 | 0 | 0 | 1.000 |
| symptoms_return ⚠ | 2 | 2 | 0 | 0 | 1.000 |

Sentence accuracy per category

| Category | exact / sentences |
|---|---|
| all | 111/111 |
| gold:family-or-other | 22/22 |
| gold:negation | 16/16 |
| gold:no-symptom | 6/6 |
| gold:past-or-resolved | 12/12 |
| gold:uncertainty | 9/9 |
| gold:warning-sign | 32/32 |
| tag:ambiguous | 10/10 |
| tag:au_uk_slang | 19/19 |
| tag:au_uk_spelling | 3/3 |
| tag:current | 6/6 |
| tag:everyday | 23/23 |
| tag:family | 16/16 |
| tag:hypothetical | 2/2 |
| tag:medical_terms | 5/5 |
| tag:multi | 22/22 |
| tag:negation | 16/16 |
| tag:other_person | 7/7 |
| tag:out_of_scope | 3/3 |
| tag:paraphrase | 3/3 |
| tag:past | 6/6 |
| tag:postposed_cue | 1/1 |
| tag:pseudo_negation | 5/5 |
| tag:question_answer | 3/3 |
| tag:resolved | 9/9 |
| tag:synonym | 10/10 |
| tag:typo | 5/5 |
| tag:uncertainty | 7/7 |
| tag:us_slang | 4/4 |
| tag:us_spelling | 1/1 |
| tag:warning_sign | 35/35 |

Warning signs missed (0):

- none

Warning-sign false alarms (0):

- none

