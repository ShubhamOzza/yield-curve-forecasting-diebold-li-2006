# Proposal: can three numbers forecast the whole Treasury yield curve?

Written before fitting any model.

## Question

Diebold and Li (2006) take the Nelson-Siegel curve, which describes all yields on a date with three numbers, and
read those numbers as the level, slope and curvature of the curve. They fit the three numbers month by month with
least squares, forecast each one with an AR(1), and find that the forecasts beat a random walk and ten other models
a year ahead, though not a month ahead. I want to check whether that holds on public data that rebuild the same
yields, and whether it survived the 25 years after the paper.

## What I will replicate

- Table 1: yield descriptives at 17 maturities, 1985 to 2000, plus the empirical slope and curvature.
- Section 3.1: lambda = 0.0609 puts the curvature loading's peak at 30 months, and the two loading identities on
  pp.341-342.
- Tables 2 and 3: residuals of the monthly fits, the three factors, their autocorrelations and ADF tests, and the
  factors' correlations with the empirical level, slope and curvature (p.348).
- Tables 4 to 6: recursive forecasts 1, 6 and 12 months ahead from 1994, for 3-month to 10-year yields, against
  the random walk, slope regression, Fama-Bliss forward regression, Cochrane-Piazzesi regression, AR(1) on yields,
  VARs on levels and changes, two error-correction models and principal components.
- Table 7: Diebold-Mariano tests against the random walk and Fama-Bliss.

## What I will add

- An out-of-sample test the authors could not run: the same recursive design with origins from 2001 to 2025.
- lambda chosen by in-sample fit instead of fixed, as a robustness check.
- A cross-check of the yields against the Federal Reserve's Gurkaynak-Sack-Wright zero curve.
- An independent check of my forward-rate arithmetic with QuantLib.

## Data

The paper uses unsmoothed Fama-Bliss zero yields built from CRSP, which need a licence. Liu and Wu (2021, Journal
of Financial Economics) publish monthly zero yields built from the same CRSP Treasury quotes with a kernel method,
free, from 1961. Their 1985 to 2000 means and standard deviations sit close to Table 1, so I use them. They are not
the authors' file, so Table 2's residuals (which depend on how smooth the yields are) should differ the most.

## Known weaknesses

- Different yield data from the paper, so exact cell-by-cell matches are not expected; the pass bars are on the
  paper's conclusions and on tolerances fixed below.
- "Beginning in 1994:1 and extending through 2000:12" can mean forecast origins or target dates. I read it as
  origins from 1994:1 with every target inside 2000:12, so there are 84 - h forecasts at horizon h.
- Table 7's note says its asterisks mean significance at 10%, while the text on p.360 says five percent. I test at
  10%, one-sided, as the note says.

## Pass bars

All fixed in config.yaml before any model was fitted.
