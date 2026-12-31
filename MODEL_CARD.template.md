# Model card: Nelson-Siegel factor forecasts of the Treasury yield curve

<!-- MODEL_CARD.md is generated from MODEL_CARD.template.md by tools/render.py. -->

Diebold and Li's (2006) model: each month's zero yields are fitted by least squares to the three Nelson-Siegel loadings
with lambda = {{targets.lambda.value}} fixed, and each of the three coefficients (level, slope, curvature) is forecast
h months ahead with an AR(1) estimated by direct h-step regression on data up to the forecast date.

## Intended use

Describing the yield curve with three interpretable numbers, and as a benchmark forecast of Treasury yields 1 to 12
months ahead, alongside the random walk.

## Out of scope

Pricing or trading: the Nelson-Siegel curve is not arbitrage-free, and its forecasts lost to a no-change forecast from
2001 to {{config.extension.oos_end}}. It is not an investment recommendation.

## Data

Liu and Wu (2021) monthly zero yields, 17 maturities from 3 to 120 months; 1985 to 2000 for the replication and to
{{config.extension.oos_end}} for the extension. Cross-checked against the Fed's GSW curve.

## Evaluation

All pass bars were fixed in config.yaml before any model was fitted. {{results.n_pass}} of {{results.n_claims}} claims hold.
In-sample, the curve fits with a mean residual RMSE of {{results.resid_rmse_mean:.3f}} points. Out of sample, 1994 to
2000 with the paper's window, the 12-month RMSE is {{results.prose.ratio12_t_min:.2f}} to {{results.prose.ratio12_t_max:.2f}}
times the random walk's; from 2001 it is {{results.prose.ext_ratio12_min:.2f}} to {{results.prose.ext_ratio12_max:.2f}} times.

## Limitations

The AR(1) factors revert to the sample average, so the forecasts are biased when yields drift away from it for years, as
they did after 2008. lambda is fixed, though fitting it changes the 12-month RMSE by at most
{{results.prose.lam_best_rmse_gap:.3f}}. The paper's own NS-AR row could not be reproduced exactly on this data.
