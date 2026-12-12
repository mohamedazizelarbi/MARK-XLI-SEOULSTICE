# Phase 06 · Next-hour solar benchmarks

**Smart persistence had lower mean absolute error and root mean squared error at all four sites in 2022.** Its equal-site mean absolute error fell by 72.33% relative to ordinary persistence in Tunisia and by 70.19% in South Korea. These results compare two physical baselines. They leave the value of adding overseas training data open.

## Validation results

Both methods forecast the same next-hour mean global horizontal irradiance (GHI). Errors are in W/m² and lower is better. Each country gives equal weight to the two city MAEs and separately to the two city RMSEs. Hour counts are sums.

| Area | Matched hours | Ordinary MAE | Smart MAE | MAE reduction | Ordinary RMSE | Smart RMSE |
|---|---:|---:|---:|---:|---:|---:|
| Tunis | 4,051 | 114.37 | 36.24 | 68.31% | 129.51 | 55.67 |
| Tozeur | 4,077 | 128.98 | 31.09 | 75.90% | 142.84 | 47.70 |
| **Tunisia** | **8,128** | **121.67** | **33.67** | **72.33%** | **136.18** | **51.68** |
| Seoul | 4,063 | 100.12 | 31.41 | 68.62% | 116.54 | 47.55 |
| Daegu | 4,071 | 104.95 | 29.71 | 71.69% | 119.81 | 45.30 |
| **South Korea** | **8,134** | **102.53** | **30.56** | **70.19%** | **118.17** | **46.42** |

[Full precision scores](scores.csv) · [All 16,262 paired predictions](validation.csv) · [Settings and eligibility](method.md)

Ordinary persistence (A0) repeats the last completed hour. Smart persistence (A) adjusts it for the expected change in clear-sky sunlight. That adjustment tracks the Sun’s rise and decline. It cannot anticipate every abrupt change. The largest smart miss was in Seoul on 7 August 2022 from 11:00 to 12:00 local time. The preceding GHI was 121.55 W/m², smart predicted 136.28 W/m² and POWER reported 527.35 W/m². The absolute error was 391.07 W/m². The data used here do not establish the cause.

In 1,253 eligible hours the previous clear-sky estimate was below 20 W/m², so both forecasts were identical. Their pooled MAE on those hours was 85.25 W/m². Smart persistence averaged 27.67 W/m² on the remaining 15,009 hours. These groups differ in lighting conditions, so the comparison cannot isolate the effect of the fallback rule. No threshold was tuned.

## Daylight edges and cloud checks

![Observed GHI and ordinary and smart forecasts on twelve local training days](examples.png)

Ordinary persistence lags the changing daylight profile. The blue bands mark the first and last hours with positive modelled clear-sky GHI. Smart persistence used the fallback at all twelve sunrise windows. In the twelve sunset windows its mean absolute error was 2.66 W/m² compared with 107.92 for ordinary persistence. Only one of those sunset windows qualified for daylight scoring. These checks include low sun for illustration.

Gold bands mark 52 eligible training hours with NASA POWER cloud amount between 25% and 75% inclusive. Here ordinary MAE was 109.41 W/m² and smart MAE was 35.64 W/m². The twelve days were selected by a [training-period variability rule](../exploration/README.md). These small descriptive subsets do not enter the validation table. Cloud amount is a gridded diagnostic, never an input.

[Hourly examples](examples.csv) · [NASA requests and hashes](cloud_sources.csv)

## Evidence and limits

- The [audit tests](../../tests/test_baselines.py) use the original 2021 and 2022 NASA POWER JSON files and their archived checksums. They reconstruct the daylight keys with solar positions, recompute clear sky using lower-level pvlib calls and hourly resampling, and verify the preceding GHI, both forecasts, fallback and scores. Both implementations use the same pvlib physics.
- The [cloud check](../../src/example_cloud.py) requested two UTC dates per local example day. All 576 accompanying GHI values matched the annual archive. The twelve local days supply 288 plotted hours. No values were filled or clipped.
- The benchmark assumes immediate access to the preceding completed hour. The reference is a NASA regional estimate. Independent ground accuracy, real-time availability and performance in the reserved 2023–2024 period remain unverified.

See the [reproduction commands](../../README.md#reproduce-the-study).
