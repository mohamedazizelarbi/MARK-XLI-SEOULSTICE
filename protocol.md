# Project Seoulstice
Mohamed Aziz El Arbi · ESEN · Research protocol draft 0.1

## Question
Does adding six years of South Korean data to one year of Tunisian data reduce next-hour solar forecast error in Tunis and Tozeur? Repeat with Seoul and Daegu as targets in a secondary analysis.

## Experiment
Predict mean global horizontal irradiance (W/m²) over the next complete hour using information available at forecast time. Assume the latest completed hour is available for this retrospective simulation.

| Run | Training history or benchmark |
|---|---|
| A | Smart persistence |
| B | Tunisia 2021 |
| C | B plus South Korea 2015–2020 |
| D | Tunisia 2015–2021 |

Use the same features and shared model settings for B through D. Split by UTC target time. Tune on 2022 and reserve 2023–2024 for final evaluation. Swap countries for the reverse study.

## Primary outcome
Average daylight mean absolute error equally across the two target cities. We hypothesise that B minus C will be positive. Report the gain and a 95% paired bootstrap interval using 2,000 draws of seven-day blocks shared across sites and models. Check 14-day blocks. Compare C against D and A separately and report RMSE.

## Before freezing the protocol
- [ ] Verify NASA POWER hourly units, timestamps and coverage.
- [ ] Review three to five studies and record DOIs, sites, forecast horizons, benchmarks and limitations.
- [ ] Confirm daylight rules, missing data handling and feature availability against the roadmap.
