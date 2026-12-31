# Model card: Nelson-Siegel factor forecasts of the Treasury yield curve

<!-- MODEL_CARD.md is generated from MODEL_CARD.template.md by tools/render.py. -->

Diebold and Li's (2006) model: each month's zero yields are fitted by least squares to the three Nelson-Siegel loadings
with lambda = 0.0609 fixed, and each of the three coefficients (level, slope, curvature) is forecast
h months ahead with an AR(1) estimated by direct h-step regression on data up to the forecast date.

## Intended use

Describing the yield curve with three interpretable numbers, and as a benchmark forecast of Treasury yields 1 to 12
months ahead, alongside the random walk.

## Out of scope

Pricing or trading: the Nelson-Siegel curve is not arbitrage-free, and its forecasts lost to a no-change forecast from
2001 to 2025-12. It is not an investment recommendation.

## Data

Liu and Wu (2021) monthly zero yields, 17 maturities from 3 to 120 months; 1985 to 2000 for the replication and to
2025-12 for the extension. Cross-checked against the Fed's GSW curve.

## Evaluation

All pass bars were fixed in config.yaml before any model was fitted. 10 of 15 claims hold.
In-sample, the curve fits with a mean residual RMSE of 0.045 points. Out of sample, 1994 to
2000 with the paper's window, the 12-month RMSE is 0.72 to 1.13
times the random walk's; from 2001 it is 1.15 to 1.28 times.

## Limitations

The AR(1) factors revert to the sample average, so the forecasts are biased when yields drift away from it for years, as
they did after 2008. lambda is fixed, though fitting it changes the 12-month RMSE by at most
0.006. The paper's own NS-AR row could not be reproduced exactly on this data.
