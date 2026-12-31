"""Write notebooks/Diebold_Li_Replication.ipynb (executed afterwards with nbconvert).

The data profile, the monthly Nelson-Siegel fit, the loading checks and a QuantLib forward check run live in the
notebook. The forecasting exercise is read from reports/, written by `python -m yc.run_all`. Numbers in the prose
are {{tokens}} filled from reports/results.json, paper/targets.json and config.yaml by tools/render.py.

    python tools/make_notebook.py           write the notebook
    python tools/make_notebook.py --check   exit 1 if the notebook's text is out of date (used by the tests)
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from render import load_context, render_text  # noqa: E402

OUT = ROOT / "notebooks" / "Diebold_Li_Replication.ipynb"

CELLS = [
("md", """# Can three numbers forecast the Treasury yield curve? Replicating Diebold and Li (2006)

Replication of Diebold, F. X. and Li, C. (2006), "Forecasting the term structure of government bond yields",
Journal of Econometrics 130(2), 337-364. An independent project for my portfolio; the idea came from a post of
quant project ideas that listed yield curve modelling with Nelson-Siegel factors.

Short version. Diebold and Li fit the Nelson-Siegel curve to each month's Treasury yields by least squares, with
one shape parameter lambda held fixed, so each month's curve becomes three numbers they read as level, slope and
curvature. They forecast each number with an AR(1) and rebuild the curve from the forecasts. On 1985 to 2000 data,
their forecasts tie the random walk a month ahead and beat it, and ten other models, a year ahead. I rebuilt
Tables 1 to 7 on Liu and Wu's public zero yields, which come from the same CRSP quotes as the paper's data, and then
ran the same exercise on the {{results.extension.targets.12.n}} months after the paper ends.

Main results. The descriptive part replicates: yield means within {{results.table1_gap.mean:.2f}} of Table 1, factor
autocorrelations within {{results.claims.table3_rho1.value:.3f}} of Table 3 and the same unit-root pattern. The
forecasting part only half does. Once I used the paper's evaluation window (which I misread at first), the random walk
matches Table 6 to within {{results.prose.rw_gap_targets:.0%}}, and {{results.prose.rmse_hits_targets}} of the {{results.rmse_cells}} RMSE cells
in Tables 4 to 6 is within {{config.claims.rmse_tol_rel:.0%}} of the paper. But Nelson-Siegel beats the random walk a year ahead at
{{results.prose.beats12_targets}} of 5 maturities, not 5, and none of the gains is statistically significant. After 2000 it
loses to the random walk at every maturity and horizon. {{results.n_pass}} of my {{results.n_claims}} pre-registered
claims hold; section 12 goes through the ones that do not."""),

("md", """## 0. Setup

The package `yc` in `src/` holds the code. `config.yaml` holds every setting and was committed before any model
was fitted, with a `post_hoc` block added after the first run. `paper/targets.json` holds the numbers taken from the
paper with page references, and `reports/results.json` what the run produced. The yield files are downloaded on
first use and kept out of the repository."""),

("code", """import json, sys
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd
from IPython.display import Image, display
from yc import data, ns, qlcheck
from yc.config import load_config, load_targets
cfg, tg = load_config(), load_targets()
res = json.loads((ROOT / "reports" / "results.json").read_text(encoding="utf-8"))
tab = lambda name: pd.DataFrame(res["tables"][name]["rows"])
fig = lambda name: display(Image(str(ROOT / "figures" / name)))
pd.set_option("display.width", 220, "display.max_columns", 20)"""),

("md", """## 1. The paper in one page

The Nelson-Siegel curve gives the yield at maturity tau (in months) as

y(tau) = beta1 + beta2 (1 - e^(-lambda tau)) / (lambda tau) + beta3 [(1 - e^(-lambda tau)) / (lambda tau) - e^(-lambda tau)]

The first loading is 1 at every maturity, so beta1 moves the whole curve: the level. The second starts at 1 and
decays to 0, so beta2 moves short yields more than long ones: the slope. The third starts at 0, rises and decays, so
beta3 moves the middle: the curvature. With lambda fixed, the curve is linear in the betas, and each month's fit is
an ordinary regression of {{results.data.n_maturities}} yields on three columns. The recipe:

