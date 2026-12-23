# Does solar forecasting benefit from shared data in Tunisia and South Korea?

Mohamed Aziz El Arbi   /   ESEN   /   Working paper 3   /   24 December 2026

## Abstract

We tested whether six years of Korean solar irradiance observations improve next-hour forecasts when only one year of Tunisian training data is available. Across 16,272 eligible site-hours in Tunis and Tozeur in 2023–2024, pooling reduced equal-city mean absolute error (MAE) from 24.056 to 23.569 W/m². The 2.03% improvement appeared in both cities and years. Its 95% interval excluded zero with seven-day resampling blocks and included zero with fourteen-day blocks. Seven local years gave the lowest MAE, 22.215 W/m².

In the reverse test, adding Tunisian history raised Korean MAE from 26.895 to 30.753 W/m² across 16,285 site-hours. Both block lengths supported an increase in error. Seven local years performed best in each direction. A separate hybrid improved spring forecasts in Tunisia, while exploratory ensembles benefited more from older local observations than from Korean examples.

## 1   Why cross a national boundary?

A site can have a reliable stream of recent observations and little historical depth. A forecasting team then faces two choices. It can fit a local model to a narrow sample of conditions or borrow training examples from elsewhere. Where older local observations exist, they supply a third comparison that helps interpret any improvement.

Research on local and global irradiance models has compared pooling strategies across UK sites [1]. Short-horizon studies have examined how removing the daily solar cycle affects forecasts [2]. We combine a cross-country comparison with a physical benchmark that accounts for the changing position of the sun. We also examine whether recent Korean readings themselves offer useful information at forecast time.

> We fixed both directions before testing [5]. Sections 5 and 6 report exploratory follow-ups in Tunisia. Section 7 reports the prespecified Korean test [7].

---

# Forecast design and primary results

## 2   Observations and models

NASA POWER supplied regional estimates for Tunis, Tozeur, Seoul and Daegu [3]. Each UTC timestamp starts a one-hour interval. We divided hourly energy by one hour to obtain mean global horizontal irradiance (GHI). A forecast issued at the hour predicts the next complete hour. The latest input covers the hour just ended. Each city uses its own clock and solar geometry. We assume immediate availability of completed observations.

We required three contiguous preceding observations and target midpoint solar elevation above 5°. Of 35,088 scheduled Tunisian site-hours, 18,816 fell below or at the threshold. All scheduled readings were present. The remaining 8,110 Tunis and 8,162 Tozeur targets were common to every model. We retained negative predictions. Ordinary persistence repeats the last value. Smart persistence scales it by the change in clear-sky GHI, falling back to ordinary persistence when previous clear sky is below 20 W/m².

XGBoost [4] received three local GHI lags, their mean, the most recent change, a clear-sky ratio and low-sun indicator, solar elevation and four cyclical calendar features. Eight configurations varied depth (3 or 5), learning rate (0.05 or 0.10) and tree count (200 or 400). The lowest mean MAE across two cities and three training pools in 2022 selected depth 5, rate 0.05 and 400 trees. No validation observations entered fitting.

## 3   Forecast errors on held-out Tunisian hours

Table 1. MAE and root mean squared error (RMSE) in W/m². Compute each metric within a city, then average the two cities equally. All displayed values are rounded after scoring.

| Training pool or benchmark | Tunis MAE | Tozeur MAE | Mean MAE | Mean RMSE |
|---|---:|---:|---:|---:|
| Ordinary persistence | 113.067 | 128.045 | 120.556 | 134.750 |
| Smart persistence | 35.649 | 30.485 | 33.067 | 51.518 |
| B · Tunisia 2021 | 28.609 | 19.504 | 24.056 | 38.945 |
| C · B plus Korea 2015–20 | 28.213 | 18.926 | 23.569 | 38.933 |
| D · Tunisia 2015–21 | 27.184 | 17.246 | 22.215 | 37.153 |

The primary gain, MAE(B) minus MAE(C), was 0.430 in 2023 and 0.544 in 2024. On 1,498 rapid changes, identified after forecasting by the city's 2021 90th percentile of absolute hourly changes, C lost 3.969 W/m² to B. It gained 0.945 on the other 14,774 hours. The annual RMSE difference was small. Pooling increased Tunis RMSE and reduced Tozeur RMSE.

---

# Seasonal transfer and limited history

## 4   Prespecified supplementary comparisons

