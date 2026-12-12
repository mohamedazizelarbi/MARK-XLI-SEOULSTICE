# Phase 07 · Forecast inputs and leakage audit

The [feature builder](../../src/features.py) produced 130,152 distinct daylight site-hours for 2015–2022. All 16,262 validation keys match the [baseline forecasts](../baselines/validation.csv). No 2023–2024 targets are loaded by this pipeline. Forecast models remain unfitted.

| Target | B · 2021 local | C · B plus overseas history | D · longer local history | 2022 validation per run |
|---|---:|---:|---:|---:|
| Tunisia | 8,128 | 56,956 | 56,930 | 8,128 |
| South Korea | 8,126 | 56,928 | 56,960 | 8,134 |

[Counts and UTC boundaries by site and year](counts.csv) include repeated validation keys across runs. Do not sum across models. The six hours at the start of 2021 in Seoul and Daegu require 2020 inputs. D admits them and the local portions of B and C exclude them. The corresponding Tunisian hours are below the daylight threshold. The additional 2015–2020 pools have 48,828 Korean and 48,802 Tunisian observations. The difference is about 0.053% of the smaller pool, below the protocol’s 5% sensitivity trigger.

## Worked example · Tunis, 1 January 2022

Issue at 10:00 UTC for 10:00–11:00 UTC. The previous three completed NASA POWER hours started at 09:00, 08:00 and 07:00 UTC. Values below use W/m² unless stated otherwise.

| Input | Calculation or value |
|---|---|
| Latest, previous and oldest GHI | 365.12, 253.68, 114.78 |
| Latest change | 365.12 − 253.68 = 111.44 |
| Trailing mean | 733.58 / 3 = 244.526667 |
| Clear-sky fraction and low-sun indicator | 365.12 / 370.060597 ≈ 0.986649 and 0 |
| Target midpoint geometric solar elevation | 28.925040° |
| Local hour sine and cosine | 11:30 local, angle 2π × 11.5 / 24, giving 0.130526 and −0.991445 |
| Local day sine and cosine | First day, angle 0, giving 0 and 1 |

The label, 419.60 W/m², is only available after the target hour. It is excluded from the 12 inputs. The [baseline settings](../baselines/method.md) define the clear-sky estimate. Below 20 W/m² the input fraction is zero and the low-sun indicator is one.

## Audit and use

The [tests](../../tests/test_features.py) compare each target and its three lags to the original NASA records, check file hashes and verify the worked row. They perturb current and later observations, remove an hour, enforce separate site histories, check the 20 W/m² boundary and exercise a leap-year rollover. All six training combinations end before validation begins. Earlier completed observations can enter later validation forecasts.

Run `python src/features.py` after the baseline scripts, then `python -m pytest -q`. The local unscaled table is `data/processed/features.parquet`. Use `model_inputs` with a target country and run to obtain aligned predictors and labels. Optional standardisation fits only that run’s training rows. There is no imputation. Site and timestamp are keys, never features. Observed future weather and retrospective flags are excluded.

These checks cover computational leakage in this retrospective design. They cannot verify operational publication delays or rule out revisions in NASA's historical product.