```
data: end-of-month zero yields at 17 maturities, 3 to 120 months, Jan 1985 to Dec 2000      # Sect. 2
lambda = {{targets.lambda.value}}, the value that peaks the curvature loading at 30 months                    # p.347
for each month t: (b1_t, b2_t, b3_t) = OLS of y_t(tau) on the three loadings                # Sect. 3.1
for each origin t from 1994 (recursive, data from 1985:1 to t only):                        # Sect. 3.4
    b_i,t+h = c_i + g_i b_i,t   fitted by regressing b_i,s on b_i,s-h for s <= t              # footnote 11
    forecast y_t+h(tau) = loadings(tau) @ (b_1,t+h, b_2,t+h, b_3,t+h)
compare RMSE with ten competitors at h = 1, 6, 12 months for 3m, 1y, 3y, 5y, 10y           # Tables 4-6
Diebold-Mariano tests against the random walk and the Fama-Bliss regression                 # Table 7
```

Paper against this replication:

| | Paper | This replication |
|---|---|---|
| Yields | Unsmoothed Fama-Bliss zero yields from CRSP (licensed) | Liu and Wu (2021) zero yields from CRSP quotes, public; checked against the Fed's GSW curve |
| Sample | 1985:01 to 2000:12, 17 maturities | Same months and maturities, plus 2001:01 to {{config.extension.oos_end}} for the extension |
| lambda | {{targets.lambda.value}}, fixed | Same; lambda chosen by fit as a robustness check |
| Factor forecasts | AR(1) by direct h-step regression; VAR(1) for comparison | Same |
| Competitors | Ten models, defined on pp.357-358 | All ten, coded from those definitions |
| Evaluation | Recursive, 1994:1 to 2000:12 | Registered: forecast origins from 1994:1. Post hoc: target dates 1994:1 to 2000:12, which matches the paper |
| Tests | Diebold-Mariano, h = 1 and 12 | Same, Newey-West variance with h - 1 lags |
| Forward rates | From the Fama-Bliss discount curve | From the zero yields, checked with QuantLib |

Design choices that are mine, with the reason:

| Choice | What I did | Why |
|---|---|---|
| Data | Liu-Wu monthly file | Built from the same CRSP Treasury quotes; its 1985-2000 means sit within {{results.table1_gap.mean:.2f}} of Table 1 |
| Forward rate | f = ((h + tau) y(h + tau) - h y(h)) / tau, continuous compounding | Liu-Wu yields are continuously compounded at every month to 360, so no interpolation is needed |
| ADF test | Constant, lags by BIC (statsmodels) | Table 3's note: SIC lag choice, MacKinnon critical values |
| DM variance | Bartlett weights, h - 1 lags | h-step errors overlap, so they are autocorrelated up to lag h - 1 by construction |
| VAR and ECM on changes | Regress the h-month change on the current one-month changes and spreads | The paper writes these as forecasts of z_t+h; a direct h-step version keeps every model estimated "in the same way" (footnote 11) |
| Principal components | Eigenvectors of the yield covariance over the estimation window only | Recomputing them at each origin keeps the forecast free of future data |"""),

("md", """## 2. The data

