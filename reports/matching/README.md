# Does weather matching help transfer?

**No improvement over full pooling in any replay year.** This local follow-up was designed after observing Phase 10. Both the development years and the reused Tunisian test results are exploratory. The reverse study remains on hold.

| Training pool | 2019–22 MAE | 2023–24 MAE | 2023–24 RMSE | 2023–24 spring MAE |
|---|---:|---:|---:|---:|
| Local | 25.643 | 24.056 | 38.945 | 31.855 |
| Full Korean history added | 25.434 | 23.569 | 38.933 | 30.428 |
| Matched Korean hours added | 25.735 | 24.022 | 39.178 | 30.835 |
| Five random subsets, mean score | 25.016 | 23.349 | 38.873 | 30.259 |

All metrics in W/m² give equal weight to Tunis and Tozeur. Each year through 2022 uses one prior local year. The 2022 fit also supplies 2023–24 forecasts without updating. The [design](design.md) fixes source years, selection variables and random controls. Forecast features never include Korean weather. The source and local times in each ledger are UTC hour starts. Cloud amount uses the preceding hour and its change from two hours before. Matching measures similarity on these variables and solar proxies, with no claim to cover all atmospheric conditions.

The 2021 local training window selected 8,128 distinct hours from 48,828 Korean examples. Mean standardised distance fell from 2.804 for random pairs to 0.162 for matched pairs. Matching increased annual MAE by 0.452 against full pooling and by 0.673 against the random mean. Its tiny 0.035 gain over local training is inconclusive. It improved on local training in spring but trailed full pooling by 0.407.

All five site/year/month-stratified random samples beat full pooling in the combined 2023–24 comparison, with MAE from 23.248 to 23.492. Their mean gain of 0.221 over pooling was a post-hoc observation. Its paired 95% intervals were 0.035 to 0.421 and 0.004 to 0.432. These describe temporal variation conditional on five fixed samples. They do not account for seed selection, prior exploration or new years. Random controls inherit the matched calendar and city composition. The result warrants testing the balance of source data and retention of diverse examples. It does not isolate a cause. The random mean is an average across individual models, never a deployed ensemble.

[Scores](scores.csv) include both cities, years, spring, individual seeds and negative counts. [Intervals](intervals.csv) use reference minus matched, except for the explicitly named pooled minus random mean. [Paired outputs](paired.csv.gz) preserve all predictions. The four matches files identify each selected pair and its distances to the controls.

[Source records](cloud_sources.csv) cover 20 NASA POWER training site-years. All accompanying irradiance values matched the archive. The local and pooled controls reproduced the frozen 2022 and Phase 10 forecasts exactly. Two new tests check timing, uniqueness, counts and recomputed metrics. Run from the project root with original data and locked inputs.

```powershell
python src/match_cloud.py --fetch
python src/match_hours.py
python src/score_matches.py
python -m pytest -q tests/test_matching.py
```
