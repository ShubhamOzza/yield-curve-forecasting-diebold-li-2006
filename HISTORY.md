# Research log

One entry per commit, mistakes included.

## 1. Pre-registration (config.yaml, targets and the proposal)

Wrote docs/proposal.md, config.yaml and paper/targets.json before fitting any model. Tables 1 to 7 of Diebold and
Li (2006) were read into targets.json by tools/extract_targets.py from the text of the authors' posted PDF, so no
cell was typed by hand.

The paper's yields are unsmoothed Fama-Bliss data from CRSP, which I cannot publish and could not find in public
form. Liu and Wu (2021) yields are built from the same CRSP quotes and are free. One disclosure: before writing
config.yaml I loaded the Liu-Wu file and compared its 1985-2000 means and standard deviations with Table 1 to see
whether it could stand in (3-month mean 5.647 against 5.630, 10-year 7.345 against 7.254). I fitted nothing and
looked at nothing else.

Two things in the paper I had to decide on: whether "1994:1 through 2000:12" means forecast origins or targets
(origins, with targets inside the sample), and whether Table 7 tests at 10% (its note) or 5% (the text on p.360).
I go with the note.

## 2. Code, results and figures

Wrote the package in src/yc: data.py (Liu-Wu and GSW downloads), ns.py (loadings, the monthly fit, Tables 1 to 3),
forecast.py (the twelve models as direct h-step regressions, error statistics, Diebold-Mariano), qlcheck.py
(QuantLib), figures.py and run_all.py. One run writes reports/results.json and eight figures in a few seconds.

Tables 1 to 3 replicate on the Liu-Wu data: yield means and standard deviations, factor means and
autocorrelations, the ADF pattern, the factor-proxy correlations and both loading identities pass. One registered
claim fails on the paper's own arithmetic: lambda = 0.0609 puts the curvature loading's peak at about 29.4 months,
not 30; the lambda that peaks at exactly 30 months is about 0.0598.

The forecasting claims mostly fail. Before scoring anything I noticed the random walk, which has no parameters,
gave 12-month RMSEs far below Table 6 under my registered window. I tried three readings of "beginning in 1994:1
and extending through 2000:12" on the random walk alone, and target dates 1994:1 to 2000:12 match the paper at every
maturity. That window is added as a post hoc variant (config.yaml post_hoc); claims are still scored on the
registered window. Under the paper's window every one of the 134 RMSE cells in Tables 4 to 6 is within 25% of the
paper, but Nelson-Siegel with AR(1) factors beats the random walk a year ahead at four maturities, not five, and is
the best model at only two. None of its Diebold-Mariano statistics against the random walk is significant.

The gap is in one row. The other models' mean errors at 3 months match Table 6 within about 0.1; NS-AR's is
about half a point lower than the paper's. statsmodels OLS gives the same factor forecast as my code to 1e-14. As
post hoc diagnostics I tried an iterated one-step AR(1) and a direct regression fitted once on the whole sample (a
look-ahead, not a real forecast); neither reproduces the paper's row, so I report the gap as unexplained.

After 2000 the result reverses: from 2001 to 2025 NS-AR is worse than the random walk at every maturity and
horizon, and the Diebold-Mariano statistics against it are significant at 10% at most maturities. The Liu-Wu
yields stay within 0.07 points of the Fed's GSW curve on average at every maturity, and QuantLib reproduces every forward rate the forward-rate
regressions use to rounding error.

## 3. Notebook, documents, tests and the portfolio card

Wrote the notebook (tools/make_notebook.py), the README, MODEL_CARD and project page templates, the tests and the
card. Every number in them is a token filled from results.json, targets.json or config.yaml.

Checking the prose against the data turned up four things. Entry 2 said the other models' 3-month biases match within
about 0.07; the largest gap is about 0.1, and I corrected it. A sentence blaming the registered window's worse
numbers on 1993 had the year wrong: the window drops the 1994 targets, the year yields jumped, which is when a
no-change forecast does worst. I had typed the paper's 10-year ratio and the paper's "5 of 5" into the text; both are
now computed from targets.json. And I had written that every RMSE cell was within the tolerance, which is true on the
paper's window only, so the count is now a token for each window.
