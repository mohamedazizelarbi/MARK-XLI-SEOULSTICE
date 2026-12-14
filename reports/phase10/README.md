# Phase 10 · Next-hour irradiance in Tunisia, 2023–2024

**The improvement from pooling persisted, with uncertainty.** Adding 2015–2020 Korean observations to 2021 Tunisian training lowered mean absolute error (MAE) by 0.487 W/m², or 2.03%. Both cities improved in both years. The prespecified seven-day interval supports benefit. The fourteen-day sensitivity interval includes zero. Seven local years still achieved the lowest full-period MAE and RMSE.

**Spring replicated in the separate 200-tree experiment.** The weighted hybrid beat its seven-year local control on spring MAE in both years, with positive intervals at both block lengths. The spring advantage did not extend to the other seasons or to combined spring RMSE. The best tuned local model remained ahead of the hybrid in spring.

## Primary study

Results use W/m². Each city contributes half of each country metric. For combined results, compute each city's metric over all its matched hours first. Positive gain means lower error for the second model. All differences use unrounded predictions.

| Forecast | Tunis MAE | Tozeur MAE | 2023 MAE | 2024 MAE | Both MAE | Both RMSE |
|---|---:|---:|---:|---:|---:|---:|
| A0 · Ordinary persistence | 113.067 | 128.045 | 121.420 | 119.694 | 120.556 | 134.750 |
| A · Smart persistence | 35.649 | 30.485 | 33.379 | 32.756 | 33.067 | 51.518 |
| B · Local 2021 | 28.609 | 19.504 | 24.209 | 23.904 | 24.056 | 38.945 |
| C · B plus Korea 2015–20 | 28.213 | 18.926 | 23.779 | 23.360 | 23.569 | 38.933 |
| D · Local 2015–21 | 27.184 | 17.246 | 22.254 | 22.177 | **22.215** | **37.153** |

The B − C gain was 0.430 in 2023 and 0.544 in 2024. Tunis gained 0.396 across both years and Tozeur 0.578. Country RMSE barely moved. In Tunis it worsened from 45.594 to 46.810, while in Tozeur it fell from 32.297 to 31.055. The pooled model's signed bias was +3.629 versus −0.066 for B. Smart persistence was the stronger physical benchmark.

Rapid changes use absolute realised changes at or above each frozen 2021 B threshold (Tunis 187.474, Tozeur 203.312). For 1,498 rapid hours, B scored 39.457 and C 43.426, a loss of 3.969. On 14,774 other hours B scored 22.460 and C 21.515, a gain of 0.945. Actual target changes only label retrospective groups.

## Supplementary experiments

These learners retain 200 trees, depth 3 and rate 0.05. The primary models have 400 trees and depth 5. Compare like budgets when interpreting source effects. L and F are local controls. P keeps 25 Korean trees and adds 175 local trees. H keeps 25 Korean trees then uses 20% Korean and 80% local training weight for the remaining rounds. P and H use local 2021 observations.

| Model | Tunis MAE | Tozeur MAE | 2023 MAE | 2024 MAE | Both MAE | Both RMSE |
|---|---:|---:|---:|---:|---:|---:|
| L · Local 2021 | 29.802 | 20.627 | 25.532 | 24.898 | 25.214 | 39.541 |
| F · Local 2015–21 | 28.846 | 19.856 | 24.523 | 24.179 | 24.351 | 38.736 |
| P · Pretraining | 29.604 | 20.017 | 24.983 | 24.639 | 24.811 | 39.727 |
| H · Hybrid | 29.244 | 19.922 | 24.685 | 24.481 | 24.583 | 39.371 |
| L3 · Oct–Dec 2021 | 43.289 | 45.615 | 44.675 | 44.230 | 44.452 | 69.495 |
| H3 · Quarter plus Korean history | 30.436 | 22.395 | 26.713 | 26.119 | 26.415 | 41.600 |
| T3 · Quarter plus older local history | 28.920 | 19.676 | 24.605 | 23.992 | 24.298 | 38.888 |

P and H both beat L. H overtook P on test, reversing their 2022 order. L − H was 0.846 and 0.417 by year, P − H was 0.297 and 0.158. Against F, H lost 0.232 on the combined MAE with inconclusive intervals. F beat P under both checks.

The last quarter supplies 1,744 local training hours. H3 pretrains on 48,828 Korean hours then gives each pool half the continuation weight. T3 follows the same procedure with 48,802 older Tunisian hours. H3 cut L3 error by 40.58%, but T3 beat H3 by 2.117 W/m². Other history helps substantially in this restricted case. The result cannot establish a uniquely Korean benefit or isolate archive length from seasonal coverage.

## Seasonal tests

The four seasons use local target midpoint months. Winter combines January, February and December within each calendar year. Hours and gains are pooled across years unless labelled otherwise. B − C is the original comparison. F − H is the prespecified supplementary spring contrast.

| Season | Hours | B − C | F MAE | H MAE | F − H 2023 | F − H 2024 | F − H combined | F − H equal years |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Winter | 3,326 | −0.159 | 20.655 | 21.075 | −0.299 | −0.539 | −0.420 | −0.419 |
| Spring | 4,436 | +1.427 | 31.790 | 31.207 | +0.945 | +0.221 | +0.583 | +0.583 |
| Summer | 4,760 | +0.511 | 21.493 | 21.996 | −0.491 | −0.516 | −0.504 | −0.504 |
| Autumn | 3,750 | −0.082 | 22.401 | 23.087 | −0.936 | −0.437 | −0.687 | −0.686 |

