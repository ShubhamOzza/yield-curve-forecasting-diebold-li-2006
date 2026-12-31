# Can three numbers forecast the Treasury yield curve? A replication of Diebold and Li (2006)

<!-- README.md is generated from README.template.md by tools/render.py. Edit the template, not README.md. -->

A replication of Diebold and Li (2006), "Forecasting the term structure of government bond yields" (Journal of
Econometrics 130(2), 337-364), done as an independent project for my portfolio. The idea came from an Instagram post
of quant project ideas (yield curve modelling with Nelson-Siegel factors); no code was taken from it.

Diebold and Li fit the Nelson-Siegel curve to each month's Treasury zero yields with lambda fixed, read the three
coefficients as level, slope and curvature, forecast each with an AR(1), and rebuild the curve from the forecasts. On
1985 to 2000 data they find these forecasts tie the random walk a month ahead and beat it, and ten other
models, a year ahead. I rebuilt Tables 1 to 7 on Liu and Wu's public zero yields (from the same CRSP quotes as
the paper's Fama-Bliss data) and ran the same test on the 25 years after the paper.

Start with the notebook: [`notebooks/Diebold_Li_Replication.ipynb`](notebooks/Diebold_Li_Replication.ipynb). Every number
here and there is read from `reports/results.json`; the tests fail if either document falls out of date.

## Results in one table

10 of 15 pre-registered claims hold, scored on the registered forecast window. The
last column re-scores the forecasting claims on the paper's window, found after the first run.

| Claim | Registered | Paper's window (post hoc) |
|---|---|---|
| Table 1 means and SDs within 0.10 at all 17 maturities | pass | same |
| Table 1 rho(1) within 0.02 at all 17 maturities | pass | same |
| lambda = 0.0609 puts the curvature peak at 30 months | fail | same |
| Slope and curvature loading identities (pp.341-342) within 0.01 | pass | same |
| Each factor correlates with its empirical proxy at abs(r) >= 0.95, paper's sign | pass | same |
| Factor means within 0.25 of Table 3 | pass | same |
| Factor rho(1) within 0.03 of Table 3 | pass | same |
| ADF at 5%: beta 1 and beta 2 do not reject a unit root, beta 3 does | pass | same |
| Mean residual RMSE across maturities at most 0.10 | pass | same |
| h = 1: NS-AR RMSE within 5% of the random walk at all five maturities | pass | pass |
| h = 12: NS-AR beats the random walk at all five maturities | fail | fail |
| h = 12: NS-AR has the lowest RMSE of the twelve models at all five maturities | fail | fail |
| h = 12: NS-VAR worse than NS-AR at all five maturities | pass | pass |
| h = 12: DM against the random walk significant at 10% at 3 or more maturities | fail | fail |
| 2001-2025, h = 12: NS-AR beats the random walk at 3 or more maturities | fail | fail |

## Table 3: the factors against the paper (p.351)

| Factor | Source | Mean | SD | Min | Max | rho(1) | rho(12) | rho(30) | ADF |
|---|---|---|---|---|---|---|---|---|---|
| beta 1 | paper | 7.579 | 1.524 | 4.427 | 12.088 | 0.957 | 0.511 | 0.454 | -2.410 |
| beta 1 | mine | 7.641 | 1.510 | 4.524 | 12.168 | 0.957 | 0.509 | 0.461 | -2.145 |
| beta 2 | paper | -2.098 | 1.608 | -5.616 | 0.919 | 0.969 | 0.452 | -0.082 | -1.205 |
| beta 2 | mine | -2.107 | 1.607 | -5.605 | 0.919 | 0.970 | 0.452 | -0.081 | -1.371 |
| beta 3 | paper | -0.162 | 1.687 | -5.249 | 4.234 | 0.901 | 0.353 | -0.006 | -3.516 |
| beta 3 | mine | -0.339 | 1.639 | -5.506 | 4.230 | 0.895 | 0.308 | -0.046 | -3.679 |

## Table 6: 12-month-ahead RMSE, mine (paper), paper's window