The paper's yields are the unsmoothed Fama-Bliss series from CRSP, which need a licence and which I could not find
in public form. Liu and Wu (2021, Journal of Financial Economics) publish monthly zero yields built from the same CRSP
Treasury quotes with a kernel method, at every maturity from 1 to 360 months, free. The cell below loads the file
and profiles the panel the paper uses."""),

("code", """Y = data.liu_wu(cfg)
mats = cfg["data"]["maturities"]
panel = Y.loc[cfg["data"]["start"]:cfg["data"]["end"], mats]
print("file covers", Y.index[0], "to", Y.index[-1], "with", Y.shape[1], "maturities")
print("paper's panel:", panel.shape[0], "months x", panel.shape[1], "maturities, missing values:", int(panel.isna().sum().sum()))
panel.iloc[[0, 1, -2, -1], [0, 3, 7, 11, 16]].round(3)"""),

("md", """The paper's panel is complete: {{results.data.n_months}} months, {{results.data.n_maturities}} maturities and
{{results.data.n_missing}} missing values. Since this is not the authors' file, I checked it against an independent
source: the Federal Reserve's Gurkaynak-Sack-Wright zero curve, which fits a smooth function to Treasury notes and
bonds. The two agree closely. The largest mean absolute gap at any maturity and period is
{{results.gsw_mad_max:.3f}} percentage points, and the lowest correlation is {{results.gsw_corr_min:.4f}}."""),

("code", """tab("gsw")"""),

("md", """The gap is widest at 10 years and in the early years, probably because the two methods smooth the long end
differently. A few hundredths of a point is small next to the forecast errors in this project, which
run from about a fifth of a point a month ahead to a point or more a year ahead."""),

("code", """fig("fig1_yields.png")"""),

("md", """Yields fell from double digits in 1985 to near zero after 2008 and rose fast in 2022. The shaded part is the
paper's sample. Everything after it is new data for the forecasting test in section 10."""),

("md", """## 3. Table 1: the yields

Table 1 describes each maturity's yield, plus the empirical slope (10-year minus 3-month) and curvature (twice the
2-year minus the 3-month and 10-year). I compute the same statistics from the Liu-Wu data. If the data are a good
stand-in, these should be close; this was the one thing I looked at before pre-registering."""),

("code", """tab("table1")"""),

("md", """Means agree within {{results.table1_gap.mean:.3f}}, standard deviations within {{results.table1_gap.sd:.3f}} and
first-order autocorrelations within {{results.table1_gap.rho1:.3f}}, so both Table 1 claims pass. The largest gap is
at the long end, where the Liu-Wu 10-year yield averages {{results.table1.120.mean:.3f}} against the paper's
{{targets.table1.rows.120.mean:.3f}}. That difference matters later: it feeds straight into the level factor."""),

("md", """## 4. lambda and the loadings

The paper fixes lambda at {{targets.lambda.value}} and says this is the value at which the curvature loading peaks at exactly 30
months, the middle of the two-to-three-year range usually taken as "medium". I check that with a one-dimensional
optimiser, along with the two loading identities on pp.341-342, which say how much of beta2 and beta3 shows up in the
empirical slope and curvature."""),

("code", """lam = cfg["model"]["lambda"]
peak = ns.curvature_peak(lam)
print(f"curvature loading peaks at {peak:.2f} months for lambda = {lam}")
print(f"lambda that peaks it at 30 months: {ns.lambda_for_peak(30.0):.4f}")
L = ns.loadings([3, 24, 120], lam)
print("y(120) - y(3)          = %.4f b2 + %.4f b3" % (L[2, 1] - L[0, 1], L[2, 2] - L[0, 2]))
print("2y(24) - y(3) - y(120) = %.5f b2 + %.4f b3" % (2 * L[1, 1] - L[0, 1] - L[2, 1], 2 * L[1, 2] - L[0, 2] - L[2, 2]))"""),

("md", """The identities match the paper ({{targets.slope_identity.b2}} and {{targets.slope_identity.b3}} for the slope,
{{targets.curvature_identity.b2}} and {{targets.curvature_identity.b3}} for the curvature) within
{{results.claims.identities.value:.4f}}. The peak does not. At lambda = {{targets.lambda.value}} the curvature loading peaks at
{{results.prose.lam_peak}} months, not 30, and the lambda that puts it at 30 months is {{results.prose.lam_30}}. My
registered window was {{config.claims.lambda_peak_months.0}} to {{config.claims.lambda_peak_months.1}} months, so this claim fails. It is a small slip in the paper and changes nothing
downstream, because the loading is flat near its peak (figure 2): at 30 months it is within {{results.prose.loading_gap_30:.5f}} of
its maximum."""),

("code", """fig("fig2_loadings.png")"""),

