# Pilot timing audit · 12 December 2026

**Decision · use the UTC hour beginning at each POWER key.** Retain the reported zeros. Apply no clock shift or synthetic sunrise correction. The four 2021 pilots pass the Phase 02 timing check.

## Phase 02 · Independent solar geometry check

The [NASA CERES SYN1deg Edition 4A quality summary, p. 18](https://ceres.larc.nasa.gov/documents/DQ_summaries/CERES_SYN1deg_Ed4A_DQS_V1.pdf#page=18) defines the first hour as 00:00–01:00 GMT and describes integrating the solar zenith cosine for shortwave radiation. [POWER’s solar methodology](https://power.larc.nasa.gov/docs/methodology/data/derived/syn1deg/) identifies the 1° source and hourly zenith angles. [POWER’s API guide](https://power.larc.nasa.gov/docs/services/api/temporal/hourly/) says UTC preserves the archive time dimension. The JSON header lacks explicit bounds. The following direct test connects the integer keys to those source intervals.

We requested the same four months again with GHI, top-of-atmosphere shortwave energy (TOA_SW_DWN) and solar zenith angle (SZA). Every one of the 2,976 GHI values matched its original key and value exactly. Both extra fields are diagnostics only. They come from the same product and cannot independently validate physical irradiance.

For each key, [verify_clock.py](../../src/verify_clock.py) independently calculates pvlib SPA geometric elevation at the requested coordinates, altitude 0 m, at 60 one-minute midpoints per candidate hour. Compare mean max(0, sin(elevation)) with cos(POWER SZA) in degrees. Count a fully dark hour when all 60 elevations are nonpositive. Each candidate uses the same 2,976 keys.

| Key represents | Mean absolute cosine difference (unitless) | Positive GHI in fully dark intervals |
|---|---:|---:|
| Start | 0.00190 | 0 |
| Centre | 0.03077 | 38 |
| End | 0.06174 | 90 |

Start labels give the smallest difference in each sample, including when restricted to POWER SZA below 90°. Across all hours, GHI > 0, TOA > 0 and SZA < 90° agree exactly. The small remaining geometric differences can reflect the regional grid and calculation methods.

**What happened at sunrise and sunset?** Using local days 2–31, pvlib reproduced the earlier 196/240 matches. All 44 unmatched transition hours have GHI = 0, TOA = 0 and SZA = 90° in POWER. The independent calculation places a short daylight segment in each of those hours.

| Transition | Unmatched hours | Geometric daylight minutes in those hours |
|---|---:|---:|
| Seoul January sunrise | 30 | 8–19 |
| Seoul July sunrise | 2 | 20–21 |
| Tunis January sunset | 12 | 10–20 |

All 44 have a geometric midpoint below 0°. They fail the pre-existing >5° target rule and remain available as real lag inputs. No pilot zero occurs above that 5° midpoint threshold. The discrepancy is in how POWER represents partial daylight at the grid scale. The precise internal cutoff is unknown. No empirical cutoff is imposed. This evidence supports a timing decision for these pilots only. Recheck metadata and timing consistency as the archive expands and flag deviations for review.

[Eight requests and SHA-256 hashes](pilot_sources.csv) · [Per-sample comparisons](clock_scores.csv) · [All 240 local transitions](clock_edges.csv)

### Reproduce from the project root

Use Python 3.11 and the pinned [requirements](../../requirements.txt). The first command downloads only missing pilot responses. Omit `--fetch` for a strictly offline replay. Save a copy of the manifest before refreshing inputs to compare hashes. A change to metadata or GHI requires review.

```powershell
.\.venv\Scripts\python.exe src/verify_clock.py --fetch
.\.venv\Scripts\python.exe src/pilot.py
.\.venv\Scripts\python.exe -m pytest -q
```

## Phase 01 · Original NOAA approximation and plots

[Reproduction script](../../src/pilot.py) · [Exact requests, SHA-256 and sensitivity counts](alignment.csv) · [Daily boundaries in local minutes after midnight](edges.csv)

Run `python src/pilot.py` from the project root with Pillow installed. Add `--fetch` to download missing pilot files only. The four cached JSON files in data/pilot are local. Checks reject duplicate JSON keys, calendar differences, fill values, negatives and nonfinite values. All four UTC months matched every expected timestamp, with 744 valid each and zero missing, duplicate or filled hours. Zeros were retained. Headers agree on SYN1DEG, POWER Hourly API v2.10.5, UTC, −999 and Wh/m² (divide by one hour for mean W/m²). Messages were empty. Returned point triples were [10.181, 36.806, 54.49] and [126.978, 37.566, 73.25] in longitude, latitude, third-coordinate order. No explicit grid cell ID was provided. Do not infer grid centers from these point coordinates.

## Which hour contains the daylight transition?

For each full local day (2–31, excluding partial days at UTC month boundaries), compute geometric elevation at one-minute intervals using [NOAA’s approximate equations](https://gml.noaa.gov/grad/solcalc/solareqns.PDF) at the requested coordinates. For a key h compare [h,h+60 min), [h−30 min,h+30 min) and [h−60 min,h). Count when the first and last minutes above 0° fall inside the first and last positive GHI intervals respectively. Counts below are sunrise / sunset matches out of 30 each. The final column uses interval midpoints weighted by GHI minus the midpoint of the daylight minutes, then takes the median across days.

| Local three-day plot | Start | Center | End | Start convention median difference |
|---|---:|---:|---:|---:|
| [Tunis January](Tunis-202101.png) | 30 / 18 | 3 / 11 | 0 / 0 | −0.2 min |
| [Tunis July](Tunis-202107.png) | 30 / 30 | 30 / 9 | 0 / 0 | +1.1 min |
| [Seoul January](Seoul-202101.png) | 0 / 30 | 30 / 13 | 30 / 0 | +2.0 min |
| [Seoul July](Seoul-202107.png) | 28 / 30 | 19 / 0 | 2 / 0 | +2.1 min |
| **All 120 days** | **88 / 108** | **82 / 33** | **32 / 0** | **+1.4 min** |

![GHI and elevation on local days 10–12](overview.png)

January in Seoul consistently starts positive at 08:00, 8–17 minutes after the first geometric daylight minute. In Tunis in January, 12 last positive intervals finish before the final daylight minute by up to 18 minutes. Seoul in July has two late starts. Positive gap columns indicate uncovered daylight. A partial hour may have little or no reported energy. Gridding, cloud cover, low-sun processing and solar approximation are possible contributors. The cause remains unverified. Raising the GHI threshold to >1 W/m² or using −0.833° for apparent sunrise and sunset preserves the start-label lead. Daily asymmetry from clouds can move the weighted center. Center and end conventions move its median earlier by 30 and 60 minutes.

The NOAA calculation above is retained for comparison. Use the Phase 02 pvlib audit for the decision and updated minute ranges.
