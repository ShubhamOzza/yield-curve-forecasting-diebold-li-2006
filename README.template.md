# Can three numbers forecast the Treasury yield curve? A replication of Diebold and Li (2006)

<!-- README.md is generated from README.template.md by tools/render.py. Edit the template, not README.md. -->

A replication of Diebold and Li (2006), "Forecasting the term structure of government bond yields" (Journal of
Econometrics 130(2), 337-364), done as an independent project for my portfolio. The idea came from an Instagram post
of quant project ideas (yield curve modelling with Nelson-Siegel factors); no code was taken from it.

Diebold and Li fit the Nelson-Siegel curve to each month's Treasury zero yields with lambda fixed, read the three
coefficients as level, slope and curvature, forecast each with an AR(1), and rebuild the curve from the forecasts. On
1985 to 2000 data they find these forecasts tie the random walk a month ahead and beat it, and ten other
models, a year ahead. I rebuilt Tables 1 to 7 on Liu and Wu's public zero yields (from the same CRSP quotes as
the paper's Fama-Bliss data) and ran the same test on the {{results.prose.ext_years}} years after the paper.

Start with the notebook: [`notebooks/Diebold_Li_Replication.ipynb`](notebooks/Diebold_Li_Replication.ipynb). Every number
here and there is read from `reports/results.json`; the tests fail if either document falls out of date.

## Results in one table

{{results.n_pass}} of {{results.n_claims}} pre-registered claims hold, scored on the registered forecast window. The
last column re-scores the forecasting claims on the paper's window, found after the first run.

{{table:claims}}

## Table 3: the factors against the paper (p.351)

{{table:table3}}

## Table 6: 12-month-ahead RMSE, mine (paper), paper's window

{{table:rmse_targets_h12}}

## Table 7: Diebold-Mariano statistics, mine (paper), paper's window

{{table:dm_targets}}

## After the paper: 2001 to {{config.extension.oos_end}}, paper's window

{{table:ext_targets}}

## What matched and what did not

- The descriptive part replicates. Yield means are within {{results.table1_gap.mean:.3f}} of Table 1, factor means
  within {{results.claims.table3_means.value:.3f}} and first-order autocorrelations within
  {{results.claims.table3_rho1.value:.3f}} of Table 3, the ADF pattern matches (level and slope keep a unit root, curvature
  does not), and the factors correlate {{results.factor_corr.level:.2f}}, {{results.factor_corr.slope:.2f}} and
  {{results.factor_corr.curvature:.2f}} with the empirical level, slope and curvature.
- lambda = {{targets.lambda.value}} puts the curvature loading's peak at {{results.prose.lam_peak}} months, not the 30
  the paper states; {{results.prose.lam_30}} would. Nothing downstream depends on it.
- I registered the forecast window as origins from 1994:1. The random walk, which has no parameters, then misses Tables 4
  to 6 by up to {{results.prose.rw_gap_registered:.0%}}. Reading the window as target dates 1994:1 to 2000:12 brings it within
  {{results.prose.rw_gap_targets:.1%}} everywhere, and {{results.prose.rmse_hits_targets}} of {{results.rmse_cells}} RMSE cells of Tables 4 to 6 within
  {{config.claims.rmse_tol_rel:.0%}} of the paper.
- Nelson-Siegel with AR(1) factors is the one row that does not replicate. A year ahead it beats the random walk at
  {{results.prose.beats12_targets}} of 5 maturities and is the best model at {{results.claims_post_hoc.h12_ns_best_all.value}},
  and no Diebold-Mariano statistic is significant. Its 3-month mean error is {{results.prose.ns_bias3:.2f}} against the
  paper's {{targets.table6.models.ns_ar.3.mean:.2f}}, while every other model is within
  {{results.prose.other_bias3_gap_max:.2f}}. Two other estimators of the factor AR(1)s, tried as diagnostics, do not
  explain it; the likeliest cause is the long end of the data.
- From 2001 to {{config.extension.oos_end}}, Nelson-Siegel is worse than the random walk at every maturity and horizon,
  {{results.prose.ext_ratio12_min:.2f}} to {{results.prose.ext_ratio12_max:.2f}} times its RMSE a year ahead. Its mean error
  is {{results.prose.ext_bias_ns_lo:.2f}} to {{results.prose.ext_bias_ns_hi:.2f}} points (forecasts too high), because the
  AR(1) factors pull yields back toward a post-1985 average that yields stayed far below after 2008.
- Cross-checks: the Liu-Wu yields stay within {{results.gsw_mad_max:.3f}} points of the Fed's GSW curve on average at
  every maturity, and QuantLib reproduces all {{results.quantlib.n_pairs}} forward rates the forward-rate regressions use
  to {{results.quantlib.max_abs_diff:.0e}}.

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
PYTHONPATH=src python -m yc.run_all      # about {{results.runtime_s:.0f}} seconds once the yields are cached
python tools/render.py                   # README.md, MODEL_CARD.md and docs/index.html
python tools/make_notebook.py && jupyter nbconvert --to notebook --execute --inplace notebooks/*.ipynb
pytest -q
```

## Data

Liu and Wu (2021) monthly zero-coupon yields ({{results.data.first}} to {{results.data.last}}, 1 to 360 months), from
{{config.data.yields_page}}, and the Federal Reserve's GSW zero curve ({{config.data.gsw_url}}). Both are downloaded on
first run into `data/` and not committed; the Liu-Wu yields are built from CRSP data.

## Limitations

- Not the authors' data: Liu-Wu yields are smoothed, so residual statistics differ, and the NS-AR gap may come from the
  long end of the curve.
- The Diebold-Mariano test is asymptotic, and {{results.forecast.targets.12.n}} overlapping 12-month errors make its size
  rough.
- One expanding estimation window from 1985, as in the paper.

Paper: https://doi.org/{{config.paper.doi}}. Project page: https://shubhamozza.github.io/yield-curve-forecasting-diebold-li-2006/. Portfolio:
https://shubhamozza.github.io/shubhamoza.github.io/.
