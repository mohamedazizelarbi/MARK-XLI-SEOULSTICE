# Selecting Korean training examples

Exploratory follow-up after Phase 10. Keep Phase 11 paused. No Korean targets after 2020. The primary comparison here is full pooling versus matched pooling on the previously evaluated Tunisian 2023–2024 sample. Report 2019–2022 rolling replays separately. No fresh test claim.

Use frozen B/C settings and training windows. For each evaluation year 2019–2022 use the preceding Tunisian year and Korean history from 2015 through two years before evaluation. For 2023–2024 keep the 2021 Tunisia and 2015–2020 Korea pools fixed. Give each local training example one nearest Korean neighbour without replacement in seeded random local order (42). Use Euclidean distance in previous-hour cloud amount, its signed hourly change, previous GHI / clear sky, weak-sun indicator and target solar elevation. Standardise by the local training mean and standard deviation. No target observations or test weather in matching. Cloud is only for training selection.

Compare local only, all Korean plus local, matched plus local, and five random subsets preserving the matched counts per Korean site, year and month (seeds 42–46). Average random scores, never predictions. Evaluate equal-city MAE and RMSE, spring separately, and paired 2,000-draw seven- and fourteen-day intervals on the full 731-day period. Positive gains favour matching. No tuning or percentage search.