| Model | 3m | 1y | 3y | 5y | 10y |
|---|---|---|---|---|---|
| Nelson-Siegel, AR(1) factors | 0.852 (0.739) | 0.843 (0.841) | 1.011 (0.918) | 1.120 (0.978) | 1.145 (0.981) |
| Nelson-Siegel, VAR(1) factors | 1.193 (1.102) | 1.389 (1.293) | 1.565 (1.393) | 1.578 (1.385) | 1.469 (1.279) |
| Random walk | 1.011 (1.019) | 1.171 (1.197) | 1.229 (1.237) | 1.168 (1.191) | 1.016 (1.052) |
| Slope regression | n/a | 1.455 (1.526) | 1.408 (1.464) | 1.336 (1.403) | 1.181 (1.261) |
| Fama-Bliss forward regression | 1.286 (1.381) | 1.426 (1.547) | 1.503 (1.567) | 1.440 (1.484) | 1.186 (1.317) |
| Cochrane-Piazzesi regression | n/a | 1.326 (1.285) | 1.430 (1.330) | 1.436 (1.334) | 1.410 (1.327) |
| AR(1) on yields | 0.916 (0.845) | 1.051 (0.970) | 1.016 (1.002) | 1.003 (1.007) | 1.094 (1.030) |
| VAR(1) on yield levels | 1.197 (1.043) | 1.431 (1.266) | 1.499 (1.325) | 1.484 (1.317) | 1.500 (1.295) |
| VAR(1) on yield changes | 1.196 (1.290) | 1.392 (1.426) | 1.426 (1.480) | 1.326 (1.398) | 1.112 (1.207) |
| ECM, one common trend | 1.267 (1.228) | 1.382 (1.376) | 1.280 (1.321) | 1.152 (1.250) | 0.962 (1.108) |
| ECM, two common trends | 1.312 (1.296) | 1.396 (1.519) | 1.285 (1.323) | 1.145 (1.231) | 0.945 (1.058) |
| AR(1) principal components | 0.785 (0.802) | 1.023 (1.064) | 1.021 (1.022) | 1.068 (1.087) | 0.959 (1.009) |

## Table 7: Diebold-Mariano statistics, mine (paper), paper's window

| Maturity | h=1 vs RW | h=1 vs FB | h=12 vs RW | h=12 vs FB |
|---|---|---|---|---|
| 3m | 0.54 (-0.27) | 0.64 (0.18) | -0.61 (-1.65) | -1.36 (-2.43) |
| 1y | -0.32 (-0.64) | -0.96 (-0.56) | -1.08 (-2.04) | -1.35 (-2.31) |
| 3y | 0.12 (-0.02) | -0.69 (-0.58) | -0.81 (-2.11) | -1.11 (-2.18) |
| 5y | 0.61 (0.97) | -0.05 (0.57) | -0.21 (-1.61) | -0.83 (-1.90) |
| 10y | 0.18 (0.49) | -0.34 (0.34) | 0.72 (-0.63) | -0.14 (-1.35) |

## After the paper: 2001 to 2025-12, paper's window

| h | Model | 3m | 1y | 3y | 5y | 10y |
|---|---|---|---|---|---|---|
| 1 | Nelson-Siegel, AR(1) factors | 0.266 | 0.236 | 0.290 | 0.311 | 0.280 |
| 1 | Random walk | 0.211 | 0.219 | 0.265 | 0.275 | 0.268 |
| 1 | Fama-Bliss forward regression | 0.194 | 0.216 | 0.266 | 0.276 | 0.269 |
| 1 | AR(1) on yields | 0.212 | 0.220 | 0.267 | 0.277 | 0.269 |
| 6 | Nelson-Siegel, AR(1) factors | 0.979 | 0.949 | 0.873 | 0.821 | 0.643 |
| 6 | Random walk | 0.843 | 0.814 | 0.728 | 0.683 | 0.599 |
| 6 | Fama-Bliss forward regression | 0.780 | 0.821 | 0.752 | 0.704 | 0.609 |
| 6 | AR(1) on yields | 0.860 | 0.843 | 0.774 | 0.727 | 0.633 |
| 12 | Nelson-Siegel, AR(1) factors | 1.697 | 1.624 | 1.404 | 1.254 | 0.956 |
| 12 | Random walk | 1.474 | 1.402 | 1.129 | 0.979 | 0.803 |
| 12 | Fama-Bliss forward regression | 1.419 | 1.430 | 1.189 | 1.048 | 0.834 |
| 12 | AR(1) on yields | 1.536 | 1.494 | 1.264 | 1.111 | 0.918 |

## What matched and what did not

