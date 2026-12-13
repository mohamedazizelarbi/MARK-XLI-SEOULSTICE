# Can Korean pretraining beat 24.85 W/m²?

**Yes on the 2022 validation sample.** The primary hybrid reduced equal-city daylight MAE by 0.209 W/m² (0.84%). Optimised pretraining alone produced the lowest 12-month error, improving by 0.268 W/m² (1.08%). Both improved in both cities. Neither gain over the original transfer model is conclusive. Phase 09 remains on hold.

## Twelve months of local history

Each row uses the same 4,051 Tunis and 4,077 Tozeur forecast hours. Errors are in W/m². Each city contributes half to each summary metric. Negative predictions remain in the scores.

| Model | Tunis MAE | Tozeur MAE | Mean MAE | Mean RMSE | Negative forecasts |
|---|---:|---:|---:|---:|---:|
| Local only | 29.681 | 20.411 | 25.046 | 38.441 | 0 |
| Original 100 Korean + 100 local | 29.483 | 20.209 | 24.846 | 38.671 | 0 |
| Adaptive weights alone | 29.503 | 20.414 | 24.958 | 38.833 | 1 |
| **Primary hybrid** | 29.310 | 19.964 | **24.637** | 38.487 | 1 |
| 25 Korean + 175 local | 29.390 | 19.765 | **24.577** | 38.400 | 0 |
| Seven local years for context | 28.927 | 19.428 | 24.178 | 37.519 | 2 |

The hybrid had the lowest Tunis MAE among the one-year models. Tozeur favoured pure pretraining by a larger margin. The hybrid predicted −11.43 and adaptive weighting alone −10.50 in Tunis on 28 April 2022 at 17:00 UTC, when NASA POWER reported 6.57. These are unconstrained model outputs. No readings were altered or forecasts dropped. The seven-year control also went negative at that hour and on 30 April at 17:00 UTC.

## How much evidence is there?

Paired 95% intervals for the gain in MAE, in W/m². Positive favours the candidate.

| Candidate versus reference | Gain | 7-day blocks | 14-day blocks |
|---|---:|---:|---:|
| Hybrid versus original | 0.209 | −0.051 to 0.460 | −0.068 to 0.487 |
| Pretraining versus original | 0.268 | −0.076 to 0.583 | −0.146 to 0.599 |
| Hybrid versus local only | 0.409 | 0.023 to 0.832 | −0.018 to 0.889 |
| Pretraining versus local only | 0.469 | 0.119 to 0.832 | 0.093 to 0.844 |

The clearest 12-month evidence for Korean data comes from the 25-tree start versus local-only training. It reduced MAE by 1.87%. The gap to seven local years was still 0.400 W/m². These intervals describe fixed forecasts in a previously explored year. They omit selection uncertainty and year-to-year variation. NASA POWER provides regional estimates. Station accuracy remains unknown.

## Secondary windows

All local windows end on 1 January 2022 exclusive. Settings stayed fixed. The Korean weight applies only during pooled training.

| Local months | Korean weight | Local MAE | Original MAE | Pretraining MAE | Adaptive MAE | Hybrid MAE |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 75% | 110.863 | 33.870 | 58.747 | 26.936 | 26.982 |
| 3 | 50% | 45.780 | 28.917 | 39.842 | 27.009 | 26.764 |
| 6 | 33.3% | 28.567 | 25.673 | 26.923 | 26.015 | 25.053 |
| 12 | 20% | 25.046 | 24.846 | 24.577 | 24.958 | 24.637 |

Adaptive weighting helped most with limited local history. The hybrid beat original transfer at one and three months with both intervals above zero. December alone is an unusually poor local training sample. These windows confound season with archive length. The 25-tree start alone lost to original transfer in every shorter window.

## Verification and reproduction

The [design](design.md) fixed the grid and comparison before fitting. Selection used 34 settings across 2019–2021, with equal weight for six city-year MAEs. The hybrid won the historical ranking at 27.096 with 25 Korean trees and k = 3. The other family winners used 25 Korean trees or k = 3 respectively. The 2022 comparison used 48,828 Korean examples from 2015–2020 and up to 8,128 Tunisian examples from 2021. All training lags stayed inside their permitted windows. Only Tunisian observations and time/solar features enter Tunisian inference. No 2023–2024 data entered selection or scoring.

From the project root in the project environment with the development table and prior comparison and scarcity outputs available, run

```powershell
python src/controlled.py
python src/evaluate_controlled.py
python -m pytest -q
```

Two runs reproduced the same selection, model and result hashes. All 20 fitted evaluation models reproduced their forecasts after reload. The original local and transfer predictions matched exactly across all four windows. Independent metric checks passed. The suite passed 40 tests with eight existing pvlib deprecation warnings.

See [fold scores](fold_scores.csv), [ranking](ranking.csv), [frozen settings](selection.json), [paired predictions](paired.csv), [scores](scores.csv), [intervals](intervals.csv) and [checksums](checksums.json). Fitted models remain local under `data/processed/controlled`. Close the exploratory search here. Any confirmation should specify the model and comparison before opening independent years.
