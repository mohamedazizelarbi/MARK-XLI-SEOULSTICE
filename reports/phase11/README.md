# Phase 11 · Does Tunisian history help Korean solar forecasts?

Adding six years of Tunisian history to one Korean year increased next-hour global horizontal irradiance MAE by **3.859 W/m² (14.35%)** across Seoul and Daegu in 2023–2024. Both cities lost accuracy in both years. Seven Korean years gave the lowest error.

## Frozen evaluation

The [protocol](../../protocol.md) gives each city half the weight. All errors below use W/m². Bias is forecast minus observed. We loaded the saved Phase 09 XGBoost models with 400 trees, depth 5, learning rate 0.05 and seed 42. We retained 2022 for validation and did no further fitting, selection or optimisation.

| Forecast | Training rows | MAE | RMSE | Bias | Seoul RMSE | Daegu RMSE |
|---|---:|---:|---:|---:|---:|---:|
| A0 Ordinary persistence | — | 99.972 | 115.725 | −7.192 | 114.108 | 117.343 |
| A Smart persistence | — | 30.872 | 46.698 | −7.564 | 46.188 | 47.207 |
| B Korea 2021 | 8,126 | 26.895 | 42.581 | +0.285 | 42.441 | 42.721 |
| C B plus Tunisia 2015–2020 | 56,928 | 30.753 | 44.733 | −5.320 | 44.568 | 44.897 |
| D Korea 2015–2021 | 56,960 | 24.517 | 40.221 | +0.354 | 39.943 | 40.500 |

## MAE by site, year and conditions

| Sample | Hours | A0 | A | B | C | D |
|---|---:|---:|---:|---:|---:|---:|
| Seoul | 8,136 | 98.104 | 30.837 | 26.743 | 31.026 | 24.402 |
| Daegu | 8,149 | 101.840 | 30.907 | 27.046 | 30.480 | 24.632 |
| 2023 Seoul | 4,064 | 97.809 | 30.930 | 27.132 | 31.155 | 24.711 |
| 2023 Daegu | 4,070 | 102.447 | 31.474 | 27.485 | 31.679 | 25.119 |
| 2023 both | 8,134 | 100.128 | 31.202 | 27.309 | 31.417 | 24.915 |
| 2024 Seoul | 4,072 | 98.399 | 30.744 | 26.355 | 30.898 | 24.093 |
| 2024 Daegu | 4,079 | 101.234 | 30.342 | 26.608 | 29.284 | 24.146 |
| 2024 both | 8,151 | 99.817 | 30.543 | 26.481 | 30.091 | 24.120 |
| Winter | 3,347 | 89.540 | 23.960 | 18.420 | 27.491 | 16.117 |
| Spring | 4,443 | 108.977 | 34.314 | 30.634 | 34.685 | 27.831 |
| Summer | 4,774 | 100.321 | 35.772 | 32.212 | 32.382 | 29.617 |
| Autumn | 3,721 | 98.151 | 26.687 | 23.225 | 26.899 | 21.566 |
| Rapid change | 1,579 | 200.174 | 45.727 | 35.544 | 40.778 | 34.281 |
| Other | 14,706 | 89.225 | 29.322 | 25.994 | 29.709 | 23.499 |

Winter shows the largest loss. C underpredicted by 17.721 on average in winter and overpredicted by 7.718 in summer. Summer came closest to parity, with a small improvement in Seoul (31.915 to 31.898) and deterioration in Daegu (32.510 to 32.866). These patterns suggest seasonal differences worth investigating. They cannot isolate a weather mechanism. The descriptive rapid-change split uses absolute hourly changes at or above each site's 2021 training 90th percentile (Seoul 180.32, Daegu 180.535), applied after prediction.

## Paired uncertainty

Positive MAE gains favour C. Each 95% interval uses 2,000 paired moving-block draws across 731 UTC days with seed 42, sharing dates across sites and forecasts.

| Comparison | Gain | Relative | 7-day interval | 14-day interval |
|---|---:|---:|---:|---:|
| B − C | −3.859 | −14.35% | [−4.710, −2.977] | [−5.030, −2.641] |
| D − C | −6.236 | −25.44% | [−7.084, −5.371] | [−7.357, −5.089] |
| A − C | +0.119 | +0.39% | [−0.729, +1.038] | [−1.034, +1.222] |

Both checks support harm relative to B and D. C's small advantage over smart persistence, the strongest physical benchmark, is inconclusive. In [Phase 10](../phase10/intervals.csv), adding Korean history in Tunisia reduced MAE by 0.487 (2.03%), with support only under seven-day blocks. These separate comparisons provide no formal test of the difference between directions. Four NASA POWER grid cells and shared product errors limit conclusions about countries and ground sensors.

## Audit and reproduction

[Coverage](coverage.csv) accounts for all 35,088 site-hours without gaps, duplicates or flagged readings. The midpoint solar elevation rule excluded 18,803 hours at or below 5°. All five methods scored the same 16,285 hours. Two [negative forecasts](negative_predictions.csv) remain unaltered and scored. D predicted −0.791 in Seoul on 14 December 2023 at 07:00 UTC and C predicted −4.376 in Daegu on 6 October 2024 at 08:00 UTC.

With the original local archive, processed data, frozen models and matching environment, run `python src/phase11.py` then `python -m pytest -q` from the repository root. The replay checks the freeze and model hashes, rebuilds targets from archived NASA records and requires byte-identical [forecasts](predictions.csv). Independent tests recalculate the scores and interval endpoints.

[Run record](run.json) · [All scores](scores.csv) · [All gains](gains.csv) · [Equal-year sensitivity](equal_year.csv) · [Intervals](intervals.csv)
