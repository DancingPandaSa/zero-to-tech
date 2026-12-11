# Model card: covidpred reproduction v1

A re-implementation of Zoabi, Deri-Rozov & Shomron, *Machine learning-based prediction of COVID-19 diagnosis based on symptoms*, npj Digital Medicine 4:3 (2021), [PMC7782717](https://pmc.ncbi.nlm.nih.gov/articles/PMC7782717/). The paper reports how well the model separates positive from negative tests (discrimination). This reproduction also checks calibration, which the paper does not report.

All numbers below come from [`metrics.json`](metrics.json). To regenerate them, run `python -m research.covidpred_reproduction` from `backend/`.

## Not for use on people

- **Do not show these scores to users as a chance of infection.** They are badly calibrated; see [Calibration](#calibration).
- Do not use them to decide who gets tested, treated or isolated, or to reassure anyone.
- Do not apply them to any population other than people tested by PCR in Israel in March–April 2020.
- [`registry.json`](../registry.json) does not approve them (`approvedForPrediction` is false), so `/api/symptoms/analyze` never returns them as predictions.

**Intended use:** education and research. The card shows two things:
- how to reproduce a published model;
- why good discrimination (AUROC) does not make a score a probability.

## Data

- **Source.** Israeli Ministry of Health, "tested individuals" table from [data.gov.il/dataset/covid-19](https://data.gov.il/dataset/covid-19).
  - Licence: data.gov.il terms of use. Reuse is allowed if the source is cited. No use that harms privacy, including cross-referencing with other data.
  - Downloaded from the English copy in [nshomron/covidpred](https://github.com/nshomron/covidpred), because data.gov.il now requires a sign-in. SHA-256 checksums are in `research/download_data.py`.
  - The data files are kept out of git.
- **Fields.** Each row is one test:
  - test date;
  - cough, fever, sore throat, shortness of breath, headache (0/1);
  - age 60 or over (yes/no);
  - sex;
  - reason for testing;
  - result.

  There are no names, IDs or locations. A 0 can mean "no" or "not asked", because symptoms of negative cases were under-recorded.
- **Rules.**
  - Keep positive and negative results only.
  - Drop rows without a recorded sex.
  - Keep missing symptoms as missing, for LightGBM to handle natively.
  - Contact = reason for testing is "Contact with confirmed".

  The paper does not state these rules. I inferred them, and they reproduce its set sizes exactly.

| Set | Dates | n | Positive | Rate |
|---|---|---|---|---|
| Training–validation (file `ver_006`) | 22–31 Mar 2020 | 51,831 | 4,769 | 9.2% |
| Test (file `ver_006`) | 1–7 Apr 2020 | 47,401 | 3,624 | 7.65% |
| Later period (file `ver_0083`) | 1 May – 12 Nov 2020 | 2,328,193 | 205,035 | 8.81% |

## Training

- Training uses LightGBM 4.7.0 (binary objective) with the hyperparameters listed in the paper's repository:
  - 20 leaves;
  - feature fraction 0.2;
  - learning rate 0.05;
  - up to 603 rounds.
- Early stopping is set to 5 rounds, judged by AUROC on a stratified random 20% of the training–validation dates. The paper says only that the split was 4:1.
- There are two variants:
  - **all features** (8): cough, fever, sore throat, shortness of breath, headache, age 60+, male, contact.
  - **balanced features** (5): cough, fever, age 60+, male, contact. These drop the three symptoms that the paper found were recorded mostly for positive cases.
- The saved models use seed 42, chosen before training. The best-scoring seed was not picked, because choosing by test score would select on the test set.

## Results (test week, 1–7 April 2020; 95% CI from 1,000 bootstrap resamples)

| Model | AUROC | AUPRC | Brier |
|---|---|---|---|
| Paper, all features (reported) | 0.90 (0.892–0.905) | 0.66 (0.647–0.678) | not reported |
| Original file, all features (re-scored here) | 0.899 (0.892–0.906) | 0.650 (0.635–0.665) | 0.069 |
| **Reproduction, all features, seed 42** | **0.881 (0.874–0.889)** | 0.655 (0.640–0.670) | 0.062 |
| Paper, balanced (reported) | 0.862 | not reported | not reported |
| Original file, balanced (re-scored here) | 0.863 (0.855–0.870) | 0.425 (0.410–0.442) | 0.087 |
| **Reproduction, balanced, seed 42** | **0.873 (0.865–0.880)** | 0.520 (0.503–0.539) | 0.062 |

- **The evaluation code reproduces the paper.**
  - Scored here, the original model file gives the paper's AUROC.
  - It also matches both of the paper's operating points:
    - sensitivity 0.8731 with specificity 0.7199 (paper: 0.8730 / 0.7198);
    - sensitivity 0.8576 with specificity 0.7918 (paper: 0.8576 / 0.7918).
  - The small AUPRC gap (0.650 against 0.66) probably comes from a different AUPRC formula. Here AUPRC is scikit-learn's average precision.
- **A single training run is unstable.**
  - With seed 42, training stops after 6 rounds (all features) and 16 rounds (balanced), and feature fraction 0.2 lets each tree see only one or two features.
  - Over 20 fixed seeds (0–19), test AUROC ranged as follows (paper's single values in brackets):

    | Model | Min | Median | Max |
    |---|---|---|---|
    | All features | 0.758 | 0.892 | 0.902 (paper 0.90) |
    | Balanced | 0.740 | 0.869 | 0.872 (paper 0.862) |

  - The paper's 0.90 is near the top of this range. A one-run result from this recipe should be read with that spread in mind.

## Calibration

Calibration means a score of 0.25 should correspond to about 25% of those people testing positive. On the test week it does not:

| Model | Score band | n | Mean score | Positive in reality |
|---|---|---|---|---|
| Reproduction, all features | 0.0–0.1 | 44,296 | 0.085 | 3.0% |
| | 0.1–0.2 | 2,469 | 0.154 | 68.9% |
| | 0.2–0.3 | 495 | 0.257 | 96.2% |
| Original file, all features | 0.1–0.2 | 45,420 | 0.146 | 4.8% |
| | 0.2–0.3 | 1,876 | 0.226 | 71.8% |
| | 0.3–0.4 | 105 | 0.310 | 97.1% |

- Low scores overstate risk about threefold.
- Higher scores understate it by a factor of about 3 to 4.5.
- The original all-features file has only 4 trees and never scores below 0.136, even though people with no symptoms tested positive about 2% of the time in the paper's data file.
- The original balanced file is not even monotonic in the 0.4–0.6 range. Scores of 0.4–0.5 were positive 66% of the time, but scores of 0.5–0.6 only 33%.

This is why the project shows **no percentage** for any model.

## Drift

On May–November 2020 data from the same source, discrimination drops: AUROC is 0.799 for the reproduction and 0.814 for the original file. The miscalibration persists. Testing policy, prevalence and symptom recording changed within months. In 2026 there are also vaccines, new variants and different testing habits, so the scores would mean even less.

## Known limitations

- The symptom recording bias reported by the authors is built into the labels.
- There is no loss of smell or taste, no symptom duration and no vaccination status.
- Only PCR-tested people are included. Who got tested depended on the policy of the time.
- Age is only "60 or over". In the paper's whole file 46% of rows have no age, although none are missing in the dates used here.
- The validation split for early stopping is not stated in the paper. This reproduction assumes a stratified random split.
- Not yet read: the dataset's own `COVID-19.PDF` and `DISCLAIMER.PDF` on data.gov.il. They need a sign-in, and the user will provide them.

## Licence and attribution

- **Data:** Israeli Ministry of Health, data.gov.il; reuse must cite the source.
- **Paper:** Zoabi et al. 2021, open access on PubMed Central.
- **Code:** the covidpred repository has no licence, so none of its code or model files are included here. The two original model files were read from a folder outside this repository only to re-score them.
- **Models:** the models in this folder were trained from the data by this project.