The two newly evaluated springs follow the six exploratory springs. Only these two were reserved. H beat F in three of four new city-springs. In Tunis in 2024 H lost 0.892, offset by a 1.334 gain in Tozeur. Spring RMSE was 47.531 versus 48.097 for H versus F in 2023 and 49.344 versus 48.372 in 2024. Combined RMSE was 48.461 versus 48.270. The tuned seven-year D scored 28.991 spring MAE, below H's 31.207.

### Cloud diagnostics after forecasting

Ranges and definitions follow the [supplement](../../supplement.md). Bias is forecast minus observation. Groups overlap and do not enter the predictors.

| Spring group | Hours | A MAE | F MAE | H MAE | F − H | A − H | Bias A / F / H |
|---|---:|---:|---:|---:|---:|---:|---|
| Cloud >80%, hourly change <10 points | 732 | 44.185 | 46.767 | 43.420 | +3.347 | +0.765 | −0.665 / +25.788 / +20.589 |
| Absolute cloud change ≥30 points | 222 | 63.926 | 57.544 | 57.967 | −0.423 | +5.959 | −7.742 / −9.687 / −3.947 |
| Previous GHI below half clear sky, previous clear sky ≥20 | 275 | 55.080 | 61.393 | 55.630 | +5.763 | −0.550 | −26.059 / +10.167 / −6.890 |

Steady heavy cloud covered 16.5% of spring site-hours. Within each city, summing F absolute error minus H absolute error over these hours and dividing by all spring hours, then averaging cities, gives 0.554 of the 0.583 gain (95.1%). This is a share of net improvement after offsets. H reduced overprediction and narrowly beat smart persistence here, reversing the exploratory order. The steady-cloud gain over F was 4.124 in 2023 and 2.196 in 2024. Sharp cloud changes gave −2.344 then +0.366. The issue-time dim subgroup gave +10.307 then +0.208. These are associations. The shared regional product, small subgroups and two-year horizon limit causal interpretation.

## All paired 95% intervals

2,000 paired moving-block replicates per length, seed 42. The full analysis samples consecutive UTC days across the 731-day period. Spring draws stay within each 92-day spring, combining both years' sampled hours before city averaging. Intervals use the 2.5th and 97.5th percentiles. Supplementary intervals are nominal with no multiplicity adjustment.

| Reference minus candidate | Gain | 7 days | 14 days |
|---|---:|---:|---:|
| **B − C** | +0.487 | +0.033 to +0.933 | −0.083 to +1.056 |
| D − C | −1.354 | −1.693 to −1.043 | −1.764 to −1.002 |
| A − C | +9.498 | +8.806 to +10.078 | +8.610 to +10.253 |
| L − P | +0.404 | +0.143 to +0.653 | +0.085 to +0.688 |
| F − P | −0.460 | −0.724 to −0.184 | −0.788 to −0.167 |
| L − H | +0.631 | +0.306 to +0.958 | +0.255 to +1.042 |
| P − H | +0.228 | +0.049 to +0.418 | +0.012 to +0.487 |
| F − H | −0.232 | −0.507 to +0.049 | −0.548 to +0.091 |
| A − H | +8.484 | +7.874 to +9.022 | +7.677 to +9.221 |
| L3 − H3 | +18.037 | +14.726 to +21.777 | +13.436 to +23.408 |
| T3 − H3 | −2.117 | −2.671 to −1.583 | −2.853 to −1.478 |
| Spring F − H | +0.583 | +0.041 to +1.267 | +0.039 to +1.381 |
| Spring L − H | +1.486 | +0.757 to +2.352 | +0.671 to +2.515 |
| Spring A − H | +8.207 | +7.083 to +9.139 | +6.924 to +9.191 |

## Audit and reproduction

At [the frozen revision](https://github.com/mohamedazizelarbi/Seoulstice/tree/5ec4bbe3dbf0ba60c3c2a21973f1ceeb5903d8cd), the [protocol](../../protocol.md), [supplement](../../supplement.md) and [lock](../freeze/lock.json) predate scoring. The 2022 settings were never retuned. The supplementary source control T3 was fitted only on its specified pre-2022 windows. The original reverse experiment is reserved for Phase 11.

- [Coverage](coverage.csv) reconciles 35,088 scheduled site-hours. No missing hours, no quality flags and no history failures. The midpoint elevation rule excluded 18,816 hours at or below 5°. All models share 8,110 Tunis and 8,162 Tozeur targets. The [eight negative predictions](negative_predictions.csv) across four Tunis hours remain unmodified and scored.
- [NASA cloud sources](cloud_sources.csv) cover all 35,088 hours. Each accompanying irradiance value matched the archive. [Spring diagnostic keys](spring_keys.csv) join to [forecast rows](predictions.csv) by site and UTC target start. [Run identifiers](run.json) map model columns to the fitted file hashes or baseline names.
- [Full scores](scores.csv), [gains](gains.csv), [equal-year means](equal_year.csv) and [intervals](intervals.csv) retain unrounded results. Each period and subgroup includes site-specific MAE, RMSE, mean signed error, counts and negative outputs.
- On the original archived snapshot with the six frozen models and supplementary artefacts available, run the commands below. Replaying the export verifies byte identity. The cloud step requires network access on a fresh cache. Keep the prior lock unchanged. Source revisions must be reviewed before replay. Independent tests reconstruct scores and intervals using paired daily error differences.

```powershell
python src/phase10.py
python src/phase10_cloud.py --fetch
python src/score10.py
python -m pytest -q
```

Two runs produced the same forecast SHA-256. All 49 tests passed with eight existing pvlib deprecation warnings. These are simulated next-hour forecasts of NASA POWER regional GHI assuming immediate availability of completed observations. Accuracy at a physical plant and commercial value remain unmeasured.