("md", """## 5. Fitting the curve each month (Table 2)

With lambda fixed, each month is one least-squares regression of 17 yields on the three loadings. The cell runs all
{{results.data.n_months}} of them at once and summarises the residuals by maturity."""),

("code", """B, resid = ns.fit(panel, lam)
print(B.describe().round(3).loc[["mean", "std", "min", "max"]])
tab("table2")"""),

("md", """The fit is tighter than the paper's: the residual RMSE averages {{results.resid_rmse_mean:.3f}} across
maturities against {{results.resid_rmse_mean_paper:.3f}} in Table 2, so the residual claim passes. That is what I
expected. Liu and Wu's kernel smooths across maturities, and the unsmoothed Fama-Bliss yields keep more bond-specific
noise, which Nelson-Siegel cannot fit. The pattern across maturities is therefore not comparable cell by cell, and I
registered only the average."""),

("code", """fig("fig4_fits.png")"""),

("md", """The best month, {{results.fit_months.best}}, has a residual RMSE of {{results.fit_months.best_rmse:.3f}}, about a basis
point. The worst, {{results.fit_months.worst}}, is the month after the October 1987 crash, when yields rose steeply over
the first two years of maturity and then bent over, a shape three smooth loadings cannot follow exactly. Its RMSE is
{{results.fit_months.worst_rmse:.3f}} and its largest miss {{results.worst_fit_maxabs:.2f}} points."""),

("md", """## 6. The three factors (Table 3)

The fitted betas form three monthly time series. Table 3 describes them and runs an augmented Dickey-Fuller test on
each. The paper also reports their correlations with the empirical level, slope and curvature (p.348)."""),

("code", """print({k: round(v, 3) for k, v in res["factor_corr"].items()}, "paper:", {k: tg["factor_corr"][k] for k in ("level", "slope", "curvature")})
print("ADF 5% critical value:", tg["adf_crit"]["5%"])
tab("table3")"""),

("md", """The factors are what the paper says they are. beta1 correlates {{results.factor_corr.level:.2f}} with the 10-year
yield, beta2 {{results.factor_corr.slope:.2f}} with the 10-year minus 3-month spread (negative because a positive slope
loading raises short yields more than long ones), and beta3 {{results.factor_corr.curvature:.2f}} with the empirical
curvature. Means are within {{results.claims.table3_means.value:.3f}} of Table 3, with the largest gap in beta3, and
first-order autocorrelations within {{results.claims.table3_rho1.value:.3f}}.

The ADF pattern holds as well. Level and slope do not reject a unit root at 5% ({{results.table3.beta1.adf:.2f}} and
{{results.table3.beta2.adf:.2f}} against {{targets.adf_crit.5%}}), and curvature does ({{results.table3.beta3.adf:.2f}}).
So level and slope are close to random walks over this sample. That matters for the forecasts: an AR(1) on a nearly
nonstationary series pulls it back toward a sample mean that may not be where it is heading."""),

("code", """fig("fig3_factors.png")"""),

("md", """## 7. The forecasting design

Every model is refitted at each forecast origin t using data from 1985:1 up to t only, and every model is a direct
h-step regression: the target at month s is regressed on information at s - h, for all s up to t, and the fitted
equation is applied to the information at t. This is footnote 11's method, and it means nothing after t enters a
forecast.

The paper says forecasts are made "beginning in 1994:1 and extending through 2000:12". I registered this as forecast
origins from 1994:1, with every target inside the sample. Under that reading the random walk, which has no parameters,
gave a 12-month RMSE of {{results.prose.rw12_3m_registered:.3f}} at 3 months against the paper's
{{targets.table6.models.rw.3.rmse:.3f}}. Since the random walk depends only on the data and the window, I tried target
dates 1994:1 to 2000:12 instead: {{results.prose.rw12_3m_targets:.3f}}. Across every horizon and maturity, the random
walk's RMSE is within {{results.prose.rw_gap_targets:.1%}} of the paper under the target-date reading and up to
{{results.prose.rw_gap_registered:.0%}} away under mine. So the paper's window is target dates, and I report both: the
claims are scored on the registered window and the post hoc window sits beside them."""),

