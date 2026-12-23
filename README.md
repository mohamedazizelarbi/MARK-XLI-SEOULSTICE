# Seoulstice

**Can South Korean data improve next-hour solar forecasts in Tunisia?**

[Read the seven-page working paper (PDF)](output/pdf/Seoulstice.pdf) · [Editable manuscript](output/pdf/Seoulstice.md) · [Study protocol](protocol.md)

This study asks whether six years of Korean irradiance history help a model trained on just one year of Tunisian data. The comparison also tests whether older local observations would help more. A second experiment swaps the countries.

**Phase 10 complete.** On [2023–2024 Tunisian test data](reports/phase10/README.md), adding Korean training history reduced MAE by 2.03%. The seven-day interval supports a benefit and the fourteen-day check is inconclusive. Seven local years performed best. The supplementary hybrid improved spring MAE against its matched local control in both years.

**Phase 11 complete.** In the [reverse study](reports/phase11/README.md), adding Tunisian history increased Korean MAE by 14.35% across Seoul and Daegu. Both block lengths support harm. Seven Korean years performed best.

The [four-page Phase 10 report (PDF)](output/pdf/Seoulstice-Phase10.pdf) summarises the test results, seasonal comparisons and uncertainty intervals.

Both directions have [frozen settings and validation scores](reports/freeze/README.md). Adding Korean history increased Tunisian MAE by 3.58% in the [first comparison](reports/comparison/README.md) and reduced it by 1.89% at the selected settings on 2022 validation data.

The [2022 benchmarks](reports/baselines/README.md) and [feature and leakage audit](reports/features/README.md) document the common validation hours.

![Mean hourly irradiance by season for Tunis, Tozeur, Seoul and Daegu](reports/exploration/profiles.png)

## Study design

| Component | Definition |
|---|---|
| Target | Mean global horizontal irradiance in W/m² over the next complete hour |
| Sites | Tunis and Tozeur in Tunisia, Seoul and Daegu in South Korea |
| Training | Local 2021 alone, with overseas 2015–2020, or with local 2015–2020 |
| Validation and test | 2022 for selection, 2023–2024 for final evaluation |
| Primary measure | Reduction in daylight mean absolute error with both target cities weighted equally |

The [protocol](protocol.md) specifies the forecast clock, information available at issue time, comparisons and uncertainty analysis. The [roadmap](Project_A_Solar_Forecasting.md) tracks implementation.

## Exploratory transfer analyses

The [dated supplementary plan](supplement.md) separates the follow-up questions from the original comparison. The studies below preceded final testing.

- [Limited local history](reports/scarcity/README.md) and a [fixed three-year source replay](reports/scarcity/historical_replay.csv) examine the effect of shorter training windows.
- [Controlled pretraining](reports/controlled/README.md) reached 24.58 W/m² on 2022 validation with 25 Korean and 175 Tunisian trees. Its lead over the previous 100/100 split was inconclusive.
- [Seasonal replay](reports/seasonal_transfer/README.md) found lower hybrid MAE than expanding local history in all six springs, with three wins on RMSE.
- [Cloud diagnostics](reports/spring/README.md) locate most of the net spring advantage in steady heavy cloud. Smart persistence slightly outperformed the hybrid in that subgroup.

## Follow-up experiments

The following studies were designed after the primary results were known. The analyses that reuse 2023–2024 are exploratory.

- [Weather matching](reports/matching/README.md) selected Korean examples resembling local training conditions. Matched examples lost to pooling the full archive in all six replay years.
- [Training proportions](reports/proportion/README.md) compared eleven source mixtures. Moderate Korean shares performed well, with no clear optimum.
- [Equal-budget ensembles](reports/ensembles/README.md) compared twelve models per approach. Adding Korean observations lowered MAE from 23.756 to 22.601 W/m² versus resampling a single Tunisian year. Using older Tunisian observations instead yielded 22.375 W/m².

### Korean readings at forecast time

A separate [2019–2022 replay](reports/korean_inputs/README.md) tested whether recent Korean irradiance readings could improve the next forecast in Tunisia. The latest Korean readings reduced MAE by just 0.004 W/m², with both uncertainty intervals spanning zero. Matching local clock hours increased MAE in all four years. This follow-up used development data only.

## Data and checks

The [NASA POWER hourly service](https://power.larc.nasa.gov/docs/services/api/temporal/hourly/) supplied 350,688 site-hours across 40 annual files. All expected hours were present. Of these, 162,709 meet the common daylight and history rules before run-specific restrictions. Separate daily downloads reproduced all 17 readings flagged for review. The study retains them.

- [Pilot and timestamp verification](reports/pilot/README.md)
- [Archive and source records](reports/archive/README.md)
- [Cleaning decisions and exclusions](reports/audit.md)
- [Training-period figures and hypotheses](reports/exploration/README.md)

The data come from the NASA Langley Research Center POWER Project through the NASA Earth Science Division Applied Sciences Program. [CERES SYN1deg](https://power.larc.nasa.gov/docs/methodology/data/derived/syn1deg/) provides regional estimates. Local ground measurements would be needed to assess site-level accuracy. The study assumes the latest completed hour is available at forecast time.

## Reproduce the study

Use Python 3.11. The following PowerShell commands reproduce development through Phase 09 at [revision 5ec4bbe](https://github.com/mohamedazizelarbi/Seoulstice/tree/5ec4bbe3dbf0ba60c3c2a21973f1ceeb5903d8cd). Use a separate checkout for development reproduction. The retrieval steps with `--fetch` require internet access. They download missing NASA responses and reuse local files.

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
python src/scarcity.py
python src/plot_scarcity.py
python src/historical_replay.py
python src/controlled.py
python src/evaluate_controlled.py
python src/seasonal_transfer.py
python src/spring_cloud.py --fetch
python src/spring.py
python src/freeze.py
python -m pytest -q
```

For [Phase 10 replay](reports/phase10/README.md#audit-and-reproduction), preserve the original lock and source snapshot. Use the Phase 10 scripts with matching local artefacts. Do not regenerate the lock on the evaluation branch. Replay the Korean evaluation with `python src/phase11.py`.

After reproducing Phase 10, run the follow-up scripts in order from the repository root.

```powershell
python src/korean_inputs.py
python src/match_cloud.py --fetch
python src/match_hours.py
python src/score_matches.py
python src/proportion.py select
python src/proportion.py evaluate
python src/proportion_stats.py
python src/ensembles.py
python src/ensemble_stats.py
python -m pytest -q
```

To typeset the manuscript, use Python with ReportLab installed and run `python output/pdf/render.py`. The renderer uses Georgia, Calibri and Calibri Bold from the Windows fonts directory by default. Its optional first argument specifies a different folder containing those font files.

On macOS or Linux, create the environment with `python3.11 -m venv .venv` and activate it with `source .venv/bin/activate`. The dependency set was tested on Windows.

Raw responses, the processed hourly table and the large exclusion ledger are generated locally. The published [manifest](reports/archive/manifest.json) records retrieval dates, query parameters and checksums for the original snapshot. A fresh request can change metadata, response hashes or source values. Review differences before comparing results. The tests expect the downloaded files and generated outputs.
