# Project A · Can Korean data improve solar forecasts in Tunisia?

**Mohamed Aziz El Arbi · ESEN · Business Information Systems**  
Independent machine learning study for a GKS graduate application  
**Status** — Phases 01–08 complete. [Archive](reports/archive/README.md) · [Audit](reports/audit.md) · [Training data exploration](reports/exploration/README.md). [2022 benchmarks](reports/baselines/README.md). [Feature audit](reports/features/README.md). [First validation comparison](reports/comparison/README.md). Tuning and final evaluation remain pending.

## Research question

With only 2021 available for local training, does adding six years of South Korean observations reduce next-hour solar forecast error in Tunis and Tozeur? How does the gain compare with adding six years of older Tunisian observations?

The short local history is a simulated constraint. The full archive lets us test how useful overseas data would be while a local archive grows. The reciprocal experiment asks the same question for Seoul and Daegu.

**Outcome** — Mean global horizontal irradiance (GHI) in W/m² over the next complete hour. This retrospective study assumes the latest completed hourly value is available. Actual publication delays must be checked before any live application. The data describe regional sunlight. Estimating electricity output at a plant would require separate validation with plant records.

## Five-week schedule and model settings

Budget about 35 hours, with extra time for API or data issues. Use **Standard speed** throughout. Astra means GPT-6.3 Astra and Sol means GPT-6.2 Sol. These settings are recommendations. Use the closest available reasoning level in your picker. For a single-model workflow, use Astra Medium for all routine phases and retain the High reviews.

| Week | Phase | Model | Reasoning | Hours | Output |
|---|---|---|---|---:|---|
| 1 | 01 · Research design | Astra | High | 2 | Protocol and references |
| 1 | 02 · Environment and pilot | Astra | Medium | 3 | Four pilot downloads and plots |
| 1 | 03 · Full collection | Sol | Medium | 2 | Raw archive and manifest |
| 2 | 04 · Cleaning and coverage | Sol | Medium | 3 | Validated hourly table |
| 2 | 05 · Exploration | Astra | Medium | 2 | Development-period figures |
| 2 | 06 · Solar baselines | Astra | High | 2 | Benchmark predictions |
| 3 | 07 · Features and leakage audit | Astra | High | 3 | Tested feature pipeline |
| 3 | 08 · Model comparison | Astra | High | 3 | Training runs A–D |
| 3 | 09 · Tuning and freeze | Astra | Medium | 1 | Locked experiment settings |
| 4 | 10 · Final evaluation | Astra | High | 4 | Paired errors and uncertainty |
| 4 | 11 · Reverse study and interpretation | Astra | High | 3 | Reciprocal results and limitations |
| 5 | 12 · Charts and optional Power BI | Sol | Medium | 2 | Main figure and results table |
| 5 | 13 · Reproducibility | Sol | Medium | 2 | GitHub-ready repository |
| 5 | 14 · Research brief and interview | Astra | High | 2 | Two-page brief and short talk |
| 5 | 15 · Independent review | Astra | High | 1 | Audit and corrections |

**Usage strategy** — Reserve High for decisions that can invalidate the study. Minimal is sufficient for cosmetic edits. Use a higher setting for a difficult unresolved review if available. Run downloads, training and resampling locally. Give the assistant summary tables and specific errors. A remaining quota percentage cannot reliably predict how many phases will fit.

## Week 1 · Establish feasibility

### 01 · Write the protocol

- [x] Read the NASA sources below. Find three to five relevant studies on hourly irradiance forecasting, smart persistence and cross-site learning. Record each paper’s DOI, locations, horizon, benchmark and main limitation. Verify each citation against the paper.
- [x] Write the primary comparison C versus B and the secondary comparisons C versus D and C versus A before training. The working hypothesis is lower error for C. Improvement, harm and uncertain effects are all reportable.
- [x] Define 2022 as validation and 2023–2024 as the final test in both directions. Use target timestamps in UTC to assign splits. Restrict test inspection to structural quality checks until the protocol is frozen.

**Done when** a reader can identify the forecast horizon, target, sites, decision metric and held-out years in `protocol.md`.

### 02 · Prepare the environment and pilot

