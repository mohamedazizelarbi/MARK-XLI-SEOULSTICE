# Seoulstice

**Can South Korean data improve next-hour solar forecasts in Tunisia?**

This study asks whether six years of Korean irradiance history help a model trained on just one year of Tunisian data. The comparison also tests whether older local observations would help more. A second experiment swaps the countries.

**Progress** · [2022 validation benchmarks](reports/baselines/README.md) are complete. Smart persistence reduced daylight mean absolute error relative to ordinary persistence by 72.33% in Tunisia and 70.19% in South Korea. The [feature and leakage audit](reports/features/README.md) is complete. In the [first 2022 model comparison](reports/comparison/README.md), adding Korean history increased Tunisian MAE by 3.58%. Tuning and final testing remain pending.

![Mean hourly irradiance by season for Tunis, Tozeur, Seoul and Daegu](reports/exploration/profiles.png)

## Study design

| Component | Definition |
|---|---|
| Target | Mean global horizontal irradiance in W/m² over the next complete hour |
| Sites | Tunis and Tozeur in Tunisia, Seoul and Daegu in South Korea |
| Training | Local 2021 alone, with overseas 2015–2020, or with local 2015–2020 |
| Validation and test | 2022 for selection, 2023–2024 reserved for final evaluation |
| Primary measure | Reduction in daylight mean absolute error with both target cities weighted equally |

The [protocol](protocol.md) specifies the forecast clock, information available at issue time, comparisons and uncertainty analysis. The [roadmap](Project_A_Solar_Forecasting.md) tracks implementation.

## Data and checks

The [NASA POWER hourly service](https://power.larc.nasa.gov/docs/services/api/temporal/hourly/) supplied 350,688 site-hours across 40 annual files. All expected hours were present. Of these, 162,709 meet the common daylight and history rules before run-specific restrictions. Separate daily downloads reproduced all 17 readings flagged for review. The study retains them.

- [Pilot and timestamp verification](reports/pilot/README.md)
- [Archive and source records](reports/archive/README.md)
- [Cleaning decisions and exclusions](reports/audit.md)
- [Training-period figures and hypotheses](reports/exploration/README.md)

The data come from the NASA Langley Research Center POWER Project through the NASA Earth Science Division Applied Sciences Program. [CERES SYN1deg](https://power.larc.nasa.gov/docs/methodology/data/derived/syn1deg/) provides regional estimates. Local ground measurements would be needed to assess site-level accuracy. The study assumes the latest completed hour is available at forecast time.

## Reproduce the study

Use Python 3.11. The following PowerShell commands run from the repository root. The retrieval steps with `--fetch` require internet access. They download missing NASA responses and reuse local files. Run on a fresh checkout to keep the published reports available for comparison through Git.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python src/verify_clock.py --fetch
python src/pilot.py
python src/collect.py --fetch
python src/collect.py
python src/audit_archive.py
python src/clean.py
python src/recheck.py --fetch
python src/explore.py
python src/example_cloud.py --fetch
python src/baselines.py
python src/features.py
python src/train.py
python src/validation_margins.py
python -m pytest -q
```

On macOS or Linux, create the environment with `python3.11 -m venv .venv` and activate it with `source .venv/bin/activate`. The dependency set was tested on Windows.

Raw responses, the processed hourly table and the large exclusion ledger are generated locally. The published [manifest](reports/archive/manifest.json) records retrieval dates, query parameters and checksums for the original snapshot. A fresh request can change metadata, response hashes or source values. Review differences before comparing results. The tests expect the downloaded files and generated outputs.
