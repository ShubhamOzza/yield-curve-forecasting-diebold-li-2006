"""The twelve forecasting models of Section 3.4, estimated recursively by direct h-step regressions (footnote 11),
the forecast-error statistics of Tables 4 to 6 and the Diebold-Mariano test of Table 7.

Every model is fitted on data from the first month of the panel up to the forecast origin t only, so nothing after
t is used. A direct regression puts the target at s on the right-hand side at s - h, for every s <= t.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import acf

from .ns import loadings


def _direct(lhs: np.ndarray, rhs: np.ndarray, t: int, h: int) -> np.ndarray:
    """OLS of lhs[s] on [1, rhs[s - h]] for s = h..t, evaluated at rhs[t]. Rows with a missing value are dropped."""
    L, R = lhs[h:t + 1], rhs[:t + 1 - h]
    ok = np.isfinite(L).all(1) & np.isfinite(R).all(1)
    X = np.column_stack([np.ones(ok.sum()), R[ok]])
    coef = np.linalg.lstsq(X, L[ok], rcond=None)[0]
    return np.concatenate([[1.0], rhs[t]]) @ coef


def _ar_each(x: np.ndarray, t: int, h: int) -> np.ndarray:
    return np.array([_direct(x[:, [j]], x[:, [j]], t, h)[0] for j in range(x.shape[1])])


def _lag(a: np.ndarray, k: int) -> np.ndarray:
    out = np.full_like(a, np.nan)
    out[k:] = a[:-k]
    return out


def forward(Y: pd.DataFrame, start: int, length: int) -> np.ndarray:
    """Continuously compounded forward rate for a loan from start to start + length months (same units as Y)."""
    return ((start + length) * Y[start + length].to_numpy() - start * Y[start].to_numpy()) / length


def forecasts(Y: pd.DataFrame, betas: pd.DataFrame, lam: float, origins: list[int], h: int,
              mats: list[int], ns_mats: list[int], models: list[str]) -> dict[str, np.ndarray]:
    """Forecasts of y_{t+h}(tau) made at each origin t (row position in Y), for each model; NaN where undefined.

    Y holds every monthly maturity (1 to 360), so forward rates at any horizon can be read straight off it.
    """
    y5 = Y[mats].to_numpy()
    y17 = Y[ns_mats].to_numpy()
    B = betas.to_numpy()
    L5 = loadings(mats, lam)
    chg = y5 - _lag(y5, h)
    i3, i12 = mats.index(3), mats.index(12)
    spreads = y5[:, [j for j in range(len(mats)) if j != i3]] - y5[:, [i3]]
    d1 = y5 - _lag(y5, 1)
    fb_rhs = np.column_stack([forward(Y, h, m) for m in mats]) - y5
    cp_rhs = np.column_stack([Y[12].to_numpy()] + [forward(Y, 12 * k, 12) for k in range(1, 10)])
    out = {m: np.full((len(origins), len(mats)), np.nan) for m in models}
    for r, t in enumerate(origins):
        if "ns_ar" in models:
            out["ns_ar"][r] = L5 @ _ar_each(B, t, h)
        if "ns_var" in models:
            out["ns_var"][r] = L5 @ _direct(B, B, t, h)
        if "rw" in models:
            out["rw"][r] = y5[t]
        for j, m in enumerate(mats):
            if "slope" in models and m != 3:
                out["slope"][r, j] = y5[t, j] + _direct(chg[:, [j]], (y5[:, j] - y5[:, i3])[:, None], t, h)[0]
            if "fb" in models:
                out["fb"][r, j] = y5[t, j] + _direct(chg[:, [j]], fb_rhs[:, [j]], t, h)[0]
            if "cp" in models and m != 3:
                out["cp"][r, j] = y5[t, j] + _direct(chg[:, [j]], cp_rhs, t, h)[0]
        if "ar_yields" in models:
            out["ar_yields"][r] = _ar_each(y5, t, h)
        if "var_levels" in models:
            out["var_levels"][r] = _direct(y5, y5, t, h)
        if "var_changes" in models:
            out["var_changes"][r] = y5[t] + _direct(chg, d1, t, h)
        if "ecm1" in models:
            z = np.column_stack([d1[:, i3], spreads])
            p = _direct(np.column_stack([chg[:, i3], spreads]), z, t, h)
            y3 = y5[t, i3] + p[0]
            out["ecm1"][r] = np.concatenate([[y3], y3 + p[1:]])
        if "ecm2" in models:
            z = np.column_stack([d1[:, i3], d1[:, i12], spreads[:, 1:]])
            p = _direct(np.column_stack([chg[:, i3], chg[:, i12], spreads[:, 1:]]), z, t, h)
            y3, y12 = y5[t, i3] + p[0], y5[t, i12] + p[1]
            out["ecm2"][r] = np.concatenate([[y3, y12], y3 + p[2:]])
        if "pca" in models:
            w, V = np.linalg.eigh(np.cov(y17[:t + 1].T))
            Q = V[:, np.argsort(w)[::-1][:3]]
            xhat = _ar_each(y17 @ Q, t, h)
            out["pca"][r] = (Q @ xhat)[[ns_mats.index(m) for m in mats]]
    return out


def errors(Y: pd.DataFrame, fc: dict[str, np.ndarray], origins: list[int], h: int, mats: list[int]) -> dict:
    actual = Y[mats].to_numpy()[np.array(origins) + h]
    return {m: actual - f for m, f in fc.items()}


def stats(e: np.ndarray, lags: list[int]) -> dict:
    e = e[np.isfinite(e)]
    if e.size == 0:
        return {}
    r = acf(e, nlags=max(lags), fft=False)
    return {"mean": float(e.mean()), "sd": float(e.std(ddof=1)), "rmse": float(np.sqrt((e ** 2).mean())),
            **{f"rho{k}": float(r[k]) for k in lags}}


def diebold_mariano(e1: np.ndarray, e2: np.ndarray, lags: int) -> float:
    """DM statistic for equal mean squared error; negative favours the first model. Bartlett (Newey-West) long-run
    variance with the given number of lags."""
    d = e1 ** 2 - e2 ** 2
    n = d.size
    u = d - d.mean()
    lrv = u @ u / n
    for j in range(1, lags + 1):
        lrv += 2 * (1 - j / (lags + 1)) * (u[j:] @ u[:-j]) / n
    return float(d.mean() / np.sqrt(lrv / n))
