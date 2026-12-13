# Seoulstice · Can Korean history improve next-hour solar forecasts in Tunisia?

Mohamed Aziz El Arbi · ESEN · Phase 01 protocol v1 · 12 December 2026

**[2022 baseline scores](reports/baselines/README.md) are available. Transfer results remain pending.** This is a retrospective test of a simulated shortage of local training data. The primary question is whether adding 2015–2020 Korean examples to 2021 Tunisian examples lowers daylight mean absolute error (MAE) in Tunis and Tozeur. We expect lower error for C than B. Harm and inconclusive differences are equally reportable. Swapping countries is a separate secondary study.

**Amendment · 13 December 2026.** The [supplement](supplement.md) fixes the follow-up comparisons prompted by development results. The [2022 transfer scores](reports/comparison/README.md) are validation only. Final test results remain pending. The primary contrast and selection procedure are unchanged.

## Data and forecast clock

| Site | Latitude | Longitude | Civil display and calendar features |
|---|---:|---:|---|
| Tunis | 36.8065 | 10.1815 | Africa/Tunis |
| Tozeur | 33.9197 | 8.1335 | Africa/Tunis |
| Seoul | 37.5665 | 126.9780 | Asia/Seoul |
| Daegu | 35.8714 | 128.6014 | Asia/Seoul |