("code", """for w in ("registered", "targets"):
    print(w, {h: (d["first_origin"], d["last_target"], d["n"]) for h, d in res["forecast"][w].items()})"""),

("md", """The Fama-Bliss and Cochrane-Piazzesi regressions use forward rates. I compute them from the zero yields with
one line of arithmetic, so I checked that line against QuantLib, which builds a zero curve and computes forwards its
own way. The cell checks every forward rate the two regressions use on the last origin of the paper's sample."""),

("code", """Yall = Y.loc["1985-01":cfg["extension"]["oos_end"]]
pairs = sorted({(h, m) for h in cfg["forecast"]["horizons"] for m in cfg["forecast"]["maturities"]} | {(12 * k, 12) for k in range(1, 10)})
row = list(Yall.index.astype(str)).index("2000-12")
print(qlcheck.check(Yall, row, pairs))"""),

("md", """QuantLib and my formula agree to {{results.quantlib.max_abs_diff:.1e}} percentage points on all
{{results.quantlib.n_pairs}} forward rates, on each of the dates in config.yaml, and the discount factors agree to
{{results.quantlib.max_df_diff:.1e}}. The forward-rate regressions are fed correctly."""),

("md", """## 8. The forecasts (Tables 4 to 6)

Each cell is my RMSE in percentage points with the paper's in brackets. The paper does not report NS-VAR, the
two ECMs or principal components at 1 and 6 months, so those cells have no bracket. I show the paper's window here,
since it is the one comparable to the paper; the registered-window tables are in results.json and in the README."""),

("code", """for h in ("1", "6", "12"):
    print(f"h = {h}")
    display(tab(f"rmse_targets_h{h}"))"""),

("md", """Most of the table replicates. Under the paper's window, {{results.prose.rmse_hits_targets}} of the {{results.rmse_cells}} cells are within
{{config.claims.rmse_tol_rel:.0%}} of the paper ({{results.prose.rmse_hits_registered}} under the registered window), and the ranking of the competitors is
mostly the same: Fama-Bliss, slope regression, Cochrane-Piazzesi and the VARs lose to the random walk a year ahead,
and principal components and AR(1) on yields beat it at most maturities.

Nelson-Siegel with AR(1) factors is the exception. A month ahead it ties the random walk, as the paper says, and my
registered claim passes (its RMSE is at most {{results.claims.h1_ns_vs_rw.value:.3f}} times the random walk's). A year
ahead its ratio to the random walk runs from {{results.prose.ratio12_t_min:.2f}} to {{results.prose.ratio12_t_max:.2f}}
across maturities. It beats the random walk at {{results.prose.beats12_targets}} of 5 maturities and is the best model at
{{results.claims_post_hoc.h12_ns_best_all.value}} (the best by maturity: {{results.prose.best12_targets}}). The paper has
it best at {{results.prose.paper_best12}}."""),

("code", """fig("fig6_ns_vs_rw.png")"""),

("md", """The 1-month panel lines up with the paper. At 6 and 12 months my Nelson-Siegel is less far ahead, and the gap
grows with maturity: at 10 years a year ahead it is {{results.prose.ratio12_targets.120:.2f}} times the random walk's
RMSE, where the paper has {{results.prose.paper_ratio12.120:.2f}}. The registered window (blue) is worse again. It drops the targets in 1994, the year
the 3-month yield rose {{results.y1994.3:.2f}} points and the 10-year {{results.y1994.120:.2f}}, which is when a
no-change forecast does worst."""),

("code", """fig("fig5_rmse_ratio_h12.png")"""),

("md", """Side by side, the two heat maps agree everywhere except the top row. NS-VAR is worse than NS-AR at every
maturity in both, as the paper predicts, so that claim passes. Every other row tracks the paper: the largest gap in a ratio is
{{results.prose.ratio_gap_other_max:.2f}}."""),

("md", """## 9. Diebold-Mariano tests (Table 7)

The test asks whether two forecasts have the same mean squared error. A negative statistic favours Nelson-Siegel. The
paper marks values beyond {{config.forecast.dm.crit_10pct}} in absolute size; its note calls that 10% significance and its text calls it 5%, and I
use the note. My statistic first, the paper's in brackets."""),

