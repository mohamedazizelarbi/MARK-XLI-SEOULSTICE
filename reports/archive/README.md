# Seoulstice · Phase 03 NASA POWER archive

Retrieved 12 December 2026 UTC. All 40 annual files passed structural validation and a second offline replay. The exact NASA URLs, timestamps, returned point coordinates, API headers, row counts and SHA-256 hashes are in the [manifest](manifest.json).

| Site | Scheduled UTC hours | Present GHI | Valid GHI | Missing or invalid |
|---|---:|---:|---:|---:|
| Tunis | 87,672 | 87,672 | 87,672 | 0 |
| Tozeur | 87,672 | 87,672 | 87,672 | 0 |
| Seoul | 87,672 | 87,672 | 87,672 | 0 |
| Daegu | 87,672 | 87,672 | 87,672 | 0 |
| **Total** | **350,688** | **350,688** | **350,688** | **0** |

Each site covers 2015–2024, including 2016, 2020 and 2024 as leap years. The total counts site-hours. The four locations share 87,672 distinct UTC hour starts. [Annual counts](coverage.csv) · [Missing and invalid entries](issues.csv) · [Timing checks](timing.csv) · [Timing flags](flags.csv). Both exception files have headers only.

[POWER hourly API](https://power.larc.nasa.gov/docs/services/api/temporal/hourly/) v2.10.5, RE, UTC, JSON, source [SYN1DEG](https://power.larc.nasa.gov/docs/methodology/data/derived/syn1deg/). No separate data edition was returned. Each file was checked for requested dates, point coordinates, units, fill code, duplicate keys, absent or unexpected hours, nulls, nonfinite and negative values. All three fields were complete. Original bytes and valid zeros remain unchanged. GHI is hourly ALLSKY_SFC_SW_DWN in Wh/m². Divide by one hour for mean W/m².

All 2,976 pilot GHI keys and values matched the annual responses exactly. Across all 40 site-years, hour starts yielded the lowest mean absolute cosine difference, using pvlib geometric elevation at twelve five-minute midpoints per candidate interval and comparing with the cosine of NASA SZA. Positive GHI coincided with positive TOA_SW_DWN and SZA below 90°. No zero GHI occurred at a midpoint elevation above 5°. SZA and TOA are quality checks only. No test-period forecast analysis was performed.

Completeness does not establish sensor accuracy or forecast eligibility. These are NASA gridded estimates. Hashes protect against changes since retrieval. Ground validation and publication latency remain outside this audit.

## Reproduction

From the project root, the first command fetches only missing files, one site-year at a time. Skip it to stay offline. Existing files with changed hashes require review. Keep the manifest with the cache and preserve it separately before any future refresh. The audit and tests also use the Phase 02 pilot files.

```powershell
.\.venv\Scripts\python.exe src/collect.py --fetch
.\.venv\Scripts\python.exe src/collect.py
.\.venv\Scripts\python.exe src/audit_archive.py
.\.venv\Scripts\python.exe -m pytest -q
```
