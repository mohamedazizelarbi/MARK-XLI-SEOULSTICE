# Phase 08 · First model comparison

**Adding Korean history increased Tunisian daylight MAE by 0.90 W/m² (3.58%) on 2022 validation data.** The combined model still beat smart persistence by 7.72 W/m². Older local history gave the lowest error at every site. These are results from one fixed configuration, before tuning and before final evaluation.

### Mean absolute error in W/m²

| Area | Hours | A0 ordinary | A smart | B local 2021 | C plus overseas | D local 2015–21 | Gain B − C |
|---|---:|---:|---:|---:|---:|---:|---:|
| Tunis | 4,051 | 114.37 | 36.24 | 29.68 | 30.56 | 28.93 | −0.87 |
| Tozeur | 4,077 | 128.98 | 31.09 | 20.41 | 21.33 | 19.43 | −0.92 |
| **Tunisia** | **8,128** | **121.67** | **33.67** | **25.05** | **25.94** | **24.18** | **−0.90** |
| Seoul | 4,063 | 100.12 | 31.41 | 27.95 | 35.22 | 26.95 | −7.27 |
| Daegu | 4,071 | 104.95 | 29.71 | 26.58 | 32.21 | 25.34 | −5.64 |
| **South Korea** | **8,134** | **102.53** | **30.56** | **27.26** | **33.72** | **26.15** | **−6.45** |

Country scores give both cities equal weight. Differences use full precision before rounding. Negative gains favour B. In the reverse direction, adding older Tunisian data increased error by 23.67%. The differences describe these training pools and this validation year. Their cause and stability remain open.

### What the margin means

For Tunisia, B learns from 8,128 Tunisian examples in 2021. C keeps those examples and adds 48,828 from Seoul and Daegu in 2015–2020. Each row describes the preceding hours and next-hour outcome at one site. Korean rows make up 85.7% of C’s training pool. A forecast for Tunis still uses only recent Tunis readings, local calendar features and solar geometry. The model learns one relationship across the sites without a country indicator. Different historical patterns could influence that relationship, although this comparison cannot identify the cause.

D adds 48,802 older Tunisian examples to B. Compared with B, D lowered MAE by 0.87 W/m² (3.47%), while C raised MAE by 0.90 W/m² (3.58%). Compared with D, C had 1.77 W/m² (7.30%) higher MAE. All three comparisons use the same 8,128 Tunisian validation hours. Differences are calculated before rounding.

**Descriptive uncertainty for 2022.** The estimated increase from adding Korean data was 0.26–1.44 W/m² using a 95% paired seven-day block bootstrap interval and 0.15–1.52 W/m² using fourteen-day blocks. For D versus B, the corresponding reductions were 0.58–1.16 and 0.57–1.18 W/m². These intervals describe variation across the validation calendar with fitted models held fixed. They do not measure variation across training samples or future years. The prespecified 2023–2024 analysis remains separate.

The [calculation](../../src/validation_margins.py) uses 2,000 draws per block length, seed 42. Each draw resamples overlapping whole UTC day blocks with replacement to 365 days, truncating the last block. The same indices apply to both sites and all models. Each city’s error sum is divided by its resampled hour count before equally averaging the cities. The [margin table](validation_margins.csv) reports the 2.5th and 97.5th percentiles with positive gains favouring the candidate.

### Method and checks

The [training script](../../src/train.py) runs standardised ridge regression (alpha 1, SVD solver) as a diagnostic before XGBoost. Each run uses the [same 12 predictors](../features/README.md). Ridge MAE for B, C and D was 29.29, 32.38 and 29.30 W/m² in Tunisia and 33.72, 37.78 and 33.50 in South Korea. The direction of the C versus B comparison agrees across both learners.

All six XGBoost fits used squared error, histogram trees, seed 42, one CPU thread, depth 3, learning rate 0.05 and 200 rounds. These are the smallest grid settings, selected before the first fit. No validation-based selection, early stopping, prediction clipping or refitting on validation occurred. The 2023–2024 test remains reserved.

| Target | B training rows | C training rows | D training rows |
|---|---:|---:|---:|
| Tunisia | 8,128 | 56,956 | 56,930 |
| South Korea | 8,126 | 56,928 | 56,960 |

The 2015–2020 additions differ by 26 rows out of 48,802 in the smaller pool (0.053%). The 5% threshold for an equal-size sensitivity analysis was not reached. D also admits six 2021 boundary hours in the reverse direction.

**Quality exception.** Unconstrained regression generated 14 physically impossible negative XGBoost estimates (12 in Korean C and 2 in Tunisian D, minimum −22.02 W/m²), plus 481 negative ridge estimates. All were scored unchanged and [logged individually](negative_predictions.csv). These are model outputs. No source GHI was changed. Keep any alternative clipping analysis separate from the primary comparison.

### Reproduction

Run `python src/train.py` after the [feature pipeline](../features/README.md), then `python -m pytest -q`. All models share exactly 16,262 eligible site-hours across the two directions. A second fit reproduced the validation CSV byte for byte. The [tests](../../tests/test_train.py) replay the saved models, recalculate MAE and RMSE and check the counts against Phase 07. The log records the Git base and exact source hashes because the local working tree includes additional code. Fitted models are local under `data/processed/phase08`.

[Scores and RMSE](scores.csv) · [Paired forecasts](validation.csv) · [Gains](gains.csv) · [Run log](runs.json) · [Site-year counts](../features/counts.csv)
