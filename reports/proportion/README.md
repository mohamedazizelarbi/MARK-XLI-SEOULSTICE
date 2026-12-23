# How much Korean history helps?

The [development selection](ranking.csv) chose **one Korean example per two Tunisian examples**. It scored 23.321 W/m² on the previously evaluated Tunisian 2023–24 period, 0.028 below the old five-seed 1:1 score. Both paired intervals include zero. Fresh 1:1 samples averaged 23.297. The evidence favours a range of moderate mixtures and does not establish a unique optimum.

## Single-model comparison

Each row averages the MAE of separately fitted models over 16,272 identical site-hours, weighting Tunis and Tozeur equally. All fits use the same 8,128 eligible local examples from 2021. The overseas share is a percentage of the combined training rows. Repeated fits only vary the Korean sample. Each partial size uses seeds 200–211. The two deterministic endpoints require one fit each.

| Korean per local | Korean hours | Korean share | Mean MAE | Seed SD |
|---:|---:|---:|---:|---:|
| 0 | 0 | 0% | 24.056 | — |
| 0.125 | 1,016 | 11.1% | 23.754 | 0.076 |
| 0.25 | 2,032 | 20.0% | 23.462 | 0.091 |
| **0.5** | **4,064** | **33.3%** | **23.321** | 0.089 |
| 0.75 | 6,096 | 42.9% | 23.295 | 0.082 |
| 1 | 8,128 | 50.0% | 23.297 | 0.090 |
| 1.25 | 10,160 | 55.6% | 23.329 | 0.079 |
| 1.5 | 12,192 | 60.0% | 23.355 | 0.078 |
| 2 | 16,256 | 66.7% | 23.405 | 0.043 |
| 3 | 24,384 | 75.0% | 23.456 | 0.074 |
| All | 48,828 | 85.7% | 23.569 | — |

The 33.3% choice averaged 23.470 in 2023 and 23.172 in 2024. Its mean RMSE was 38.798. Nine of twelve seeds beat 23.348711. The lowest observed mean at 42.9% was just 0.002 lower than the new 50% mean. Neither is a new independent selection. In spring the selected mix scored 30.332 versus 30.259 previously.

## Paired checks

Positive values favour the development-selected mix. Intervals describe variation in the observed days conditional on the fitted models. They do not include seed or selection uncertainty.

| Reference | Gain | 7-day 95% | 14-day 95% |
|---|---:|---:|---:|
| Previous 1:1 mean | +0.028 | −0.080 to +0.137 | −0.095 to +0.145 |
| Fresh 1:1 mean | −0.024 | −0.127 to +0.073 | −0.149 to +0.088 |
| All Korean history | +0.248 | +0.019 to +0.480 | −0.033 to +0.534 |
| Local only | +0.736 | +0.431 to +1.044 | +0.378 to +1.100 |

## Averaging forecasts

A separate calculation averages the predictions of twelve models before scoring. The selected mix reached **22.675**, compared with **22.669** for the 1:1 ensemble. Both block intervals for the difference include zero. The lowest ensemble score seen across all sizes was 22.634 at 42.9%, a post-hoc observation. Seven years of Tunisian training still scored better at 22.215. This comparison changes the number of models, and cannot isolate the value of Korean history alone. An equal-budget local ensemble would be a useful control.

## Verification

The [design](design.md) preceded fitting. Four rolling folds, six sampling seeds and the two deterministic endpoints produced 224 development fits. A separate process checked the [selection record](selection.json) before 115 evaluation fits including five original seeds. The local, full and five original random predictions matched the archived forecasts exactly. No negative predictions occurred in the evaluation. All four matching and mixture tests passed. The analysis uses previous calendar and location quotas from the [matching study](../matching/README.md). It does not use any Korean forecast targets after 2020. Phase 11 remains on hold.

[Development fits](development.csv) · [Individual scores](scores.csv) · [Annual and spring summaries](summary.csv) · [Paired intervals](intervals.csv) · [Forecast archive](paired.csv.gz)

Reproduce with the original project inputs and matching ledgers. The evaluation uses the 2022 fold training window. Its forecast dates are 2023–24.

```powershell
python src/proportion.py select
python src/proportion.py evaluate
python src/proportion_stats.py
python -m pytest -q tests/test_proportion.py tests/test_matching.py
```