A separate experiment used depth 3, rate 0.05 and 200 trees throughout. Pretraining retained 25 Korean trees and added 175 local trees. The hybrid instead trained those 175 trees on both countries with 20% total Korean weight. On the full test, MAE was 25.214 for one local year, 24.811 for pretraining, 24.583 for the hybrid and 24.351 for seven local years. The hybrid overtook pretraining, reversing their 2022 order.

The seasonal hypothesis came from six historical springs. Each replay used the previous local year and Korean data from 2015 through two years before the target year. The control used all prior local years from 2015. The two reserved years instead used identical, fixed training windows ending before 2022. Calendar seasons use local target midpoint months.

Figure 1. Local control MAE minus hybrid MAE in W/m². Positive values favour the hybrid. The first six columns describe development. The last two are the held-out years.

| Season | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Winter | −1.11 | −1.05 | −0.96 | −0.88 | −1.05 | −1.30 | −0.30 | −0.54 |
| Spring | +0.92 | +0.43 | +0.74 | +0.86 | +1.04 | +0.67 | +0.95 | +0.22 |
| Summer | −0.67 | +0.07 | −0.65 | −0.52 | −0.44 | −0.88 | −0.49 | −0.52 |
| Autumn | −0.15 | −0.71 | −0.41 | −0.81 | −0.55 | −0.53 | −0.94 | −0.44 |

The spring gain was 0.945 in 2023 and 0.221 in 2024. Across 4,436 spring hours, MAE fell from 31.790 to 31.207. Tunis in 2024 was the one loss among four test city-springs. Combined spring RMSE rose from 48.270 to 48.461. The primary 400-tree local model D achieved a lower spring MAE of 28.991.

## 4.1   Cloud conditions and scarcity

After forecasting, we examined NASA cloud estimates. On 732 spring hours with cover above 80% and hourly changes below ten percentage points, the hybrid reduced mean overprediction from 25.788 to 20.589 W/m². Its MAE was 43.420, against 46.767 for the local control and 44.185 for smart persistence. These hours contributed 0.554 of the 0.583 net spring gain. For cloud changes of at least 30 points, hybrid MAE was 0.423 worse. The groups describe associations within a shared satellite product.

With local training restricted to October–December 2021, MAE fell from 44.452 to 26.415 when the hybrid gave each country half the continuation weight. Replacing Korea with older Tunisian data lowered it further to 24.298. The 40.58% Korean improvement concerns a particular quarter. Its seasonal coverage limits extrapolation to other three-month windows.

---

# Which observations help?

## 5   Exploratory follow-ups

The following experiments were designed after the Tunisian test results were known [6]. They examine the role of timing, similarity and sample size. Reusing 2023–2024 cannot supply fresh confirmation, even when a particular selection rule uses only earlier years.

## 5.1   Timing and weather matching

In a separate replay on 32,530 Tunisian site-hours from 2019 through 2022, we added two recent Korean GHI readings to the local predictors. MAE shifted from 25.643 to 25.639 W/m². Its seven-day interval for improvement spanned −0.060 to +0.067. Matching the civil hour eight hours earlier raised error to 25.809. Neither approach reliably beat a week-old control. The eight-hour offset gives access to earlier daylight but supplied little predictive information here.

We then selected a distinct Korean neighbour for each of 8,128 Tunisian training rows. Distance used standardised prior cloud amount, its change, prior clear-sky ratio, a low-sun flag and target solar elevation. On 2023–2024, MAE reached 24.022, compared with 23.569 for all Korean history. Five random samples preserving the matched site, year and month counts averaged 23.349. Matching also lost to pooling in each development year.

## 5.2   How much Korean history?

We compared eleven mixtures. For each partial sample we varied the sampling seed while holding the learner fixed. A four-year replay using six seeds chose 4,064 Korean rows per 8,128 local rows. We used twelve fresh seeds on the previously scored years.

Table 2. Selected mixtures. The middle error column averages individual MAEs. The last column scores the mean forecast. Both use W/m². The full pool is a single deterministic model.

| Korean share | Korean rows | Mean MAE | Ensemble MAE |
| --- | ---: | ---: | ---: |
| 20.0% | 2,032 | 23.462 | 22.795 |
| 33.3% | 4,064 | 23.321 | 22.675 |
| 42.9% | 6,096 | 23.295 | 22.634 |
| 50.0% | 8,128 | 23.297 | 22.669 |
| 55.6% | 10,160 | 23.329 | 22.735 |
| 66.7% | 16,256 | 23.405 | 22.905 |
| 85.7% | 48,828 | 23.569 | — |

