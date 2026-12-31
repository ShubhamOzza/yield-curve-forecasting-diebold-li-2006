"""Figures, all drawn from the run's own data (static PNGs, white surface, palette from vizstyle)."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

from . import vizstyle as V
from .config import ROOT
from .ns import loadings

FIG = ROOT / "figures"
MLAB = {3: "3m", 12: "1y", 36: "3y", 60: "5y", 120: "10y"}


def _save(fig, name):
    FIG.mkdir(exist_ok=True)
    fig.savefig(FIG / name)
    plt.close(fig)


def yields(d):
    Y = d["Yall"]
    t = Y.index.to_timestamp()
    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.axvspan(d["Y"].index[0].to_timestamp(), d["Y"].index[-1].to_timestamp(), color=V.GRID, alpha=0.6, lw=0)
    for m, c, lab in ((3, V.SERIES[0], "3 months"), (24, V.SERIES[1], "2 years"), (120, V.SERIES[2], "10 years")):
        ax.plot(t, Y[m], color=c, lw=1.6, label=lab)
    ax.text(d["Y"].index[0].to_timestamp(), ax.get_ylim()[1] * 0.97, "  paper's sample", va="top", color=V.INK_2, fontsize=8.5)
    ax.set_ylabel("Zero yield, %")
    ax.set_title("Treasury zero yields, Liu-Wu data, 1985 to 2025")
    ax.legend(ncol=3, loc="upper right")
    _save(fig, "fig1_yields.png")


def loading_curves(d):
    lam, peak = d["lam"], d["res"]["lambda"]["peak_months"]
    tau = np.linspace(1, 120, 400)
    Lm = loadings(tau, lam)
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    for j, (c, lab) in enumerate(zip(V.SERIES, ("level, beta 1", "slope, beta 2", "curvature, beta 3"))):
        ax.plot(tau, Lm[:, j], color=c, label=lab)
    ax.axvline(peak, color=V.NEUTRAL, lw=1, ls="--")
    ax.annotate(f"curvature peaks at {peak:.1f} months", (peak, loadings([peak], lam)[0, 2]), xytext=(peak + 14, 0.06),
                color=V.INK_2, fontsize=8.5, arrowprops={"arrowstyle": "-", "color": V.NEUTRAL})
    ax.set_xlabel("Maturity, months")
    ax.set_ylabel("Loading")
    ax.set_title(f"Nelson-Siegel loadings at lambda = {lam}")
    ax.legend(loc="center right")
    _save(fig, "fig2_loadings.png")


def factors(d):
    B, emp = d["B"], d["emp"]
    t = B.index.to_timestamp()
    z = lambda s: (s - s.mean()) / s.std()
    fig, axes = plt.subplots(3, 1, figsize=(9, 6.6), sharex=True)
    pairs = (("beta1", "level", 1, "Level: beta 1 and the 10-year yield"),
             ("beta2", "slope", -1, "Slope: minus beta 2 and the 10-year minus 3-month spread"),
             ("beta3", "curvature", 1, "Curvature: beta 3 and 2 x 2-year - 3-month - 10-year"))
    for ax, (b, e, sgn, title) in zip(axes, pairs):
        ax.plot(t, z(sgn * B[b]), color=V.SERIES[0], lw=1.6, label="Nelson-Siegel factor")
        ax.plot(t, z(emp[e]), color=V.SERIES[1], lw=1.2, label="empirical proxy")
        r = d["res"]["factor_corr"][e]
        ax.set_title(f"{title} (correlation of beta and proxy {r:.2f})", loc="left", fontsize=10)
        ax.set_ylabel("Standardised")
    axes[0].legend(ncol=2, loc="upper right")
    _save(fig, "fig3_factors.png")


def fits(d):
    Y, B, lam, fm = d["Y"], d["B"], d["lam"], d["res"]["fit_months"]
    mats = np.array(d["cfg"]["data"]["maturities"])
    tau = np.linspace(1, 120, 300)
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.3), sharey=False)
    for ax, key in zip(axes, ("best", "median", "worst")):
        p = fm[key]
        b = B.loc[p].to_numpy()
        ax.plot(tau, loadings(tau, lam) @ b, color=V.SERIES[0], label="fitted curve")
        ax.plot(mats, Y.loc[p, mats], "o", ms=4.5, color=V.SERIES[1], mec="white", mew=0.8, label="yields")
        e = Y.loc[p, mats].to_numpy() - loadings(mats, lam) @ b
        ax.set_title(f"{key.capitalize()} fit, {p} (RMSE {np.sqrt((e ** 2).mean()):.3f})", fontsize=9.5)
        ax.set_xlabel("Maturity, months")
    axes[0].set_ylabel("Yield, %")
    axes[0].legend(loc="lower right")
    _save(fig, "fig4_fits.png")


def rmse_heat(d):
    w, tg, cfg = d["win"]["targets"], d["tg"], d["cfg"]
    models, mats = cfg["forecast"]["models"], cfg["forecast"]["maturities"]
    def ratio(src):
        M = np.full((len(models), len(mats)), np.nan)
        for i, m in enumerate(models):
            for j, mt in enumerate(mats):
                if src == "mine":
                    s, r = w["12"]["stats"][m][str(mt)], w["12"]["stats"]["rw"][str(mt)]
                    M[i, j] = s["rmse"] / r["rmse"] if s else np.nan
                else:
                    c = tg["table6"]["models"].get(m, {}).get(str(mt))
                    M[i, j] = c["rmse"] / tg["table6"]["models"]["rw"][str(mt)]["rmse"] if c else np.nan
        return M
    cmap = LinearSegmentedColormap.from_list("div", [V.SERIES[0], "#f2f2f2", V.SERIES[1]])
    norm = TwoSlopeNorm(vmin=0.5, vcenter=1.0, vmax=1.6)
    fig, axes = plt.subplots(1, 2, figsize=(10, 5.2), sharey=True)
    from .run_all import NAMES
    for ax, src, title in zip(axes, ("paper", "mine"), ("Paper, Table 6", "This replication, paper's window")):
        M = ratio(src)
        ax.imshow(M, cmap=cmap, norm=norm, aspect="auto")
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                if np.isfinite(M[i, j]):
                    ax.text(j, i, f"{M[i, j]:.2f}", ha="center", va="center", fontsize=8, color=V.INK)
        ax.set_xticks(range(len(mats)), [MLAB[m] for m in mats])
        ax.set_yticks(range(len(models)), [NAMES[m] for m in models])
        ax.set_title(title)
        ax.grid(False)
    fig.suptitle("12-month-ahead RMSE relative to the random walk (below 1 = better)", fontsize=11, color=V.INK)
    _save(fig, "fig5_rmse_ratio_h12.png")


def ns_vs_rw(d):
    tg, cfg = d["tg"], d["cfg"]
    mats = cfg["forecast"]["maturities"]
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.4), sharey=True)
    for ax, (h, key) in zip(axes, (("1", "table4"), ("6", "table5"), ("12", "table6"))):
        p = [tg[key]["models"]["ns_ar"][str(m)]["rmse"] / tg[key]["models"]["rw"][str(m)]["rmse"] for m in mats]
        ax.plot(range(5), p, "o-", color=V.NEUTRAL, label="paper")
        for wname, c, lab in (("registered", V.SERIES[0], "mine, registered window"),
                              ("targets", V.SERIES[1], "mine, paper's window")):
            s = d["win"][wname][h]["stats"]
            ax.plot(range(5), [s["ns_ar"][str(m)]["rmse"] / s["rw"][str(m)]["rmse"] for m in mats], "o-", color=c,
                    label=lab, ms=5)
        ax.axhline(1, color=V.INK_2, lw=0.8)
        ax.set_xticks(range(5), [MLAB[m] for m in mats])
        ax.set_title(f"{h} month{'s' if h != '1' else ''} ahead")
    axes[0].set_ylabel("NS-AR RMSE / random walk RMSE")
    axes[0].legend(loc="lower left", fontsize=8)
    _save(fig, "fig6_ns_vs_rw.png")


def extension(d):
    w = d["ext"]["targets"]["12"]
    E, mats = w["_errors"], d["cfg"]["forecast"]["maturities"]
    import pandas as pd
    t = pd.PeriodIndex(w["_targets"], freq="M").to_timestamp()
    fig, ax = plt.subplots(figsize=(9, 3.8))
    cols = V.ramp(5)
    ends = []
    for j, m in enumerate(mats):
        cum = np.cumsum(E["rw"][:, j] ** 2 - E["ns_ar"][:, j] ** 2)
        ax.plot(t, cum, color=cols[j], lw=1.6)
        ends.append([cum[-1], MLAB[m]])
    gap = 0.05 * (ax.get_ylim()[1] - ax.get_ylim()[0])
    ends.sort()
    for k in range(1, len(ends)):
        ends[k][0] = max(ends[k][0], ends[k - 1][0] + gap)
    for y, lab in ends:
        ax.text(t[-1], y, f" {lab}", va="center", color=V.INK_2, fontsize=8.5)
    ax.axhline(0, color=V.INK_2, lw=0.8)
    ax.set_ylabel("Cumulative (RW error squared - NS error squared)")
    ax.set_title("After the paper: 12-month-ahead forecasts, 2001 to 2025 (rising = Nelson-Siegel ahead)")
    _save(fig, "fig7_extension.png")


def lam_curve(d):
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    ax.plot(d["grid"], d["sse"], color=V.SERIES[0])
    for x, lab, c in ((d["lam"], "paper, 0.0609", V.SERIES[1]), (d["lam_best"], f"best fit, {d['lam_best']:.4f}", V.SERIES[2])):
        ax.axvline(x, color=c, lw=1.2, ls="--")
        ax.text(x, ax.get_ylim()[1], f" {lab}", va="top", color=V.INK_2, fontsize=8.5, rotation=90)
    ax.set_xlabel("lambda")
    ax.set_ylabel("Sum of squared residuals, 1985-2000")
    ax.set_title("Fit of the Nelson-Siegel curve across lambda")
    _save(fig, "fig8_lambda.png")


def make_all(d: dict) -> None:
    V.apply()
    for f in (yields, loading_curves, factors, fits, rmse_heat, ns_vs_rw, extension, lam_curve):
        f(d)
