# Seasonal transfer in Tunis and Tozeur, 2017–2022

The fixed hybrid reduced spring MAE against both local controls in all six years. Spring was the only season in which it beat all available local history on average. This retrospective pattern warrants independent evaluation. No seasonal model was fitted or selected.

## Results

MAE in W/m², averaged equally across cities within each year and then equally across years. Lower is better. The last column counts years the hybrid beat full local history.

| Season | Last local year | 25 Korean + 175 local | Hybrid | Full local history | Wins |
|---|---:|---:|---:|---:|---:|
| Winter | 23.115 | 23.031 | 23.377 | 22.319 | 0/6 |
| Spring | 34.371 | 33.497 | 32.792 | 33.570 | 6/6 |
| Summer | 26.060 | 25.873 | 25.736 | 25.222 | 1/6 |
| Autumn | 24.245 | 23.903 | 23.864 | 23.340 | 0/6 |

| Spring | Prior local years available | Last local year | Full local history | Hybrid | Gain over full |
|---|---:|---:|---:|---:|---:|
| 2017 | 2 | 32.078 | 31.888 | 30.969 | 0.919 |
| 2018 | 3 | 35.479 | 34.565 | 34.132 | 0.433 |
| 2019 | 4 | 36.159 | 34.916 | 34.175 | 0.741 |
| 2020 | 5 | 36.120 | 35.495 | 34.639 | 0.856 |
| 2021 | 6 | 34.427 | 33.072 | 32.029 | 1.043 |
| 2022 | 7 | 31.963 | 31.484 | 30.810 | 0.674 |

- The hybrid reduced spring MAE by 1.579 W/m² (4.59%) against one local year and 0.778 W/m² (2.32%) against full local history. Omitting each year in turn left a mean gain of 0.724–0.847 against full history. This range measures sensitivity to individual years.
- The hybrid won all 12 city-spring comparisons against one local year and 11 of 12 against full history. Tozeur in 2018 was the exception at 32.444 versus 31.940. Averaging the cities, it beat full history in all 18 March, April and May comparisons. These are subdivisions of the same six springs.
- Spring RMSE, which gives larger misses more weight, averaged 50.887 for the hybrid, 51.019 for full history and 51.886 for one local year. Hybrid beat full history in 2017, 2021 and 2022 only. The MAE advantage does not establish consistent protection against large errors.
- Against full history the hybrid gained 0.675 W/m² in [2017–2018](earlier.csv) and 0.829 in [2019–2022](original.csv). The earlier pair had less training history. Neither group is a fresh independent test. The 2019–2021 folds informed hyperparameter selection, 2022 prompted this question and earlier data also contributed to later training. No claim about the weather mechanism follows from these comparisons.

## Method and checks

2017 is the earliest year allowing at least one complete Korean training year before the local year. For target year Y, Korean examples span 2015 through Y−2. Local training uses Y−1, or 2015 through Y−1 for the full control. Each training window includes the required three-hour history. The hybrid starts with 25 Korean trees then adds 175 pooled trees with 20% Korean and 80% Tunisian total weight. All configurations use the existing 200-tree budget. No new settings, weather filters or seasonal switching rules were tried.

Annual models forecast the same 48,784 eligible Tunisian site-hours from the development table, including 13,304 spring hours. Seasons follow the target midpoint in Tunisian time. Winter combines January, February and December of each forecast year. Spring covers March–May, summer June–August and autumn September–November. NASA POWER values are regional estimates. No additional rows were excluded. Nine negative model outputs across five hours were [retained and logged](negative_forecasts.csv).

Two runs produced identical [paired forecasts](paired.csv.gz). All 2022 predictions matched the controlled experiment and corresponding 2019–2021 annual transfer scores matched its selection records. The full suite passed 42 tests with eight existing pvlib warnings. No 2023–2024 observations entered model training or seasonal evaluation. Phase 09 remains on hold.

Reproduce from the project root with the project environment and existing controlled experiment outputs using `python src/seasonal_transfer.py` and `python -m pytest -q`.

[All models](all.csv) · [Years](seasons.csv) · [City MAE](cities.csv) · [City RMSE](city_rmse.csv) · [Months](months.csv) · [Gains and sensitivity](gains.csv)
