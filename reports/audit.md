# Phase 04 · Hourly data audit

**All 350,688 NASA POWER records are retained.** Of these, 162,709 meet the common daylight, target and three-hour history criteria before run-specific training windows. This is a sample count across the full archive, including validation and test. Forecast performance remains unknown.

[Yearly coverage](coverage.csv) · [Flagged observations](suspicious.csv) · [NASA rechecks](archive/rechecks.csv)

Run [the cleaner](../src/clean.py) after downloading the archive to generate `data/processed/hourly.parquet` and the full row-by-row exclusion ledger at `reports/exclusions.csv`. See the [reproduction instructions](../README.md#reproduce-the-study).

| Site | Source hours | Midpoint ≤5° | Additional incomplete history | Eligible | Flagged and kept |
|---|---:|---:|---:|---:|---:|
| Tunis | 87,672 | 47,131 | 0 | 40,541 | 4 |
| Tozeur | 87,672 | 46,883 | 0 | 40,789 | 0 |
| Seoul | 87,672 | 47,013 | 3 | 40,656 | 13 |
| Daegu | 87,672 | 46,946 | 3 | 40,723 | 0 |
| Total | 350,688 | 187,973 | 6 | 162,709 | 17 |

### What changed

The [cleaner](../src/clean.py) verifies the 40 original hashes, source units, fill code, dates, coordinates and unique hourly keys before reindexing by site. Repeated JSON keys stop the build for investigation. No duplicates, absent hours, nulls, −999 codes, negative or nonfinite GHI were found. All 168,473 reported zeros remain available. No values were interpolated, clipped or replaced.

The table keeps the raw UTC key, hour bounds, local start with offset and IANA zone, requested coordinates and returned point triple. The third returned coordinate is retained without using it to infer the grid centre. Dividing Wh/m² by one hour gives mean W/m² with unchanged numeric values. Solar angles use pvlib geometric elevation at the requested coordinates, altitude 0 m and the exact hour midpoint. Calculated fields are separate from source values.

### Review of all seven flagged stretches

These are project screening rules, independent of model performance. Flag both members of an equal positive pair and all members of any three consecutive positive readings with a range ≤1 W/m². Zero runs have separate checks for sunlight and NASA timing conflicts. No above-TOA reading, missing diagnostic, daytime zero above 5° or conflicting GHI, TOA and zenith daylight indicator was found.

| Site | UTC date and first hour | Consecutive GHI values (W/m²) | Review |
|---|---|---|---|
| Tunis | 2015-08-08 10:00 | 838.10, 838.10 | Equal pair |
| Tunis | 2016-11-10 09:00 | 335.95, 335.95 | Equal pair |
| Seoul | 2015-04-18 23:00 | 63.08, 63.08 | Equal pair across UTC midnight |
| Seoul | 2016-08-07 02:00 | 823.50, 823.12, 823.17 | Range 0.38 |
| Seoul | 2017-02-04 01:00 | 162.45, 162.57, 163.02 | Range 0.57 |
| Seoul | 2017-11-07 02:00 | 402.90, 402.90 | Equal pair |
| Seoul | 2021-12-24 03:00 | 174.05, 174.00, 173.15 | Range 0.90 |

Each stretch is short, bounded by different readings and consistent with the source solar diagnostics. Separate daily GHI-only requests reproduced all 192 values over the eight affected UTC dates. This confirms transcription and repeatability only. The exact physical cause remains unknown. Keep all 17 because these checks give no evidence of corruption. Neighbouring readings and flags are retrospective audit information and must never enter model inputs.

### Why targets were excluded

The ledger records one primary reason per affected key. Invalid targets would take priority, followed by low sun and then incomplete history. At the start of 2015, the first three hours at each site lack three completed observations. Six Tunisian hours already fail the daylight check. Six Korean hours pass daylight but lack history. No internal gap affected any target. Reindexing and testing the previous three slots per site prevents false neighbours.

The 187,979 common exclusions remain in the table. An additional six ledger entries apply **only to B and the local part of C in the reverse study**. Seoul and Daegu each have three daylight hours starting 1 January 2021 at 00:00–02:00 UTC that need 2020 inputs. They remain eligible in D. The equivalent Tunisian hours already fail the daylight rule. Annual coverage lists short-window counts for 2021 only. Run-specific years are defined in the [protocol](../protocol.md). Eligibility here is provisional until all engineered predictors are verified finite in later phases.

### Reproduction

Run the project Python on `src/collect.py`, `src/audit_archive.py`, `src/clean.py` and `src/recheck.py` in order. Add `--fetch` to the last command to retrieve missing daily rechecks. Then run `python -m pytest -q` in the project environment. The tests compare every source key and value, both clocks, historical boundaries, missing-hour behaviour and the exact sets of flagged and excluded keys.