Use these fixed points for requests and solar geometry. The [POWER hourly API](https://power.larc.nasa.gov/docs/services/api/temporal/hourly/) offers hourly data from January 2001, covering the intended dates in principle. Request hourly point JSON, community RE, parameter ALLSKY_SFC_SW_DWN and explicit time-standard=UTC. The default local solar time differs from civil time. Keep original keys, headers, returned coordinates, versions and retrieval hashes. Check actual coverage separately.

[NASA’s SYN1deg methodology](https://power.larc.nasa.gov/docs/methodology/data/derived/syn1deg/) describes 1° × 1° CERES regional fluxes with temporal interpolation using geostationary information and validation against BSRN ground stations. Shared retrieval errors, interpolation and smoothing can affect apparent predictability across sites. The four points cannot establish national performance, ground-sensor accuracy or plant electricity output.

Pilot responses give hourly energy in Wh/m². Divide by 1 h to obtain numerically identical hourly mean global horizontal irradiance (GHI) in W/m². Verify units on every download. **Phase 02 timing decision, 12 December 2026.** Key h denotes [h,h+1 h) UTC. The [source documentation and pilot geometry check](reports/pilot/README.md) support this interpretation. Preserve raw keys and zeros, including partial daylight hours. Do not shift timestamps to match first light. SZA and TOA_SW_DWN from the pilot are timing diagnostics only. Recheck the convention if archive metadata or timing changes.

At a whole UTC hour u issue one forecast for the complete interval [u,u+1 h). Its mean is G(t+1), with **target timestamp u**, midpoint u+30 min and end u+1 h. G(t) covers [u−1 h,u), G(t−1) covers [u−2 h,u−1 h) and G(t−2) covers [u−3 h,u−2 h). Require every measured input interval to end at or before u. For example, at 2023-01-01 00:00 UTC the three inputs start at 21, 22 and 23 UTC on 31 December 2022. The target belongs to 2023 even though the latest input belongs to 2022.

Assume instantaneous availability of the just-completed hour for this simulation. Neither publication latency nor the availability of a contemporaneous unrevised archive is established. Historical product construction may use later information. A live claim requires an as-of data audit and a latency-aware replay.

## Runs and chronological boundaries

Pool both sites of each listed country for fitting. Score each target city separately. For the primary study local means Tunisia and overseas means South Korea. For the reverse study local means South Korea and overseas means Tunisia. All boundaries below are inclusive starts and exclusive ends at 00:00 UTC on 1 January, applied to **target starts**.

| Run | Training targets or rule | Purpose |
|---|---|---|
| A0 | G(t) | Ordinary persistence |
| A | G(t) × S(t+1) / S(t) when S(t) ≥ 20 W/m², otherwise G(t) | Smart persistence |
| B | Local [2021, 2022) | Short local history |
| C | Exactly B plus overseas [2015, 2021) | Added foreign examples |
| D | Local [2015, 2022) | Older local alternative |

Require all three observed training inputs inside the respective site’s allowed window. Thus B and the local component of C first admit 03:00 UTC on 1 January 2021 before daylight screening. D may cross internal year boundaries. Count those extra boundary rows. No overseas measurement is needed at inference.

- **Validation [2022, 2023)** uses local targets for model selection. This is an additional local validation year. Never refit on it.
- **Final test [2023, 2025)** uses local targets in each direction. Until both designs are locked, allow only schema, coverage, timestamp and quality checks. Keep test profiles, examples, performance and model selection off limits.
- Roll forward one hour at a time. At validation and test boundaries use the preceding three completed local observations, including prior validation or test hours once completed. Never update parameters on them. No labels may straddle the end of their split.

## Eligibility and information available at issue

1. Build a complete UTC hourly index independently per site before shifting. Preserve raw values. Reject conflicting duplicates pending investigation, collapse identical duplicates with an audit count. Map the documented fill (−999 in pilots), nulls, nonfinite values and absent keys to missing. Flag negatives and suspicious flat periods for investigation, retain true zeros and record any justified exclusions before scoring. Do not bridge gaps or impute.
2. Construct lags on all hours, including night. Require contiguous same-site history, finite predictors and a valid target for fitting or scoring. Restrict fitting and evaluation to target midpoint **geometric solar elevation strictly above 5°**. Use identical eligible site–target keys for A0 through D in each evaluation. A failed prediction stops comparison until fixed. Report scheduled, missing, excluded and eligible counts by site and year.
3. Use pvlib solar position and [Ineichen clear sky](https://pvlib-python.readthedocs.io/en/stable/user_guide/modeling_topics/clearsky.html) with fixed site inputs and climatological Linke turbidity. Average 12 equally spaced five-minute midpoint estimates per hour for S, including zeros at night. Record altitude source, atmospheric defaults and software version before scoring. The 20 W/m² fallback is a design choice to avoid unstable division.
4. B–D use only the three G values above, G(t)−G(t−1), their three-hour GHI mean, G(t)/S(t) when S(t) ≥ 20 (otherwise zero), the indicator S(t) < 20, target midpoint geometric elevation and sine/cosine pairs for local midpoint fractional hour / 24 and (day of year − 1) / days in that year, each multiplied by 2π before transformation. Geometry and calendar are knowable at issue. Exclude future observed weather, centered windows, site-crossing lags and target-derived inputs. Fit any learned transforms on that run’s training data alone.
5. Test future-value perturbations, site and year boundaries, gaps, low-sun behavior, train/validation ordering and one hand-calculated row before training.

## Model selection and freeze

Run ridge as a pipeline diagnostic. For inference use XGBoost squared-error regression with identical inputs, seed 42 and shared settings across B–D. Within each direction search depth {3,5}, learning rate {0.05,0.1} and trees {200,400}. Minimize the unweighted mean of the six 2022 site-by-run MAEs. Break exact ties by smaller depth, fewer trees, then lower rate. Keep windows fixed. Log versions, seed, configuration, revision, counts and validation scores. Before opening either test, freeze both configurations, feature code, thresholds, sample masks, exclusions, metrics and reverse rules. Date and justify amendments. Label any test-inspired changes exploratory.

C versus B estimates the effect of adding this particular archive, including extra volume. C versus D compares sources over matched years. If eligible added counts for 2015–2020 differ by more than 5% of the smaller total, also sample the smaller count within each year-month from each pool without replacement (seed 42), append to identical B rows and repeat using frozen settings. Report this sensitivity separately.

## Decision and uncertainty

Compute site MAE = mean(|prediction − GHI|) and RMSE = √mean((prediction − GHI)²) in W/m² over matched daylight hours. Average site MAEs with weights ½ each for the country score M. Report site RMSE and its equal-site average separately, with counts and scores for all five runs.

- **Primary** gain = M(B) − M(C) in Tunisia. Report 100 × gain / M(B) only for positive M(B).
- **Secondary** gains = M(D) − M(C) and M(A) − M(C). Positive always favors C. Repeat separately in the reverse direction. Keep A0 visible.
- For each direction draw 2,000 paired moving-block replicates with replacement (NumPy default_rng seed 42). Sample uniformly from all consecutive seven-UTC-day blocks fully inside the 731-day test calendar. Concatenate to at least 731 days, truncate to 731 and retain repeated days with multiplicity. Apply the same day sequence across sites and models, preserving eligible hours. Recompute site means, equal weights and differences per draw. Report 2.5th and 97.5th percentiles. Repeat with 14 days. An interval wholly above zero supports benefit, wholly below supports harm, and touching or crossing zero is inconclusive. Report sensitivity disagreements.
- Describe site, UTC year and season (DJF, MAM, JJA, SON) results. For each target site fix the linear 90th percentile of |G(t+1)−G(t)| on eligible B training rows in 2021. Group test changes at or above that threshold only after prediction. Treat subgroups as descriptive.

## Three studies checked against the published methods

| Paper and DOI | Sites and horizon | Benchmark and relevance | Limit on extrapolation |
|---|---|---|---|
| Crisosto et al. (2018), [One-Hour Prediction of the Global Solar Irradiance from All-Sky Images Using Artificial Neural Networks](https://doi.org/10.3390/en11112906), [methods and validation](https://www.mdpi.com/1996-1073/11/11/2906) | Leibniz Universität Hannover, Germany. One hour ahead at one-minute resolution. | Compares an image-based ANN to persistence using daily recurrence and a seven-day average. Distinguish this from A0. | One camera and pyranometer site with four selected validation days. Minute trajectories differ from our hourly mean. |
| Amaro e Silva et al. (2024), [Impact of Stationarizing Solar Inputs on Very-Short-Term Spatio-Temporal Global Horizontal Irradiance (GHI) Forecasting](https://doi.org/10.3390/en17143527), [§§2.1–2.3](https://www.mdpi.com/1996-1073/17/14/3527) | Oahu Solar Measurement Grid, Hawaii, USA. 17 sensors over about 1 km². 10 s and 5 min ahead. | Compares raw persistence with persistence of clearness and clear-sky indices, alongside spatial models. Motivates scoring A and A0 separately. | Very short leads and a dense local network cannot establish hourly performance across countries. |
| Cargan, Landa-Silva & Triguero (2024), [Local-global methods for generalised solar irradiance forecasting](https://doi.org/10.1007/s10489-024-05273-9), [§3.2 and experimental setup](https://link.springer.com/article/10.1007/s10489-024-05273-9) | 20 UK MIDAS locations mapped in Fig. 2. Six hourly forecast steps (1–6 h) after 12 history steps. | Local and pooled global models benchmark plant-holdout and nearest-neighbour variants. Motivates holding the learner fixed across training pools. | UK sites selected for low missingness and richer weather inputs limit inference about international transfer with GHI history alone. |

These studies motivate the controls. None settles the sign of the Seoulstice gain. The [baseline settings](reports/baselines/method.md) document Phase 06. Fitted ML settings, transfer scores, intervals and final conclusions remain pending.
