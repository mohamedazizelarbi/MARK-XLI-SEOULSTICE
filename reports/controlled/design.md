# Final exploratory experiment · Design before fitting

Phase 09 is on hold. The earlier 2022 results are known. This comparison is exploratory, with no 2023–2024 feature or target access. Keep the original protocol, model files and scarcity results intact. Use the same 12 predictors, XGBoost squared error, seed 42, depth 3, learning rate 0.05 and 200 trees in total. No clipping or early stopping.

## Primary question

Can pretraining plus adaptive country weights lower 2022 equal-city daylight MAE versus the saved 100 Korean + 100 Tunisian trees with 12 local months? Compare with its unrounded predictions. Positive gain means lower error. Report the point estimate separately from whether a paired interval excludes zero. Check RMSE and both cities too.

## Selection and controls

Before scoring 2022, rank candidates by mean of six site-year MAEs for 2019, 2020 and 2021. In each fold the target year follows one local calendar year. Use Korean rows from January 2015 up to but excluding that local year. This supplies three, four, then five source years. Reserve 2015–2020 Korea and 2021 Tunisia for the 2022 comparison. Each input hour and label must be inside its own training window. Historical folds simulate earlier decisions and may share training data. They are not independent replications.

1. Pretrain on Korea for p = 25, 50, 75, 100, 125 or 150 trees. Add 200 − p trees with local examples only. Keep the original trees fixed.
2. Adaptive weighting without pretraining. Train 200 trees on the combined pool. For m local months, assign Korea total weight k/(k+m) and Tunisia m/(k+m), with k = 1, 3, 6 or 12. Divide country mass equally over its examples and normalise overall mean weight to one. The Korean share falls as the local archive grows.
3. **Primary hybrid.** Cross all six p values with the four k values. Pretrain p trees on Korea and apply the adaptive weights to the remaining rounds.

Choose one configuration per family using the earlier 12-month folds only, breaking exact ties by fewer Korean-only rounds then smaller k. No reselection using 2022. Reuse all three selected settings for secondary one-, three- and six-month windows ending at the same year boundary. This tests the weight rule without tuning on those shorter windows. The local-only control and original pretraining control also use 200 trees. Include seven years of local history as context for the 12-month comparison.

Save selection results before the evaluation process starts. Check identical validation keys and source hashes. Compare the selected models with both controls using 2,000 paired calendar-block resamples, seed 42, seven days and a fourteen-day sensitivity check. Resample both sites together, preserve hour counts, then weight the city MAEs equally. Intervals describe variation within 2022 given fixed forecasts. They do not account for earlier exploration, model selection or new years. No further grid expansion after results are known.
