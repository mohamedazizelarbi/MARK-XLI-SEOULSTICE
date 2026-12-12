# Seoulstice · Phase 05 training data exploration

**The Korean archive resembles Tunisia’s 2021 summer more closely than its winter on one measure of irradiance variability.** That comparison suggests where to look for transfer effects. No forecast has been trained or scored.

## What the examples can tell us

We compared the two Korean sites in 2015–2020 with the two Tunisian sites in 2021, the training windows used by run C. Divide each hourly GHI by an hourly clear-sky estimate, then take the absolute change in that ratio between consecutive hours. A change from 0.6 to 0.7 would equal 10 percentage points. This calculation reduces the effect of the Sun’s daily path. Clouds, aerosols, retrieval error and clear-sky modelling can all influence the residual variation.

| Season | Korean pairs | Tunisian pairs | Mean change, Korea | Mean change, Tunisia | 90th percentile, Korea | 90th percentile, Tunisia |
|---|---:|---:|---:|---:|---:|---:|
| Dec–Feb | 8,935 | 1,474 | 4.80 | 8.51 | 10.21 | 20.50 |
| Mar–May | 12,225 | 2,034 | 5.31 | 7.06 | 12.01 | 16.39 |
| Jun–Aug | 13,217 | 2,196 | 5.67 | 5.44 | 12.89 | 13.34 |
| Sep–Nov | 10,071 | 1,694 | 4.99 | 6.38 | 11.31 | 15.15 |

All changes are percentage points of the clear-sky fraction. Values are rounded. [Seasonal windows in both directions](windows.csv) use both hours inside each UTC window. The comparison pools hourly pairs descriptively. The protocol still gives each city equal weight for forecast evaluation. Scope is limited to four grid locations, and different years confound geographic comparisons.

### Two expectations to check after the model freeze

1. Tunisia’s C versus B daylight MAE gain will be larger in June–August than December–February. The added Korean sample covers similar summer changes but contains comparatively few large winter changes.
2. In Tunisian winter, D will have lower daylight MAE than C. The older Tunisian winter 90th percentile was 20.20 points, close to 20.50 in 2021. The Korean winter figure was 10.21. Older local history may be a better match for rapid changes.

These are exploratory expectations. Compare the planned seasonal results on the same test hours and report opposite or uncertain findings. They do not alter tuning or replace the primary all-season comparison.

## City profiles

![Local mean hourly solar profiles](profiles.png)

Both Korean sites have higher spring than summer midday peaks in the training averages. Both Tunisian sites peak in summer. [Hourly seasonal means](profiles.csv) include all hours with zeros, grouped by local hour and meteorological season. The plotted point is at the middle of each hour. DJF, MAM, JJA and SON denote the four three-month groups in the table.

![Distributions of daytime sunlight and changes](distributions.png)

The middle panel compares each daylight hour with the preceding hour, including a low-sun predecessor. The right panel uses consecutive hours with both geometric midpoints above 5° and both clear-sky estimates at least 20 W/m². [Statistics by site, country and season](statistics.csv) document the denominators. In 2015–2021, 113,896 daylight observations give 113,894 signed changes because two first observations lack predecessors. The stricter ratio comparison includes 103,666 pairs. These descriptive samples differ from model eligibility, which requires three earlier hours.

## Example days for the baseline study

![Twelve days chosen by their variability ranks](examples.png)

Within each city, rank full local days by mean absolute hourly change in the clear-sky fraction over qualifying pairs. Require 24 observed hours and at least six pairs. Select the nearest daily score to each linear 10th, 50th and 90th percentile, breaking ties by earliest date. The [candidate ledger](daily_scores.csv) contains all 10,224 complete days and eight partial boundary days. Only the latter were ineligible for selection. The [12 selected days](examples.csv) include Seoul’s 5 April 2018, which shows that consistently weak sunlight can yield a low variability score.

## Reproduction and boundaries

Run `python src/explore.py` in the project environment. The Parquet reader restricts input to 2015–2021 UTC before any calculations. All 245,472 training site-hours contribute to profiles. No validation or test dates inform these figures. For the exploratory ratio, pvlib 0.16.1 computes Ineichen GHI at twelve five-minute midpoints per hour with requested coordinates, sea-level altitude as a common modelling assumption, default atmospheric settings and built-in Linke turbidity climatology. The hourly average includes night zeros. Estimates stay separate from the NASA records. Solar normalisation and the day-selection rules are descriptive choices. The example days do not estimate forecasting skill.
