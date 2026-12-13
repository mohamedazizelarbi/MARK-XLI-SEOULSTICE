# Supplementary transfer experiments · 13 December 2026

**Status.** Fixed after development analyses and before evaluating 2023–2024. This dated amendment records follow-up questions motivated by the [scarcity](reports/scarcity/README.md), [controlled](reports/controlled/README.md), [seasonal](reports/seasonal_transfer/README.md) and [cloud](reports/spring/README.md) results. Those results are exploratory. The [original protocol](protocol.md) retains its primary Tunisia B versus C comparison, shared tuning grid, reverse study and decision rules. No supplementary result can replace the primary result.

## Common rules

For these Tunisia-only comparisons use the original protocol's site coordinates, clock, masks, 12 features, lag restrictions, exclusions, baselines and metrics. Use identical eligible Tunis and Tozeur target starts in [2023-01-01, 2025-01-01) UTC. Fit once with the indicated history. Do not refit on 2022, change settings for a season, clip predictions, or use Korean measurements or target weather at inference. The historical search used 2019–2021 folds and the research questions were refined after seeing 2022. These are prospective checks of those specific observations.

All supplementary learners use the fixed Phase 08 XGBoost settings, including depth 3, learning rate 0.05, 200 total trees, squared error, histogram training, one thread, seed 42 and full row and feature sampling. The Phase 09 winners apply only to the original B–D comparisons. Use [controlled training](src/controlled.py) and the existing development table order. Source K is Seoul and Daegu in 2015–2020. L is both Tunisian sites in 2021. F is both Tunisian sites over 2015–2021. These are full UTC calendar years. Each training example and its three inputs must lie inside the applicable window. Retain the fixed L and F controls even if the original study chooses different settings.

## Questions and signed contrasts

Every gain below is the first model's MAE less the second model's MAE in W/m². Positive favours the second model. Use the unweighted mean of the two city MAEs. Keep site scores, hour counts, RMSE and negative prediction counts visible.

1. **Pretraining.** Does a short Korean start improve on L? Fit P with 25 trees on K then 175 additional trees on L, preserving the original trees. Report L − P and F − P for the full test.
2. **Weighted continuation.** Does retaining Korean examples during continuation help? Fit H with 25 trees on K then 175 on the pooled data. For m local months give K total mass 3/(3+m) and local data m/(3+m), uniform within each country and normalised to mean weight one. At m = 12 this is 20% and 80%. Report L − H and P − H annually and over the full test.
3. **Spring.** The specified seasonal contrast is F − H in March–May. Show L − H and A − H for context. Use local target midpoint month. Report each year, both years together and all four seasons including losses. For combined scores first average hours within each city and then weight cities equally. Give equal-year averages alongside them for comparison to the historical replay. Keep the models constant throughout the year.

**Short-history sensitivity.** The earlier short windows confound duration with season. Fix one three-month case, October–December 2021, with all inputs inside the quarter. Compare local only, H with m = 3 (equal country mass), and a source control trained identically to H with 2015–2020 Tunisia replacing K. Report local minus H and source control minus H. This descriptive comparison addresses extra sample volume without choosing the best month on test. No search over windows or weights.

## Uncertainty and diagnostics

For full-period gains apply the original paired 2,000-draw UTC day-block procedure at seven and fourteen days. For spring resample within each 92-day spring separately, using the same days across cities and models, concatenating blocks and truncating within each year. Initialise NumPy default_rng(42) once per block length and process years chronologically. Combine sampled hours per site before equal-city averaging. Report 2.5th and 97.5th percentiles. These are nominal secondary intervals with no multiplicity adjustment. Report every contrast, including sign changes and intervals spanning zero. Do not promote a subgroup to a primary claim.

After forecasts are fixed, describe spring F − H, A − H and signed mean errors (prediction minus observation) for target POWER cloud amount above 80% with absolute change from the previous hour below 10 percentage points, and separately for all changes of at least 30 points. Follow the [cloud validation checks](src/spring_cloud.py) for any future retrieval. If cloud metadata, coverage, range or matching irradiance fails validation, report that diagnostic unavailable and preserve all forecast rows. Separately check the issue-time subgroup with previous clear sky at least 20 W/m² and previous GHI below half that estimate. Groups can overlap. No cloud value enters model fitting, eligibility, tuning or prediction.

## Interpretation

The historical hybrid reduced spring MAE relative to F but only won three of six springs on RMSE. Under steady heavy cloud, smart persistence was slightly better than H. Retain these benchmarks. Shared regional retrieval errors, training volume and selected seasonal hypotheses limit attribution to Korean climate. An MAE difference cannot establish plant revenue, site-level accuracy or live availability.