("code", """print("paper's window"); display(tab("dm_targets"))
print("registered window"); display(tab("dm_registered"))"""),

("md", """None of my 12-month statistics against the random walk passes -{{config.forecast.dm.crit_10pct}}. The most negative is
{{results.prose.dm12_min_targets:.2f}} under the paper's window and {{results.prose.dm12_min_registered:.2f}} under mine,
where the paper finds significance at three maturities, so this registered claim fails. At 12 months the signs agree with
the paper's everywhere except at 10 years against the random walk, so the direction of the result mostly holds, but
its strength does not."""),

("md", """## 10. Why my Nelson-Siegel row differs

All the other models reproduce, so the evaluation window and the competitor code are fine, and the problem is
confined to the NS-AR row. Its
12-month errors have about the same spread as the paper's (standard deviations within
{{results.prose.ns_sd_gap_max:.2f}}), but its mean error at 3 months is {{results.prose.ns_bias3:.2f}} against the paper's
{{targets.table6.models.ns_ar.3.mean:.2f}}, a gap of {{results.prose.ns_bias3_gap:.2f}}. For every other model the
3-month mean error is within {{results.prose.other_bias3_gap_max:.2f}} of the paper's. My forecasts run too high.

I checked the code first: statsmodels OLS gives the same factor forecast as my regression to rounding error
(tests/test_forecast.py). Then,
as post hoc diagnostics only, I tried two other ways of estimating the factor AR(1)s."""),

("code", """tab("ns_ar_variants")"""),

("md", """Neither matches. Iterating a one-step AR(1) shrinks the bias but leaves the RMSE above the paper's from 3 months to 5 years. Fitting
the direct regression once on the whole sample uses data from after the forecast date, so it is not a real forecast,
and it overshoots the paper in the other direction. The most likely cause is the data at the long end. My level factor
averages {{results.table3.beta1.mean:.3f}} against the paper's {{targets.table3.rows.beta1.mean:.3f}}, and over a sample
where yields trend down, an AR(1) that reverts toward a higher mean forecasts too high. I cannot confirm this without
the authors' file, so I leave the gap as unexplained."""),

("md", """## 11. After the paper: 2001 to 2025

Diebold and Li could only test up to 2000. Liu and Wu's file runs to {{results.data.last}}, so I ran the same recursive
exercise with targets from 2001:01 to {{config.extension.oos_end}}, keeping estimation from 1985:1. I kept four models:
Nelson-Siegel, the random walk, Fama-Bliss and AR(1) on yields."""),

("code", """display(tab("ext_targets")); display(tab("ext_dm_targets"))"""),

("md", """Out of sample, the result reverses. Nelson-Siegel is worse than the random walk at every maturity and every
horizon. A year ahead its RMSE is {{results.prose.ext_ratio12_min:.2f}} to {{results.prose.ext_ratio12_max:.2f}} times the
random walk's, and the Diebold-Mariano statistics, positive here because the random walk wins, pass {{config.forecast.dm.crit_10pct}} at
{{results.prose.ext_dm_sig_targets.12}} of 5 maturities a year ahead and {{results.prose.ext_dm_sig_targets.1}} of 5 a month
ahead. The registered extension claim fails under both windows.

The reason shows in the mean errors. A year ahead, Nelson-Siegel's mean error runs from
{{results.prose.ext_bias_ns_lo:.2f}} to {{results.prose.ext_bias_ns_hi:.2f}} points, against
{{results.prose.ext_bias_rw_lo:.2f}} to {{results.prose.ext_bias_rw_hi:.2f}} for the random walk. Its forecasts are
too high on average. AR(1) on yields has the same problem. Both pull yields back toward their average since 1985, and
for most of 2009 to 2021 yields sat far below that average, so the models kept predicting a rise that did not come."""),

("code", """fig("fig7_extension.png")"""),

