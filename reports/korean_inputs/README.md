# Can recent Korean irradiance help predict the next hour in Tunisia?

**Exploratory replay, 13 December 2026.** No reliable benefit from adding recent Korean GHI to the local inputs. The separate Phase 10 comparison added Korean training examples. This replay instead adds two columns to each Tunisian example. Phase 11 remains paused.

| Korean inputs | Equal-city MAE | RMSE | MAE gain over local |
|---|---:|---:|---:|
| None | 25.6431 | 40.9710 | — |
| Latest completed hour | 25.6393 | 40.9167 | +0.0038 |
| Same civil hour as the Tunisian target, eight hours earlier | 25.8085 | 41.1895 | −0.1654 |
| Latest hour shifted back one week | 25.6788 | 40.9495 | −0.0357 |
| Matched civil hour shifted back one week | 25.8274 | 41.1193 | −0.1843 |

Errors in W/m². Each year from 2019 to 2022 uses the preceding calendar year of Tunisian training targets, with the standard three local lags inside that year. All five variants use the same local features and Phase 09 settings (400 trees, depth 5, learning rate 0.05 and seed 42). Each Korean input is raw hourly regional GHI for Seoul and Daegu at UTC target start minus 1, 8, 169 or 176 hours. Earlier Korean history is permitted for these lags. No subsequent observation enters any prediction. Immediate delivery of completed observations is a simulation assumption. Operational availability has not been verified.

For example, at noon in Tunis it is 20:00 in Seoul. The latest completed Korean interval is 19:00–20:00 there, while the clock-matched interval was 12:00–13:00 there and ended seven hours before forecast issue. At least one Korean midpoint exceeded 5° elevation for 12,356 of 32,530 targets with the latest hour and 32,418 with the matched clock. Even on the first subset, adding recent Korean readings increased MAE from 22.700 to 22.818.

Recent readings improved MAE in 2020 and 2022 only. Matching civil hours worsened MAE every year. Paired 95% intervals for recent gains were −0.060 to +0.067 and −0.059 to +0.072 at seven and fourteen days. Neither variant reliably beat its corresponding week-old control. Intervals use 2,000 moving-block draws over 1,461 days, seed 42, paired across sites, conditional on fitted models. The settings were previously selected using 2022. This development analysis cannot serve as an independent confirmation. No 2023–2024 data entered the replay.

The 2022 local control reproduced the frozen validation forecasts exactly. Two runs reproduced identical compressed predictions. One negative forecast per variant was retained. Run `python src/korean_inputs.py` in the project environment. See [all scores](scores.csv), [intervals](intervals.csv) and [paired predictions](paired.csv.gz).