Use a local Python 3.11 environment, Git and a notebook editor. A CPU is sufficient for the proposed first pass. Run these commands in PowerShell from a new project directory.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install requests pandas numpy pyarrow matplotlib pvlib scikit-learn xgboost jupyterlab pytest tzdata pillow
.\.venv\Scripts\python.exe -m pip freeze | Set-Content -Encoding ascii requirements.txt
```

For the existing installation use `.\.venv\Scripts\python.exe` directly. See the [pilot instructions](reports/pilot/README.md) for the offline replay and optional pilot-only retrieval.

Use these proposed city reference points and keep the coordinates fixed. Record the actual returned grid information where available.

| Site | Latitude | Longitude | Local display zone |
|---|---:|---:|---|
| Tunis | 36.8065 | 10.1815 | Africa/Tunis |
| Tozeur | 33.9197 | 8.1335 | Africa/Tunis |
| Seoul | 37.5665 | 126.9780 | Asia/Seoul |
| Daegu | 35.8714 | 128.6014 | Asia/Seoul |

- [x] Request January and July 2021 for Tunis and Seoul. Use the NASA POWER hourly point endpoint, community RE, parameter ALLSKY_SFC_SW_DWN, UTC and JSON. [Example Tunis January request](https://power.larc.nasa.gov/api/temporal/hourly/point?parameters=ALLSKY_SFC_SW_DWN&community=RE&longitude=10.1815&latitude=36.8065&start=20210101&end=20210131&format=JSON&time-standard=UTC).
- [x] Read the response metadata and documentation. Confirm the units, missing-value marker and whether timestamps label interval starts or ends. Record the conversion to hourly mean W/m². For a one-hour interval, Wh/m² divided by one hour gives the same numerical value in W/m².
- [x] Plot three consecutive days in local time for each sample alongside solar elevation. Resolve any consistent sunrise or sunset offset before proceeding. [Plots and timing decision](reports/pilot/README.md).

**Done when** all four requests can be repeated, each 31-day sample is reconciled against 744 expected hours, and the time alignment is documented.

### 03 · Build the full archive

- [x] Fetch one site-year per request for 2015–2024. Cache the 40 responses under `data/raw/<site>/<year>.json`. Retry transient errors with backoff, respect service limits and record failed requests.
- [x] Save query parameters, retrieval date, data version if supplied, checksum and row count in a manifest. Validate responses before marking downloads complete. Resume interrupted runs from the manifest.
- [x] Check against **87,672 scheduled hours per location and 350,688 total**. These are calendar counts. Report the actual valid counts separately.

**Done when** all 40 site-years have a recorded status and rerunning the collector reuses valid files.

## Week 2 · Understand the data and set a fair benchmark

### 04 · Clean and audit

- [x] Create one row per site and UTC hour. Retain source timestamp, interval start and end, local display time, coordinates, raw value, GHI and quality flags.
- [x] Replace documented fill codes with missing values. Check duplicate keys, gaps, negative values and suspicious flat stretches. Preserve true zeros. Investigate anomalies before excluding them.
- [x] Reindex each site to an hourly calendar before creating lags. Exclude examples missing required predictors or labels. Avoid filling gaps with future values.
- [x] Save `data/processed/hourly.parquet` and `reports/coverage.csv`. Include expected, present, missing, duplicate and eligible counts by site and year.

**Done when** keys are unique, exclusions reconcile with raw counts and gaps cannot create false one-hour pairs.

### 05 · Explore the development period

- [x] Plot typical daily profiles by site and season, daylight GHI distributions and hour-to-hour changes. Use training data for exploratory decisions.
- [x] Compare the distribution of cloud-related variability between countries after accounting for solar position. Identify where transfer might help or fail.
- [x] Pick example days using a documented rule, such as low, median and high variability. Write two expectations that can be checked later.

**Done when** every chart has a site, time period, unit and a one-sentence interpretation.

### 06 · Implement persistence and smart persistence

Let G(t) be average GHI in the latest completed hour and S(t) the corresponding clear-sky estimate. Use pvlib with a documented clear-sky model such as Ineichen. Compute solar geometry at short intervals within each hour and average the estimates.

- [x] Ordinary persistence predicts G(t).
- [x] Smart persistence predicts G(t) × S(t+1) / S(t). When S(t) is below 20 W/m², use ordinary persistence to avoid unstable division. Record this threshold as a design choice.
- [x] Define the primary daylight sample by target-hour midpoint solar elevation above 5°. Keep all hours when building lags. Apply the same daylight and missing-data filters to every evaluated model.
- [x] Plot both baselines against observed GHI on the example days. Check sunrise, sunset and partly cloudy conditions.

**Done when** the predictions are finite, the code uses only known solar geometry for the future hour, and both baselines have 2022 validation scores.

## Week 3 · Run the controlled ML experiment

### 07 · Create features and audit leakage

- [x] For each site use G(t), G(t−1), G(t−2), the latest change, a trailing three-hour mean, clear-sky fraction with a low-sun flag, target solar elevation and cyclical local hour and day of year.
- [x] Set the label to G(t+1). Require a contiguous hourly history. Never shift between sites. Exclude future observed weather, centered rolling windows and target-derived features.
- [x] Fit any learned scaling or imputation only on the training set for that run. Restrict the short-history runs to their permitted feature history as well as labels.
- [x] Test that changing future GHI leaves current predictors unchanged. Test site boundaries, year boundaries, missing hours and the low-sun fallback. Check that each training label precedes validation.

**Done when** automated checks pass and one hand-worked forecast row agrees with the pipeline.

### 08 · Train the comparison models

Pool the two target-country locations within each run. Evaluate each target site separately. Adding Korean data means pooling historical training examples. No simultaneous Korean measurement is needed at forecast time.

| Run | Training observations for the Tunisia study | Purpose |
|---|---|---|
| A0 | Ordinary persistence | Simple reference |
| A | Smart persistence | Main physical benchmark |
| B | Tunis and Tozeur, 2021 | One local training year |
| C | B plus Seoul and Daegu, 2015–2020 | Added overseas history |
| D | Tunis and Tozeur, 2015–2021 | Comparable duration of local history |

- [x] Start with ridge regression to catch pipeline mistakes. Train an XGBoost regressor for B, C and D using identical features, loss and seed. Record sample counts by site and year.
- [x] Treat B versus C as the effect of adding the selected Korean archive under this design. Compare C with D to contextualize the source of extra observations. If counts differ materially, repeat with equal-size added samples stratified by month.
- [x] Keep a run log with data version, configuration, code revision, seed, sample sizes and validation scores.

**Done when** all runs can predict on exactly the same eligible validation hours at both target sites.

### 09 · Tune once and freeze

Try a small shared grid, for example maximum depth 3 or 5, learning rate 0.05 or 0.1 and 200 or 400 trees. Select one shared configuration using mean 2022 site MAE across B–D. Use the same procedure for the reverse experiment. Keep the original training windows fixed.

- [x] Freeze the features, thresholds, configurations, exclusions, metrics and reverse-study rules before opening either test set.
- [x] Save the selected settings and the code revision. Document that 2022 supplies local validation data in addition to the single local training year.

[Phase 09 selection and freeze record](reports/freeze/README.md) · 13 December 2026. Both directions are locked. The [supplementary plan](supplement.md) is separate from the original selection.

**Done when** the final evaluation can run without further model selection.

## Week 4 · Measure what changed

### 10 · Evaluate on 2023–2024

- [x] Export one row per site and target timestamp with observed GHI, predictions, model IDs and quality flags. Verify identical test keys across runs.
- [x] Compute daylight MAE in W/m² by site. Average the two site MAEs with equal weights for the primary country result. Include RMSE to expose large misses.
- [x] Calculate **transfer gain = MAE(B) − MAE(C)**. Positive values favor adding Korean data. Divide by MAE(B) and multiply by 100 for relative improvement when the denominator is positive. Also compare C with A and D.
- [x] Resample matching seven-day blocks of test timestamps with replacement, keeping all models and sites together. Repeat 2,000 times with a fixed seed. Report the 2.5th and 97.5th percentiles of the paired MAE difference. Check sensitivity to 14-day blocks.
- [x] Break down errors by year, season and site. For rapid changes, use the training-period 90th percentile of absolute hourly changes at each target site, derived from the shared local training year. Use the realized change only to group errors after prediction.

**Done when** the results table includes sample sizes, baseline scores, transfer gain and uncertainty. Label a gain whose interval crosses zero as inconclusive.

[Phase 10 results and verification](reports/phase10/README.md)

### 11 · Reverse the experiment and interpret

Repeat B–D with South Korea as the target and Tunisia as the additional source. Use the frozen protocol. Report the reverse comparison separately.

| Observed pattern | Defensible interpretation |
|---|---|
| C improves on B and A | Overseas history helped beyond the local model and physical benchmark in this test. |
| C improves on B while A wins | Added data improved ML, and smart persistence remained the strongest forecast. |
| D outperforms C | Older local training data was more useful under the tested conditions. |
| C consistently performs worse than B | Investigate negative transfer and differences in weather variability. |
| Results differ by city or direction | Report site-specific findings and limit generalization. |

**Done when** the conclusion includes the size of the effect, uncertainty, strongest baseline and a plausible limitation. Four grid cells cannot establish a countrywide effect. A common satellite product may also introduce shared estimation errors.

**[Phase 11 complete](reports/phase11/README.md)** - Adding Tunisian history increased Korean MAE by 3.859 W/m² (14.35%). Both uncertainty checks support harm.

## Week 5 · Prepare the GKS portfolio

### 12 · Communicate the result

- [ ] Make one chart showing MAE for A, B, C and D at each location. Use a common scale and label lower error as better.
- [ ] Add a paired gain chart with uncertainty intervals and a daily example of a large forecast miss. Publish the underlying summary CSV.
- [ ] If time permits, build a Power BI page with site, model, season and year filters. Keep the primary result visible without interaction.

**Done when** a reader can tell in 30 seconds whether overseas data helped and by how much.

### 13 · Make the repository reproducible

- [ ] Include `README.md`, `protocol.md`, `requirements.txt`, site and experiment settings, scripts under `src/`, checks under `tests/`, and figures and metrics under `reports/`.
- [ ] Document commands for download, preprocessing, training, evaluation and chart generation. Keep raw caches, environments and credentials out of Git. Cite NASA and follow its data-use guidance.
- [ ] Reproduce the summary from a clean environment. Verify that the saved metrics match the figures and brief.

**Done when** a second reader could regenerate the main table using the README.

### 14 · Write the research brief and prepare the interview

- [ ] Page 1 covers the question, why the two countries are relevant, data provenance, simulated short history, model comparison and chronological split.
- [ ] Page 2 presents the main figure, effect size, uncertainty, a failure case and limitations. Propose independent ground-sensor validation as the next study.
- [ ] Rehearse a two-minute explanation in English. Spend 20 seconds on the problem, 40 on the controlled comparison, 40 on the results and 20 on limitations and future work.
- [ ] Prepare answers to “Why Korea?”, “How did you prevent leakage?”, “Did ML beat smart persistence?” and “What would change with actual plant data?”

**Done when** you can explain each feature, the benchmark and the results without reading a script.

### 15 · Conduct a final review

- [ ] Ask a fresh session to trace a single forecast from raw timestamp to prediction, inspect leakage risks, verify metric arithmetic and challenge the strongest conclusion.
- [ ] Fix implementation errors and document any reruns. Label changes inspired by test results as exploratory. Reserve a new untouched period for future confirmation.
- [ ] Verify that every number in the brief comes from saved output and that the repository contains no fabricated results or private information.

**Complete when** the code, summary table, figures and spoken explanation agree. A scientifically useful negative finding is a valid outcome.

## Session handoff

At the end of each work session update `PROJECT_STATUS.md` with the completed phase, files changed, commands run, actual checks and results, unresolved issues, frozen decisions and next task. Use this starter prompt for Phase 01.

> Read Project_A_Solar_Forecasting.md. Work on Phase 01 only. Verify the NASA documentation and locate relevant research papers. Write protocol.md with the exact prediction cutoff, time splits, comparison runs, evaluation metrics and unresolved assumptions. Keep all measured results pending. Update PROJECT_STATUS.md with what you checked and what Phase 02 needs.

## Primary technical references

- [NASA POWER hourly API](https://power.larc.nasa.gov/docs/services/api/temporal/hourly/) — query format, parameters and time settings.
- [NASA POWER solar methodology and validation](https://power.larc.nasa.gov/docs/methodology/data/derived/syn1deg/) — grid resolution, satellite processing and comparison with ground observations.
- [pvlib clear-sky modeling](https://pvlib-python.readthedocs.io/en/stable/user_guide/modeling_topics/clearsky.html) — implementation reference for the physical baseline.
- [XGBoost Python documentation](https://xgboost.readthedocs.io/en/stable/python/) — model configuration and training.
