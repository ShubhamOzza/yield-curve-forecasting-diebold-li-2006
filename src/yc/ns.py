"""Nelson-Siegel loadings, the month-by-month least-squares fit, and the summary statistics of Tables 1 to 3."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from statsmodels.tsa.stattools import acf, adfuller


def loadings(tau, lam: float) -> np.ndarray:
    """Columns: level (1), slope ((1 - e^-lt) / lt), curvature (slope loading - e^-lt)."""
    tau = np.asarray(tau, dtype=float)
    x = lam * tau
    l2 = (1 - np.exp(-x)) / x
    return np.column_stack([np.ones_like(tau), l2, l2 - np.exp(-x)])


def fit(Y: pd.DataFrame, lam: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    """OLS of each month's yields on the three loadings. Returns (betas, residuals = actual - fitted)."""
    X = loadings(Y.columns.to_numpy(), lam)
    B, *_ = np.linalg.lstsq(X, Y.to_numpy().T, rcond=None)
    betas = pd.DataFrame(B.T, index=Y.index, columns=["beta1", "beta2", "beta3"])
    resid = Y - betas.to_numpy() @ X.T
    return betas, resid


def curvature_peak(lam: float) -> float:
    """Maturity (months) at which the curvature loading is largest."""
    r = minimize_scalar(lambda t: -loadings([t], lam)[0, 2], bounds=(1, 120), method="bounded",
                        options={"xatol": 1e-8})
    return float(r.x)


def lambda_for_peak(months: float) -> float:
    """lambda that puts the curvature loading's peak at the given maturity."""
    r = minimize_scalar(lambda l: (curvature_peak(l) - months) ** 2, bounds=(0.01, 0.5), method="bounded",
                        options={"xatol": 1e-10})
    return float(r.x)


def sse_by_lambda(Y: pd.DataFrame, grid: np.ndarray) -> np.ndarray:
    return np.array([float((fit(Y, l)[1] ** 2).to_numpy().sum()) for l in grid])


def describe(x: pd.Series, lags: list[int]) -> dict:
    r = acf(x.to_numpy(), nlags=max(lags), fft=False)
    out = {"mean": x.mean(), "sd": x.std(ddof=1), "min": x.min(), "max": x.max()}
    out.update({f"rho{k}": r[k] for k in lags})
    return {k: float(v) for k, v in out.items()}


def describe_resid(e: pd.Series, lags: list[int]) -> dict:
    out = describe(e, lags)
    out["mae"] = float(e.abs().mean())
    out["rmse"] = float(np.sqrt((e ** 2).mean()))
    return out


def adf(x: pd.Series, regression: str) -> dict:
    stat, p, lags, *_ = adfuller(x.to_numpy(), regression=regression, autolag="BIC")
    return {"stat": float(stat), "p": float(p), "lags": int(lags)}


def empirical(Y: pd.DataFrame) -> pd.DataFrame:
    """Level = 10-year yield, slope = 10-year minus 3-month, curvature = 2 x 2-year - 3-month - 10-year (p.341)."""
    return pd.DataFrame({"level": Y[120], "slope": Y[120] - Y[3], "curvature": 2 * Y[24] - Y[3] - Y[120]})