The selected share improved on the original five-sample mean by 0.028 W/m², with a seven-day interval of −0.080 to +0.137. The fresh 50% samples also beat the selected share on average. The smallest observed mean at 42.9% and its 22.634 ensemble score prompted the next experiment. The evidence does not distinguish an exact optimum.

---

# Comparing ensembles on equal terms

## 6   Does the archive help beyond averaging models?

Averaging predictions can improve accuracy on its own. We therefore built three ensembles of twelve models each, keeping the tree settings from Table 1. Every member saw all 8,128 eligible 2021 Tunisian rows plus 6,096 draws with replacement. The only difference between arms was the source of the additional draws. Each seed from 300 to 311 selected the same random quantiles within corresponding monthly groups.

Each ensemble processed 170,688 training rows including repetitions and fitted 4,800 trees. This fixes the nominal training budget. Unique examples varied by design. One-year members contained 8,128 distinct rows. The mixed and older-local members averaged 13,837 and 13,836. Forecasts were averaged before scoring.

Table 3. Equal-budget results in W/m² on the reused 2023–2024 sample. The first column names the source of the extra observations. The seven-year arm samples older history.

| Extra training source | 2023 MAE | 2024 MAE | Both MAE | Both RMSE |
| --- | ---: | ---: | ---: | ---: |
| Tunisia 2021 | 23.910 | 23.601 | 23.756 | 38.803 |
| Korea 2015–20 | 22.735 | 22.466 | 22.601 | 38.058 |
| Tunisia 2015–20 | 22.462 | 22.288 | 22.375 | 37.207 |

The mixed ensemble improved on the one-year control by 1.155 W/m² (4.86%). Every mixed member beat its paired one-year counterpart. Eleven of twelve members using older Tunisian data beat the corresponding mixed members. The mixed ensemble's advantage over the previous 22.634 score was only 0.034. Both interval estimates include zero.

Figure 2. MAE differences in W/m². Positive values favour the second model. Intervals use paired seven-day and fourteen-day resampling blocks. The first row is the primary test.

| First minus second | Gain | 7-day 95% interval | 14-day 95% interval |
| --- | ---: | ---: | ---: |
| Local B − pooled C | +0.487 | +0.033 to +0.933 | −0.083 to +1.056 |
| Spring local − hybrid | +0.583 | +0.041 to +1.267 | +0.039 to +1.381 |
| One year − mixed | +1.155 | +0.793 to +1.552 | +0.732 to +1.612 |
| Seven years − mixed | −0.226 | −0.430 to −0.034 | −0.468 to −0.009 |
| Earlier mixed − new mixed | +0.034 | −0.011 to +0.087 | −0.016 to +0.087 |

Spring showed the largest mixed gain over one local year, from 31.852 to 29.614. The sampled seven-year ensemble scored 29.375. Winter was the only season when the mixed ensemble beat that control. The different tree budgets and training procedures limit direct comparisons with the spring result in Section 4.

> When a longer local archive was available, the single model fitted to all 56,930 local examples still gave the lowest overall MAE of 22.215 W/m².

---

# Does Tunisian history help Seoul and Daegu?

## 7   Reverse test on the 2023–2024 Korean records

We reversed the training pools and used the saved Korean models without further tuning [7]. The 2022 selection procedure independently chose the same settings as in Tunisia. All 35,088 scheduled site-hours were present. The solar elevation rule excluded 18,803, leaving 8,136 hours in Seoul and 8,149 in Daegu. We scored two negative forecasts as issued, one each from C and D.

Table 4. Forecast errors in W/m². The last two columns give equal weight to the cities.

| Training pool or benchmark | Seoul MAE | Daegu MAE | Mean MAE | Mean RMSE |
|---|---:|---:|---:|---:|
| Ordinary persistence | 98.104 | 101.840 | 99.972 | 115.725 |
| Smart persistence | 30.837 | 30.907 | 30.872 | 46.698 |
| B · Korea 2021 | 26.743 | 27.046 | 26.895 | 42.581 |
| C · B plus Tunisia 2015–20 | 31.026 | 30.480 | 30.753 | 44.733 |
| D · Korea 2015–21 | 24.402 | 24.632 | 24.517 | 40.221 |

Pooling raised MAE by 3.859 W/m² (14.35%). Both cities lost accuracy in both years. The 95% interval for the increase was 2.977 to 4.710 with seven-day blocks and 2.641 to 5.030 with fourteen-day blocks. C beat smart persistence by only 0.119 W/m² and both intervals for that comparison included zero.

