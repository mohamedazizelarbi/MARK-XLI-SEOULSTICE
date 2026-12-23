# Equal-budget comparison of Korean and Tunisian training history

Adding Korean examples reduced MAE by **1.155 W/m² (4.86%)** relative to resampling the one available Tunisian year. Using older Tunisian examples instead reduced MAE by another 0.226 W/m². Both differences persisted at the two block lengths. The mixed ensemble narrowly beat the old 22.634 benchmark, with uncertainty spanning zero. This is an exploratory comparison on the same 16,272 site-hours already evaluated in Phase 10. The result includes the benefit of adding new observations. It cannot attribute that benefit specifically to Korean climate.

## Results

All scores are in W/m². Each ensemble averages 12 raw forecasts first. Each country metric averages the two city metrics equally. The final two rows are saved references.

| Training | Mean member MAE | Tunis MAE | Tozeur MAE | Ensemble or reference MAE | RMSE |
|---|---:|---:|---:|---:|---:|
| One local year | 24.379 | 28.344 | 19.167 | 23.756 | 38.803 |
| One year plus Korea | 23.286 | 27.267 | 17.934 | 22.601 | 38.058 |
| Seven local years sampled | 23.119 | 27.223 | 17.527 | 22.375 | 37.207 |
| Earlier mixed ensemble | — | 27.329 | 17.940 | 22.634 | 38.095 |
| Phase 10 full local model | — | 27.184 | 17.246 | 22.215 | 37.153 |

All twelve mixed members beat their one-year counterparts. Eleven of twelve older-local members beat their mixed counterparts. In Tunis, mixed RMSE was slightly higher than one-year RMSE (45.569 versus 45.402). In Tozeur it was lower (30.547 versus 32.205).

| Period | One year | Mixed | Seven years sampled |
|---|---:|---:|---:|
| 2023 | 23.910 | 22.735 | 22.462 |
| 2024 | 23.601 | 22.466 | 22.288 |
| Winter | 18.958 | 18.046 | 18.118 |
| Spring | 31.852 | 29.614 | 29.375 |
| Summer | 21.507 | 20.758 | 20.305 |
| Autumn | 21.232 | 20.623 | 20.439 |

Spring showed the largest improvement over one local year, but older local history performed better than the mixed ensemble in spring. The Phase 10 seasonal study used a different 200-tree hybrid and control. Winter was the only season where the mixed ensemble beat the sampled seven-year ensemble.

## Paired MAE gains

Positive values favour the second model. We used 2,000 paired moving-block draws, seed 42, sharing the same UTC days across cities and models. These nominal 95% intervals condition on the fitted forecasts and exclude uncertainty from earlier experiments and the choice of training proportion.

| First minus second | Gain | 7 days | 14 days |
|---|---:|---:|---:|
| One year minus mixed | +1.155 | +0.793 to +1.552 | +0.732 to +1.612 |
| Seven years minus mixed | −0.226 | −0.430 to −0.034 | −0.468 to −0.009 |
| Old record minus mixed | +0.034 | −0.011 to +0.087 | −0.016 to +0.087 |
| Old record minus seven years | +0.259 | +0.066 to +0.473 | +0.045 to +0.510 |

## Budget and verification

The [design](design.md) fixes the base of 8,128 Tunisian examples from 2021, 6,096 extra draws with replacement per member, the same monthly counts, 400 trees at depth 5 and rate 0.05, seed 42 and the same predictors. Each ensemble processes 170,688 training rows including repetitions and fits 4,800 trees. Actual runtime may vary. The one-year members reuse 8,128 distinct examples. Mixed and seven-year members average 13,837 and 13,836 distinct examples respectively. The full Phase 10 model trained on 56,930 rows in a single fit.

The earlier record used different seeds, quotas by city and sampling without replacement. It was reconstructed from the archived predictions at 22.63431564520615. One seven-year member (seed 304) predicted −7.890 in Tunis on 30 April 2024 at 17:00 UTC. This output was retained. None of the three final ensembles produced negative forecasts.

Both runs produced identical compressed prediction hashes. Five targeted tests passed, including independent reconstruction of budgets, ensemble averages, metrics and 18 intervals. No Korean test targets were accessed. Phase 11 is on hold.

[Member logs](members.csv) · [Site and season metrics](scores.csv) · [Intervals](intervals.csv) · [Forecasts](paired.csv.gz) · [Configuration and hashes](run.json)

Run with the original development snapshot, matching ledgers, proportion predictions and Phase 10 files in place.

```powershell
python src/ensembles.py
python src/ensemble_stats.py
python -m pytest -q tests/test_ensembles.py tests/test_proportion.py
```