("md", """The losses build mostly in two stretches: 2002 to 2004, while the Fed cut its target rate to 1%, and 2009 to
2013, with short rates at zero. Nelson-Siegel wins back some ground in 2007-08, 2020 and 2022-23, but never enough to
cover the earlier losses."""),

("md", """### lambda chosen by fit

lambda = {{targets.lambda.value}} is a choice, not an estimate. As a robustness check, I chose lambda to minimise the summed squared
residuals over 1985 to 2000 on a grid from {{config.model.lambda_grid.0}} to {{config.model.lambda_grid.1}}."""),

("code", """fig("fig8_lambda.png")"""),

("md", """The best fit is at lambda = {{results.lambda_fit.best}}, which peaks the curvature loading at
{{results.lambda_fit.peak_months:.1f}} months. It lowers the squared residuals by only {{results.prose.sse_gain:.1%}}, and the
12-month NS-AR RMSEs move by at most {{results.prose.lam_best_rmse_gap:.3f}}. The forecasting result does not depend on
lambda."""),

("md", """## 12. Re-evaluation

### Claims

Each claim is scored on the registered forecast window. The last column re-scores the forecasting claims on the
paper's window, which I found after the first run (section 7)."""),

("code", """tab("claims")"""),

("md", """### What replicates

The whole descriptive part: the yields' statistics (Table 1), the loading identities, a tight monthly fit (Table 2),
factors that behave as level, slope and curvature with the paper's means, persistence and unit-root pattern
(Table 3), and the factor-proxy correlations. In the forecasts, everything except the Nelson-Siegel AR(1) row
replicates under the paper's window: the random walk within {{results.prose.rw_gap_targets:.0%}}, {{results.prose.rmse_hits_targets}} of
{{results.rmse_cells}} RMSE cells within {{config.claims.rmse_tol_rel:.0%}}, the ranking of the competitors, the 1-month tie with the random walk, and
NS-VAR losing to NS-AR.

### What does not, and why, most likely cause first

1. Nelson-Siegel is not the best model a year ahead, and its gains over the random walk are not significant. The
   likeliest cause is the data: my level factor averages {{results.table3.beta1.mean:.2f}} against
   {{targets.table3.rows.beta1.mean:.2f}}, and the bias in this one row is about half a point while every other row
   matches. Next most likely is some detail of the paper's factor regressions that the text does not state; neither
   variant I tried reproduces the row.
2. The curvature peak at lambda = {{targets.lambda.value}} is {{results.prose.lam_peak}} months. The paper's arithmetic is slightly off;
   nothing depends on it.
3. After 2000, Nelson-Siegel loses to the random walk everywhere, with the same code that reproduces the 1994-2000
   competitors. The cause is the model: its AR(1) factors revert to an average that stopped describing yields after
   2008.

### What I got wrong

I read the forecast window as origins when the paper meant target dates. I should have checked the one model with no
parameters before registering, since it pins the window down without fitting anything. I also wrote in HISTORY entry 2
that the other models' biases match within about 0.07; the largest gap is
{{results.prose.other_bias3_gap_max:.2f}}, and I corrected the entry.

### Against my proposal

The proposal expected Table 2 to differ most, because of the data, and it did. It did not expect the forecasting
comparison to hinge on one row of Table 6. The extension and both cross-checks ran as planned.

### Changes after pre-registration

Two, both in config.yaml's post_hoc block and reported beside the registered results: the target-date window for
Tables 4 to 7 (and for the extension), and the two NS-AR diagnostics in section 10, which carry no claim.

### If I took this further

Fama-Bliss yields from WRDS would settle whether the NS-AR gap is the data. A rolling estimation window instead of an
expanding one would test the mean-reversion explanation for the post-2000 losses directly, and the dynamic
Nelson-Siegel state-space model of Diebold, Rudebusch and Aruoba (2006) estimates lambda and the factors together.

### Limitations

Liu-Wu yields are smoothed, so the residuals and anything that depends on the short end can differ from
the paper's for reasons that have nothing to do with the method. The DM test is asymptotic, and with
{{results.forecast.targets.12.n}} overlapping 12-month errors its size is rough. The extension uses one long expanding window, which is the paper's
design but not the only reasonable one."""),

