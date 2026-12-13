# Why did the hybrid help in spring?

**The main difference was less overprediction under persistent heavy cloud.** The 2017–2022 spring MAE gain over all available local history was modest at 0.778 W/m² (2.32%). Heavy, steady cloud accounted for 0.706 W/m² of that net gain. This identifies where the models differed. It cannot establish why Korean training produced the difference.

## Value of the result

| Model | Spring MAE (W/m²) | Hybrid reduction |
|---|---:|---:|
| Smart persistence | 41.454 | 20.89% |
| One local year | 34.371 | 4.59% |
| All prior local years (2–7) | 33.570 | 2.32% |
| Hybrid | 32.792 | — |

Across 13,304 eligible hours the hybrid won six springs on MAE and three on RMSE against full local history. The mean MAE gain was 1.02 in Tunis and 0.54 in Tozeur. A [paired moving-block analysis](intervals.csv) gave 95% ranges of 0.54–1.14 W/m² with seven-day blocks and 0.61–1.16 with fourteen. Each of 2,000 draws resampled days within each spring, with the cities paired and years fixed. These describe within-sample variation. They omit model and season selection and uncertainty about future years. Energy and financial value remain unmeasured.

## Where the gain came from

[Cloud groups](cover_motion.csv) use NASA POWER cloud amount during the forecast hour and its absolute change from the preceding hour. These are retrospective observations only. Contributions equal the group's weighted frequency times its MAE improvement. Opposing losses reduce the net gain.

- **Cloud cover above 80% changing by less than 10 percentage points** occurred on 2,745 spring hours (20.6% weighted share). The full model overpredicted by 24.58 W/m² on average. The hybrid forecast 7.04 lower, reducing bias to +17.54 and MAE from 44.41 to 40.99. This group's contribution was positive every spring, ranging from 0.52 to 0.81 W/m². It accounted for about 91% of the net gain. Smart persistence achieved 40.87 here, slightly better than the hybrid. Persistence scales the previous hour's irradiance by the expected clear-sky change with a weak-sun fallback.
- **Large changes** of at least 30 percentage points across all cloud levels increased hybrid MAE by 1.43 versus full history. The difference rose to 4.60 when target cover exceeded 80%. [Cloud movement](motion.csv) provides little support for a rapid-change advantage.
- **A clue available before prediction** was previous-hour irradiance below half of modelled clear-sky irradiance, excluding weak sun below 20 W/m² clear sky. In these 983 hours the hybrid reduced MAE from 48.86 to 43.90 and signed bias from +13.69 to −1.97. The [gain appeared every year](annual_prior.csv). This group overlaps the cloud groups and its contribution cannot be added to theirs.

## Why spring stands out

Spring had the highest average cloud amount (47.1%) and hourly cloud movement (10.09 percentage points). Steady heavy cloud was more frequent in spring (20.6%) than winter (14.5%), autumn (12.1%) or summer (3.5%). The hybrid helped more per such hour in summer, but those hours were uncommon. In winter it performed worse even under steady heavy cloud.

Reweighting the other seasons' average gains to match the spring distribution across 27 [cloud, movement and elevation groups](mix.csv) yielded **−0.60 W/m²**, compared with the observed **+0.78**. Every spring group had other-season observations, with as few as 12. The measured mix alone does not reproduce spring performance. Differences within broad groups, seasonal inputs, training histories and shared errors in NASA products remain possible explanations. This comparison cannot isolate a causal effect of Korea or distinguish geography from the benefit of extra training examples.

## Audit

[Design](design.md) · [NASA request URLs and hashes](cloud_sources.csv) · [Seasonal results](seasons.csv) · [Original predictions](../seasonal_transfer/paired.csv.gz)

All 105,168 supplementary NASA POWER UTC site-hours passed cloud range and coverage checks. Each accompanying irradiance value matched the archived series. Cloud and irradiance estimates are regional and may share source inputs. No hours were dropped from the 48,784 saved forecasts, including negative predictions. City and year weights are equal within each season. Columns named after models contain MAE. Positive gain favours the hybrid over full local history. Bias is prediction minus observation. No fitting, tuning, test-year analysis or change to Phase 09.

Run `python src/spring_cloud.py --fetch` once if the cache is absent, then `python src/spring.py` and `python -m pytest -q`. The full suite passed 44 tests, including an independent replay of the steady heavy-cloud calculation. Eight existing pvlib warnings remain.