## 7.1   When did pooling hurt most?

Table 5. Equal-city MAE in W/m². Seasonal and rapid-change comparisons are descriptive. The rapid-change threshold uses each city's 2021 distribution as in Section 3.

| Sample | Site-hours | B · One year | C · Pooled | D · Seven years |
|---|---:|---:|---:|---:|
| 2023 | 8,134 | 27.309 | 31.417 | 24.915 |
| 2024 | 8,151 | 26.481 | 30.091 | 24.120 |
| Winter | 3,347 | 18.420 | 27.491 | 16.117 |
| Spring | 4,443 | 30.634 | 34.685 | 27.831 |
| Summer | 4,774 | 32.212 | 32.382 | 29.617 |
| Autumn | 3,721 | 23.225 | 26.899 | 21.566 |
| Rapid change | 1,579 | 35.544 | 40.778 | 34.281 |
| Other hours | 14,706 | 25.994 | 29.709 | 23.499 |

Winter accounted for the largest increase in MAE. C underpredicted by 17.721 W/m² on average in winter and overpredicted by 7.718 in summer. Summer MAE fell by 0.017 in Seoul but rose by 0.356 in Daegu. These differences do not establish a weather mechanism.

---

# Interpretation and reproducibility

## 8   How strong is the evidence?

The prespecified Tunisian gain was 0.487 W/m². The seven-day interval favoured pooling. The fourteen-day sensitivity check included a small loss. A one-year local training constraint also required a separate local year for validation. The direction of the validation gain varied across the eight settings, with four favouring pooling. These findings warrant caution when applying the result to another site or learner.

For each block length, 2,000 paired replicates sampled consecutive UTC days with replacement, sharing draws across cities and models. Blocks were concatenated and truncated to 731 days. Spring draws stayed within each 92-day spring. The 2.5th and 97.5th percentiles describe temporal variation conditional on fitted forecasts. They omit selection uncertainty, and secondary intervals have no multiplicity adjustment.

NASA POWER estimates describe regional conditions. Common retrieval errors, temporal smoothing and revisions may affect transfer. The results do not establish station accuracy, electricity revenue or live data availability. The local resampling arm isolates the benefit of adding this archive over repeating familiar examples. It cannot attribute that benefit uniquely to Korean weather.

## 9   Conclusion

Pooling reduced error by 2.03% in Tunisia and increased it by 14.35% in South Korea. The Korean loss held under both uncertainty checks. The Tunisian gain was less certain. We evaluated the directions separately and did not formally test the difference between them.

Seven local years gave the lowest annual MAE in both settings. Where local history is short, teams should test an overseas archive against a local model before adopting it. Four grid cells cannot establish a countrywide effect.

## References and reproducibility

[1] Cargan, T. R., Landa-Silva, D. & Triguero, I. (2024). Local-global methods for generalised solar irradiance forecasting. Applied Intelligence. https://doi.org/10.1007/s10489-024-05273-9

[2] Amaro e Silva, R. et al. (2024). Impact of stationarizing solar inputs on very-short-term spatio-temporal global horizontal irradiance forecasting. Energies, 17, 3527. https://doi.org/10.3390/en17143527

[3] NASA Langley Research Center. POWER Project, hourly regional radiation and cloud data. https://power.larc.nasa.gov/docs/methodology/data/derived/syn1deg/

[4] Chen, T. & Guestrin, C. (2016). XGBoost: A Scalable Tree Boosting System. https://arxiv.org/abs/1603.02754

[5] El Arbi, M. A. (2026). Seoulstice. Protocol, code and paired validation results. https://github.com/mohamedazizelarbi/Seoulstice/tree/5ec4bbe3dbf0ba60c3c2a21973f1ceeb5903d8cd

[6] El Arbi, M. A. (2026). Seoulstice. Forecasts, diagnostics and follow-up analyses. https://github.com/mohamedazizelarbi/Seoulstice/tree/f9adacfcbd33ee2fadf76e1faa03936f2b8d9dcf

[7] El Arbi, M. A. (2026). Seoulstice. Frozen Korean evaluation and forecasts. https://github.com/mohamedazizelarbi/Seoulstice/tree/7b52550d51292ea0867899023269c4477495a239

> Working paper. No peer review has been completed. AI assistance was used for code, analysis and drafting. Data credit goes to the NASA Langley Research Center POWER Project.
