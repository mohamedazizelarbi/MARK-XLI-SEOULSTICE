# Phase 09 · Frozen models for both directions

**2022 validation only.** In Tunisia, pooling lowered MAE by 0.453 W/m² (1.89%) but increased RMSE by 0.462 W/m². It lowered MAE for four of the eight configurations. In South Korea, pooling increased MAE for all eight. Seven local years gave the lowest country MAE in both directions. The 2023–2024 evaluation remains pending.

| Target | Run | Training hours | Validation hours | MAE | RMSE |
|---|---|---:|---:|---:|---:|
| Tunisia | B · 2021 | 8,128 | 8,128 | 23.924 | 37.614 |
| Tunisia | C · add Korea | 56,956 | 8,128 | 23.472 | 38.076 |
| Tunisia | D · 2015–21 | 56,930 | 8,128 | 22.184 | 35.489 |
| South Korea | B · 2021 | 8,126 | 8,134 | 26.312 | 41.554 |
| South Korea | C · add Tunisia | 56,928 | 8,134 | 31.162 | 44.670 |
| South Korea | D · 2015–21 | 56,960 | 8,134 | 24.086 | 39.501 |

The unit is W/m². Each metric averages the two site metrics equally. B and the local part of C use one year for fitting plus an additional local year for selection. No 2022 examples entered training. No forecast was clipped. The [five negative predictions](negative_predictions.csv) occurred on two site-hours and remain in the scores.

## Selection record

The [protocol](../../protocol.md) minimises the mean of six site-by-run MAEs within each direction. All eight candidates per direction used the same training windows and features. Neither the transfer gain nor a subgroup determined selection. Both directions independently selected depth 5, 400 trees, rate 0.05 and seed 42. The mean objectives were 23.1933 and 27.1865 respectively. The original depth 3, 200-tree, rate 0.05 forecasts reproduced Phase 08 exactly.

Rapid-change cutoffs in W/m² are the linear 90th percentiles on 2021 B training samples. Tunis 187.474, Tozeur 203.312, Seoul 180.320 and Daegu 180.535. Apply them only in retrospective subgroup analysis. The overseas and older local source counts differ by about 0.053%, below the 5% sensitivity trigger.

## Reproduction and handoff

[Code revision](https://github.com/mohamedazizelarbi/Seoulstice/commit/110f5e1847128c730f09d13822140ff632ab98ee) · [Machine-readable lock](lock.json) · [Grid](grid.csv) · [Scores](scores.csv) · [Paired forecasts](validation.csv) · [Training and validation counts](../features/counts.csv)

Run `python src/freeze.py` on a clean copy of the frozen methods with the original development inputs to reproduce selection. The six UBJ models are generated under `data/processed/phase09`. Each was reloaded and checked against its saved forecasts. The lock records the source revision, versions, checksums, training and validation keys by digest, archived coverage and exclusion ledger hashes, thresholds and model settings. The grid has empty cells for sites outside the target country. These are inapplicable.

Use the recorded settings for final evaluation. Keep the [supplementary comparisons](../../supplement.md) at their own fixed settings. Do not select again, refit on validation or replace a failed check with regenerated reference hashes. A fresh NASA download can differ from the archived snapshot. Review any mismatch before proceeding.