- The descriptive part replicates. Yield means are within 0.091 of Table 1, factor means
  within 0.177 and first-order autocorrelations within
  0.006 of Table 3, the ADF pattern matches (level and slope keep a unit root, curvature
  does not), and the factors correlate 0.97, -0.99 and
  1.00 with the empirical level, slope and curvature.
- lambda = 0.0609 puts the curvature loading's peak at 29.4 months, not the 30
  the paper states; 0.0598 would. Nothing downstream depends on it.
- I registered the forecast window as origins from 1994:1. The random walk, which has no parameters, then misses Tables 4
  to 6 by up to 22%. Reading the window as target dates 1994:1 to 2000:12 brings it within
  5.4% everywhere, and 134 of 134 RMSE cells of Tables 4 to 6 within
  25% of the paper.
- Nelson-Siegel with AR(1) factors is the one row that does not replicate. A year ahead it beats the random walk at
  4 of 5 maturities and is the best model at 2,
  and no Diebold-Mariano statistic is significant. Its 3-month mean error is -0.37 against the
  paper's 0.15, while every other model is within
  0.10. Two other estimators of the factor AR(1)s, tried as diagnostics, do not
  explain it; the likeliest cause is the long end of the data.
- From 2001 to 2025-12, Nelson-Siegel is worse than the random walk at every maturity and horizon,
  1.15 to 1.28 times its RMSE a year ahead. Its mean error
  is -0.56 to -0.36 points (forecasts too high), because the
  AR(1) factors pull yields back toward a post-1985 average that yields stayed far below after 2008.
- Cross-checks: the Liu-Wu yields stay within 0.070 points of the Fed's GSW curve on average at
  every maturity, and QuantLib reproduces all 23 forward rates the forward-rate regressions use
  to 6e-14.

## Changes after pre-registration

Both in the `post_hoc` block of `config.yaml` and in `HISTORY.md`: the target-date forecast window, and two
diagnostic versions of the NS-AR forecast (iterated AR(1), and a full-sample fit that uses future data) that carry no
claim. Registered numbers are reported alongside.

## What is in the repo

| Path | What it is |
|---|---|
| `notebooks/Diebold_Li_Replication.ipynb` | the write-up, executed, every step explained |
| `src/yc/` | data (`data.py`), Nelson-Siegel (`ns.py`), the twelve models and DM test (`forecast.py`), QuantLib check (`qlcheck.py`), figures, runner |
| `config.yaml` | every setting, committed before any model was fitted, plus the labelled `post_hoc` block |
| `paper/targets.json` | Tables 1 to 7 with page references, read from the paper by `tools/extract_targets.py` |
| `reports/results.json` | every result |
| `figures/` | the eight figures |
| `docs/proposal.md`, `docs/index.html` | the plan written first; the project page |
| `HISTORY.md`, `MODEL_CARD.md` | research log with mistakes; what the model is for and not for |
| `tests/` | loading and identity checks, a statsmodels cross-check, DM and forward-rate tests, stored results, sync tests |

## How to run it

```
pip install -r requirements.txt
PYTHONPATH=src python -m yc.run_all      # about 6 seconds once the yields are cached
python tools/render.py                   # README.md, MODEL_CARD.md and docs/index.html
python tools/make_notebook.py && jupyter nbconvert --to notebook --execute --inplace notebooks/*.ipynb
pytest -q
```

## Data

Liu and Wu (2021) monthly zero-coupon yields (1961-06 to 2025-12, 1 to 360 months), from
https://sites.google.com/view/jingcynthiawu/yield-data, and the Federal Reserve's GSW zero curve (https://www.federalreserve.gov/data/yield-curve-tables/feds200628.csv). Both are downloaded on
first run into `data/` and not committed; the Liu-Wu yields are built from CRSP data.

## Limitations

- Not the authors' data: Liu-Wu yields are smoothed, so residual statistics differ, and the NS-AR gap may come from the
  long end of the curve.
- The Diebold-Mariano test is asymptotic, and 84 overlapping 12-month errors make its size
  rough.
- One expanding estimation window from 1985, as in the paper.

Paper: https://doi.org/10.1016/j.jeconom.2005.03.005. Project page: https://shubhamozza.github.io/yield-curve-forecasting-diebold-li-2006/. Portfolio:
https://shubhamozza.github.io/shubhamoza.github.io/.
