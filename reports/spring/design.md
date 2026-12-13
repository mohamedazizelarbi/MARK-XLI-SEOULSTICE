# Diagnostic plan

Reuse every saved forecast from the seasonal replay. Do not tune or fit. Assess spring MAE against full history, one local year and smart persistence. Estimate conditional uncertainty with 2,000 paired seven- and fourteen-day moving-block draws within each spring, keeping the cities together and giving each city and year equal weight.

Compare seasonal sunlight, cloud amount and absolute one-hour cloud change. Group hours by target cloud cover (<20%, 20–80%, >80%), absolute cloud movement (<10, 10–<30, ≥30 percentage points), direction, solar elevation (<20°, 20–<45°, ≥45°), local time and prior measured-to-clear-sky ratio (<0.5, 0.5–<0.85, ≥0.85, separate weak sun). Report how much each group contributes to average improvement, including losses. Use the joint distribution of cloud cover, movement and elevation to assess whether spring has a more favourable mix of conditions than other seasons. Decompose against the other three seasons pooled with equal seasonal weights, using their within-bin gains where available. Report support. These are descriptive bins, not decision rules.

Cloud data describe NASA POWER estimates, potentially sharing inputs with irradiance. Current cloud readings and realised changes are retrospective diagnostics only. No causal or operational claims and no test-year access.
