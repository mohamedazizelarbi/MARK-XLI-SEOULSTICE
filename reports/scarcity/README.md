# When does Korean history help?

**In 2022 validation, pooling six years of Korean examples lowered Tunisian next-hour error for every one-month and three-month local training window we tried.** That advantage weakened at six months and reversed with a full local year. This extension was designed after seeing the Phase 08 results. It preserves the original experiment and uses no final test scores.

![Gain against local-only training by start month and duration](windows.png)

## Robustness to the choice of months

Each cell below summarises all contiguous windows of the stated length within 2021. Errors are medians across windows of the equal-city MAE in W/m². The validation sample is always the same 8,128 daylight site-hours. Windows overlap and these comparisons are dependent.

| Local history | Local only | Pool both countries | Pretrain in Korea | Equal country weights | Pooling beats local | Pretraining beats local |
|---|---:|---:|---:|---:|---:|---:|
| 1 month | 50.95 | 27.31 | 31.53 | 28.91 | 12/12 | 12/12 |
| 3 months | 33.49 | 26.97 | 28.46 | 27.86 | 10/10 | 10/10 |
| 6 months | 27.91 | 26.62 | 26.55 | 26.39 | 4/7 | 4/7 |
| 12 months | 25.05 | 25.94 | 24.85 | 25.02 | 0/1 | 1/1 |

The pooled model also beat smart persistence (33.67 W/m²) in all 22 short windows. Pretraining beat smart persistence in nine of twelve one-month windows and all ten three-month windows. Earlier windows leave a longer gap before validation, so these comparisons combine season and recency effects. Ongoing access to the latest three local hours is assumed even with limited historical training data.

## Fixed end of training

All four cases below end immediately before 1 January 2022 UTC. The last column is the paired seven-day bootstrap interval for local MAE minus **pretrained** MAE in W/m². Positive values favour pretraining. It does not apply to the pooling column.

| Local months | Local rows | Local only | Pooled | Pretrained | Equal weights | 95% interval for pretraining gain |
|---|---:|---:|---:|---:|---:|---:|
| Dec | 543 | 110.86 | 27.23 | 33.87 | 27.93 | 64.01 to 91.99 |
| Oct–Dec | 1,744 | 45.78 | 27.10 | 28.92 | 27.01 | 12.36 to 22.08 |
| Jul–Dec | 4,019 | 28.57 | 26.59 | 25.67 | 25.88 | 1.54 to 4.41 |
| Jan–Dec | 8,128 | 25.05 | 25.94 | 24.85 | 25.02 | −0.23 to 0.68 |

December alone was the hardest local-only case. Its model never forecast above 566 W/m², while both cities recorded values over 1,000 W/m² during 2022. Limited seasonal coverage is a plausible explanation. The December pooling improvement of 75.44% would overstate the typical benefit. In the October–December comparison the pooled advantage was 40.81%. The twelve-month pretraining improvement of 0.80% remains inconclusive with either block length.

## Interpretation and next decision

The positive result concerns limited local history under this setup. It cannot establish that Korea is uniquely useful, or separate extra sample volume from seasonal coverage. The first-pass full-year B and C predictions exactly reproduce Phase 08. Keep Phase 09 focused on the original protocol. For a separate confirmation, fix one short-history comparison before evaluating any unseen data, and include an older local source control. Do not report the best validation window as a final effect.

[Design and controls](design.md) · [All window and city scores](windows.csv) · [Paired forecasts for the four final windows](paired.csv) · [Both interval lengths](intervals.csv) · [Configuration and hashes](run.json)

Run `python src/scarcity.py` after Phase 08, followed by `python src/plot_scarcity.py` and `python -m pytest -q`. Both complete fits produced identical CSV hashes. All scores include the original predictions without clipping. Across overlapping runs, local-only models produced 33 negative predictions and equal-weight models produced 13. No pooled or pretrained estimates were negative. The block intervals describe variation in 2022 for fixed models and do not adjust for exploring multiple alternatives.