("md", """## 13. Wrap up

Can three numbers forecast the Treasury yield curve? They can describe it: three Nelson-Siegel factors fit each
month's curve to a few basis points and track level, slope and curvature almost perfectly, and that part of Diebold and
Li replicates on public data. As a forecaster, the AR(1) version was at best roughly as good as simpler models in my
rebuild of the 1994-2000 test. It beat the random walk a year ahead at {{results.prose.beats12_targets}} of 5 maturities,
never significantly, and it lost to the random walk at every maturity over the {{results.prose.ext_years}} years that followed. The paper's
headline result, a year-ahead win over every competitor, does not hold on this data, and the model's edge was gone
after 2000.

## References

- Diebold, F. X. and Li, C. (2006). Forecasting the term structure of government bond yields. Journal of
  Econometrics 130(2), 337-364.
- Liu, Y. and Wu, J. C. (2021). Reconstructing the yield curve. Journal of Financial Economics 142(3), 1395-1425.
- Gurkaynak, R. S., Sack, B. and Wright, J. H. (2007). The U.S. Treasury yield curve: 1961 to the present. Journal
  of Monetary Economics 54(8), 2291-2304.
- Nelson, C. R. and Siegel, A. F. (1987). Parsimonious modeling of yield curves. Journal of Business 60(4), 473-489.
- Diebold, F. X. and Mariano, R. S. (1995). Comparing predictive accuracy. Journal of Business and Economic
  Statistics 13(3), 253-263.
- Fama, E. F. and Bliss, R. R. (1987). The information in long-maturity forward rates. American Economic Review
  77(4), 680-692.
- Cochrane, J. H. and Piazzesi, M. (2005). Bond risk premia. American Economic Review 95(1), 138-160.
- Diebold, F. X., Rudebusch, G. D. and Aruoba, S. B. (2006). The macroeconomy and the yield curve: a dynamic latent
  factor approach. Journal of Econometrics 131(1-2), 309-338."""),
]

CURRENCY = re.compile(r"(?<![\\$])\$(?=\d[\d,]*(?:\.\d+)?(?![\d\\^_{}]))")


def escape_dollars(md: str) -> str:
    """Write "$5" as "\\$5" so Jupyter and GitHub do not read two amounts as one formula.

    Code and any paragraph with real math (a backslash, ^, _ or braces between dollar signs) are left as they are.
    """
    chunks = re.split(r"(```.*?```)", md, flags=re.S)
    for i, chunk in enumerate(chunks):
        if chunk.startswith("```"):
            continue
        paras = re.split(r"(\n\s*\n)", chunk)
        for j, para in enumerate(paras):
            if re.search(r"\$[^$\n]*[\\^_{}][^$\n]*\$", re.sub(r"`[^`\n]*`", "", para)):
                continue
            bits = re.split(r"(`[^`\n]*`)", para)
            paras[j] = "".join(b if b.startswith("`") else CURRENCY.sub(r"\\$", b) for b in bits)
        chunks[i] = "".join(paras)
    return "".join(chunks)


def build(ctx: dict) -> nbf.NotebookNode:
    cells = []
    for kind, text in CELLS:
        if kind == "md":
            cells.append(nbf.v4.new_markdown_cell(escape_dollars(render_text(text, ctx))))
        else:
            cells.append(nbf.v4.new_code_cell(text))
    nb = nbf.v4.new_notebook(cells=cells)
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    return nb


def markdown_of(nb) -> list[str]:
    return [c["source"] for c in nb["cells"] if c["cell_type"] == "markdown"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    nb = build(load_context(ROOT))
    if args.check:
        current = nbf.read(OUT, as_version=4) if OUT.exists() else None
        if current is None or markdown_of(current) != markdown_of(nb):
            print("out of date:", OUT.relative_to(ROOT))
            sys.exit(1)
        print("up to date")
    else:
        OUT.parent.mkdir(exist_ok=True)
        nbf.write(nb, OUT)
        print(OUT.relative_to(ROOT))
