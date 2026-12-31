"""One run: Tables 1 to 7, the 2001-2025 extension, the lambda check, the GSW and QuantLib cross-checks, the claims,
reports/results.json and the figures.

    PYTHONPATH=src python -m yc.run_all
"""
from __future__ import annotations

import json
import time

import numpy as np
import pandas as pd

from . import data, figures, ns, qlcheck
from . import forecast as F
from .config import ROOT, load_config, load_targets

REPORTS = ROOT / "reports"
NAMES = {"ns_ar": "Nelson-Siegel, AR(1) factors", "ns_var": "Nelson-Siegel, VAR(1) factors", "rw": "Random walk",
         "slope": "Slope regression", "fb": "Fama-Bliss forward regression", "cp": "Cochrane-Piazzesi regression",
         "ar_yields": "AR(1) on yields", "var_levels": "VAR(1) on yield levels", "var_changes": "VAR(1) on yield changes",
         "ecm1": "ECM, one common trend", "ecm2": "ECM, two common trends", "pca": "AR(1) principal components"}
MLAB = {3: "3m", 12: "1y", 36: "3y", 60: "5y", 120: "10y"}


def _r(x):
    if isinstance(x, (np.floating, np.integer)):
        return x.item()
    if isinstance(x, np.bool_):
        return bool(x)
    raise TypeError(type(x))


def origins(idx: pd.PeriodIndex, first: str, last: str, h: int, by: str) -> list[int]:
    """Forecast origins (row positions). by='origins': origins first..last-h; by='targets': targets first..last."""
    pos = {str(p): i for i, p in enumerate(idx)}
    a, b = pos[first], pos[last]
    return list(range(a, b - h + 1)) if by == "origins" else list(range(a - h, b - h + 1))


def run_window(Y, B, lam, first, last, by, cfg, models) -> dict:
    fcfg, mats = cfg["forecast"], cfg["forecast"]["maturities"]
    out = {}
    for h in fcfg["horizons"]:
        org = origins(Y.index, first, last, h, by)
        fc = F.forecasts(Y, B, lam, org, h, mats, cfg["data"]["maturities"], models)
        E = F.errors(Y, fc, org, h, mats)
        lags = fcfg["error_acf"][h]
        st = {m: {str(mt): F.stats(E[m][:, j], lags) for j, mt in enumerate(mats)} for m in models}
        dm = {}
        for other in fcfg["dm"]["against"]:
            if other in models:
                dm[other] = {str(mt): F.diebold_mariano(E["ns_ar"][:, j], E[other][:, j], h - 1)
                             for j, mt in enumerate(mats)}
        out[str(h)] = {"n": len(org), "first_origin": str(Y.index[org[0]]), "last_origin": str(Y.index[org[-1]]),
                       "first_target": str(Y.index[org[0] + h]), "last_target": str(Y.index[org[-1] + h]),
                       "stats": st, "dm": dm, "_errors": E, "_targets": [str(Y.index[o + h]) for o in org]}
    return out


def fc_claims(w: dict, cfg: dict) -> dict:
    c, mats = cfg["claims"], [str(m) for m in cfg["forecast"]["maturities"]]
    s1, s12 = w["1"]["stats"], w["12"]["stats"]
    rmse = lambda s, m, mt: s[m][mt].get("rmse", np.inf)
    ratio1 = [rmse(s1, "ns_ar", mt) / rmse(s1, "rw", mt) for mt in mats]
    best = [min((rmse(s12, m, mt), m) for m in s12)[1] for mt in mats]
    dm = [w["12"]["dm"]["rw"][mt] for mt in mats]
    crit = cfg["forecast"]["dm"]["crit_10pct"]
    return {
        "h1_ns_vs_rw": {"pass": max(ratio1) <= c["h1_ns_vs_rw_ratio_max"], "value": max(ratio1)},
        "h12_ns_beats_rw_all": {"pass": all(rmse(s12, "ns_ar", mt) < rmse(s12, "rw", mt) for mt in mats),
                                "value": sum(rmse(s12, "ns_ar", mt) < rmse(s12, "rw", mt) for mt in mats)},
        "h12_ns_best_all": {"pass": all(b == "ns_ar" for b in best), "value": sum(b == "ns_ar" for b in best),
                            "best": best},
        "h12_ns_var_worse": {"pass": all(rmse(s12, "ns_var", mt) > rmse(s12, "ns_ar", mt) for mt in mats),
                             "value": sum(rmse(s12, "ns_var", mt) > rmse(s12, "ns_ar", mt) for mt in mats)},
        "h12_dm_rw_sig": {"pass": sum(d < -crit for d in dm) >= c["h12_dm_rw_sig_min"],
                          "value": sum(d < -crit for d in dm)},
    }


def rmse_share(w: dict, tg: dict, tol: float) -> tuple[float, int]:
    hits = n = 0
    for h, key in (("1", "table4"), ("6", "table5"), ("12", "table6")):
        for m, cells in tg[key]["models"].items():
            for mt, v in cells.items():
                mine = w[h]["stats"][m][mt]["rmse"]
                n += 1
                hits += abs(mine / v["rmse"] - 1) <= tol
    return hits / n, n


def fc_table(w: dict, tg: dict | None, h: str, key: str | None, models: list[str], mats: list[int]) -> dict:
    rows = []
    for m in models:
        row = {"Model": NAMES[m]}
        for mt in mats:
            s = w[h]["stats"][m][str(mt)]
            if not s:
                row[MLAB[mt]] = "n/a"
                continue
            cell = f"{s['rmse']:.3f}"
            if tg is not None and m in tg[key]["models"] and str(mt) in tg[key]["models"][m]:
                cell += f" ({tg[key]['models'][m][str(mt)]['rmse']:.3f})"
            row[MLAB[mt]] = cell
        rows.append(row)
    return {"columns": list(rows[0]), "rows": rows}


def ns_ar_variants(Y, B, lam, org, h, mats) -> dict:
    """Post hoc diagnostics for the NS-AR row: iterated one-step AR(1), and a direct regression fitted once on the
    whole evaluation sample (look-ahead; not a valid forecast)."""
    Bv, L5, y5 = B.to_numpy(), ns.loadings(mats, lam), Y[mats].to_numpy()
    T = org[-1] + h
    out = {}
    for kind in ("iterated", "full_sample_lookahead"):
        E = []
        for t in org:
            bf = []
            for j in range(3):
                if kind == "iterated":
                    X = np.column_stack([np.ones(t), Bv[:t, j]])
                    c, g = np.linalg.lstsq(X, Bv[1:t + 1, j], rcond=None)[0]
                    x = Bv[t, j]
                    for _ in range(h):
                        x = c + g * x
                else:
                    X = np.column_stack([np.ones(T + 1 - h), Bv[:T + 1 - h, j]])
                    c, g = np.linalg.lstsq(X, Bv[h:T + 1, j], rcond=None)[0]
                    x = c + g * Bv[t, j]
                bf.append(x)
            E.append(y5[t + h] - L5 @ np.array(bf))
        E = np.array(E)
        out[kind] = {str(m): {"mean": float(E[:, j].mean()), "rmse": float(np.sqrt((E[:, j] ** 2).mean()))}
                     for j, m in enumerate(mats)}
    return out


def main() -> None:
    t0 = time.time()
    cfg, tg = load_config(), load_targets()
    REPORTS.mkdir(exist_ok=True)
    mats17, lam = cfg["data"]["maturities"], cfg["model"]["lambda"]
    lags = cfg["model"]["acf_lags"]
    raw = data.liu_wu(cfg)
    Yall = raw.loc["1985-01":cfg["extension"]["oos_end"]]
    Y = Yall.loc[cfg["data"]["start"]:cfg["data"]["end"]]
    res: dict = {"data": {"source": "Liu and Wu (2021) monthly zero-coupon yields", "first": str(raw.index[0]),
                          "last": str(raw.index[-1]), "n_months": len(Y), "n_maturities": len(mats17),
                          "n_missing": int(Y[mats17].isna().sum().sum()), "panel_last": str(Yall.index[-1]),
                          "n_months_all": len(Yall)}}

    # Table 1: yields, empirical slope and curvature
    emp = ns.empirical(Y)
    t1 = {str(m): ns.describe(Y[m], lags) for m in mats17}
    t1["slope"], t1["curvature"] = ns.describe(emp["slope"], lags), ns.describe(emp["curvature"], lags)
    res["table1"] = t1
    d1 = {k: {s: t1[k][s] - tg["table1"]["rows"][k][s] for s in ("mean", "sd", "rho1")} for k in t1}
    res["table1_gap"] = {s: max(abs(d1[str(m)][s]) for m in mats17) for s in ("mean", "sd", "rho1")}

    # Section 3.1: lambda, loadings and the two identities
    L = ns.loadings([3, 24, 120], lam)
    res["lambda"] = {"value": lam, "peak_months": ns.curvature_peak(lam), "lambda_for_30": ns.lambda_for_peak(30.0),
                     "peak_loading": float(ns.loadings([ns.curvature_peak(lam)], lam)[0, 2])}
    res["identity"] = {"slope_b2": L[2, 1] - L[0, 1], "slope_b3": L[2, 2] - L[0, 2],
                       "curv_b2": 2 * L[1, 1] - L[0, 1] - L[2, 1], "curv_b3": 2 * L[1, 2] - L[0, 2] - L[2, 2]}

    # Tables 2 and 3
    B, resid = ns.fit(Y[mats17], lam)
    res["table2"] = {str(m): ns.describe_resid(resid[m], lags) for m in mats17}
    res["resid_rmse_mean"] = float(np.mean([res["table2"][str(m)]["rmse"] for m in mats17]))
    res["resid_rmse_mean_paper"] = float(np.mean([tg["table2"]["rows"][str(m)]["rmse"] for m in mats17]))
    res["table3"] = {k: {**ns.describe(B[k], lags), "adf": ns.adf(B[k], cfg["model"]["adf_regression"])["stat"],
                         "adf_lags": ns.adf(B[k], cfg["model"]["adf_regression"])["lags"]} for k in B}
    res["factor_corr"] = {"level": float(B["beta1"].corr(emp["level"])),
                          "slope": float(B["beta2"].corr(emp["slope"])),
                          "curvature": float(B["beta3"].corr(emp["curvature"]))}
    res["factor_pair_corr_max"] = float(B.corr().where(~np.eye(3, dtype=bool)).abs().max().max())
    rm = resid.pow(2).mean(axis=1).pow(0.5)
    res["worst_fit_maxabs"] = float(resid.loc[rm.idxmax()].abs().max())
    res["y1994"] = {str(m): float(Yall.loc["1994-12", m] - Yall.loc["1993-12", m]) for m in (3, 120)}
    res["fit_months"] = {"best": str(rm.idxmin()), "median": str(rm.sort_values().index[len(rm) // 2]),
                         "worst": str(rm.idxmax()), "best_rmse": rm.min(), "worst_rmse": rm.max()}

    # Tables 4 to 7: registered window (origins) and post hoc window (targets)
    Ball, _ = ns.fit(Yall[mats17], lam)
    models = cfg["forecast"]["models"]
    a, b = cfg["forecast"]["oos_start"], cfg["data"]["end"]
    win = {"registered": run_window(Yall, Ball, lam, a, b, "origins", cfg, models),
           "targets": run_window(Yall, Ball, lam, a, b, "targets", cfg, models)}
    ext = {"registered": run_window(Yall, Ball, lam, cfg["extension"]["oos_start"], cfg["extension"]["oos_end"],
                                    "origins", cfg, cfg["extension"]["models"]),
           "targets": run_window(Yall, Ball, lam, *cfg["post_hoc"]["extension_targets"], "targets", cfg,
                                 cfg["extension"]["models"])}

    org12 = origins(Yall.index, a, b, 12, "targets")
    res["ns_ar_variants"] = ns_ar_variants(Yall, Ball, lam, org12, 12, cfg["forecast"]["maturities"])

    # lambda by in-sample fit (robustness)
    lo, hi, step = cfg["model"]["lambda_grid"]
    grid = np.round(np.arange(lo, hi + step / 2, step), 6)
    sse = ns.sse_by_lambda(Y[mats17], grid)
    lam_best = float(grid[np.argmin(sse)])
    Bbest, _ = ns.fit(Yall[mats17], lam_best)
    rob = {}
    for wname, by in (("registered", "origins"), ("targets", "targets")):
        w = run_window(Yall, Bbest, lam_best, a, b, by, cfg, ["ns_ar", "rw"])
        rob[wname] = {h: {mt: w[h]["stats"]["ns_ar"][mt]["rmse"] for mt in w[h]["stats"]["ns_ar"]} for h in w}
    res["lambda_fit"] = {"best": lam_best, "peak_months": ns.curvature_peak(lam_best),
                         "sse_best": float(sse.min()), "sse_fixed": float(ns.sse_by_lambda(Y[mats17], np.array([lam]))[0]),
                         "rmse_ns_ar": rob}

    # GSW cross-check
    G = data.gsw(cfg)
    gsw = {}
    for name, (s, e) in {"1985-2000": (cfg["data"]["start"], cfg["data"]["end"]),
                         "2001-2025": ("2001-01", cfg["extension"]["oos_end"])}.items():
        rows = {}
        for m in G.columns:
            d = (Yall[m] - G[m]).loc[s:e].dropna()
            rows[str(m)] = {"n": len(d), "mean": d.mean(), "mad": d.abs().mean(), "max": d.abs().max(),
                            "corr": Yall[m].loc[s:e].corr(G[m].loc[s:e])}
        gsw[name] = rows
    res["gsw"] = gsw
    res["gsw_mad_max"] = max(r["mad"] for p in gsw.values() for r in p.values())
    res["gsw_corr_min"] = min(r["corr"] for p in gsw.values() for r in p.values())

    # QuantLib check of every forward rate the FB and CP regressions use
    pairs = sorted({(h, m) for h in cfg["forecast"]["horizons"] for m in cfg["forecast"]["maturities"]}
                   | {(12 * k, 12) for k in range(1, 10)})
    pos = {str(p): i for i, p in enumerate(Yall.index)}
    qc = {d: qlcheck.check(Yall, pos[d], pairs) for d in cfg["quantlib"]["dates"]}
    res["quantlib"] = {"dates": qc, "max_abs_diff": max(v["max_abs_diff"] for v in qc.values()),
                       "max_df_diff": max(v["max_df_diff"] for v in qc.values()), "n_pairs": len(pairs),
                       "pass": max(v["max_abs_diff"] for v in qc.values()) <= cfg["quantlib"]["tol"]}

    # claims
    c = cfg["claims"]
    t3 = tg["table3"]["rows"]
    crit5 = tg["adf_crit"]["5%"]
    cl = {
        "table1_mean_sd": {"pass": res["table1_gap"]["mean"] <= c["table1"]["mean_tol"]
                           and res["table1_gap"]["sd"] <= c["table1"]["sd_tol"],
                           "value": max(res["table1_gap"]["mean"], res["table1_gap"]["sd"])},
        "table1_rho1": {"pass": res["table1_gap"]["rho1"] <= c["table1"]["rho1_tol"], "value": res["table1_gap"]["rho1"]},
        "lambda_peak": {"pass": c["lambda_peak_months"][0] <= res["lambda"]["peak_months"] <= c["lambda_peak_months"][1],
                        "value": res["lambda"]["peak_months"]},
        "identities": {"pass": max(abs(res["identity"]["slope_b2"] - tg["slope_identity"]["b2"]),
                                   abs(res["identity"]["slope_b3"] - tg["slope_identity"]["b3"]),
                                   abs(res["identity"]["curv_b2"] - tg["curvature_identity"]["b2"]),
                                   abs(res["identity"]["curv_b3"] - tg["curvature_identity"]["b3"])) <= c["identity_tol"],
                       "value": max(abs(res["identity"]["slope_b2"] - tg["slope_identity"]["b2"]),
                                    abs(res["identity"]["slope_b3"] - tg["slope_identity"]["b3"]),
                                    abs(res["identity"]["curv_b2"] - tg["curvature_identity"]["b2"]),
                                    abs(res["identity"]["curv_b3"] - tg["curvature_identity"]["b3"]))},
        "factor_corr": {"pass": min(abs(v) for v in res["factor_corr"].values()) >= c["factor_corr_abs_min"]
                        and all(np.sign(res["factor_corr"][k]) == np.sign(tg["factor_corr"][k]) for k in res["factor_corr"]),
                        "value": min(abs(v) for v in res["factor_corr"].values())},
        "table3_means": {"pass": max(abs(res["table3"][k]["mean"] - t3[k]["mean"]) for k in t3) <= c["table3_mean_tol"],
                         "value": max(abs(res["table3"][k]["mean"] - t3[k]["mean"]) for k in t3)},
        "table3_rho1": {"pass": max(abs(res["table3"][k]["rho1"] - t3[k]["rho1"]) for k in t3) <= c["table3_rho1_tol"],
                        "value": max(abs(res["table3"][k]["rho1"] - t3[k]["rho1"]) for k in t3)},
        "adf_pattern": {"pass": all((res["table3"][f"beta{i}"]["adf"] < crit5) == c["adf"][f"beta{i}_reject_5pct"]
                                    for i in (1, 2, 3)),
                        "value": sum((res["table3"][f"beta{i}"]["adf"] < crit5) == c["adf"][f"beta{i}_reject_5pct"]
                                     for i in (1, 2, 3))},
        "residual_rmse": {"pass": res["resid_rmse_mean"] <= c["residual_rmse_mean_max"], "value": res["resid_rmse_mean"]},
    }
    cl.update(fc_claims(win["registered"], cfg))
    e12 = ext["registered"]["12"]["stats"]
    nbeat = sum(e12["ns_ar"][mt]["rmse"] < e12["rw"][mt]["rmse"] for mt in e12["ns_ar"])
    cl["extension_h12_beats_rw"] = {"pass": nbeat >= c["extension_h12_beats_rw_min"], "value": nbeat}
    ph = fc_claims(win["targets"], cfg)
    e12t = ext["targets"]["12"]["stats"]
    nbt = sum(e12t["ns_ar"][mt]["rmse"] < e12t["rw"][mt]["rmse"] for mt in e12t["ns_ar"])
    ph["extension_h12_beats_rw"] = {"pass": nbt >= c["extension_h12_beats_rw_min"], "value": nbt}
    res["claims"], res["claims_post_hoc"] = cl, ph
    res["n_claims"], res["n_pass"] = len(cl), sum(v["pass"] for v in cl.values())
    res["n_claims_ph"], res["n_pass_ph"] = len(ph), sum(v["pass"] for v in ph.values())
    res["n_pass_ph_fc_reg"] = sum(cl[k]["pass"] for k in ph)
    for wname in win:
        share, n = rmse_share(win[wname], tg, c["rmse_tol_rel"])
        res.setdefault("rmse_share", {})[wname] = share
    res["rmse_cells"] = n

    def strip(w):
        return {h: {k: v for k, v in d.items() if not k.startswith("_")} for h, d in w.items()}
    res["forecast"] = {k: strip(v) for k, v in win.items()}
    res["extension"] = {k: strip(v) for k, v in ext.items()}

    figures.make_all({"Yall": Yall, "Y": Y, "B": B, "resid": resid, "lam": lam, "emp": emp, "res": res, "tg": tg,
                      "grid": grid, "sse": sse, "lam_best": lam_best, "win": win, "ext": ext, "cfg": cfg, "G": G})
    tables_and_prose(res, tg, cfg)
    res["runtime_s"] = time.time() - t0
    (REPORTS / "results.json").write_text(json.dumps(res, indent=1, default=_r), encoding="utf-8")
    print(f"{res['n_pass']}/{res['n_claims']} registered claims; post hoc forecast window {res['n_pass_ph']}/{res['n_claims_ph']}"
          f"; {res['runtime_s']:.1f}s")
    for k, v in cl.items():
        print(f"  {k:24s} {v['pass']!s:5s} {v['value']}")
    for k, v in ph.items():
        print(f"  ph {k:21s} {v['pass']!s:5s} {v['value']}")


def tables_and_prose(res: dict, tg: dict, cfg: dict) -> None:
    mats17, mats = cfg["data"]["maturities"], cfg["forecast"]["maturities"]
    T: dict = {}
    rows = []
    for k in [str(m) for m in mats17] + ["slope", "curvature"]:
        p, m = tg["table1"]["rows"][k], res["table1"][k]
        rows.append({"Series": k if k in ("slope", "curvature") else f"{k} months", "Mean (paper)": f"{p['mean']:.3f}",
                     "Mean (mine)": f"{m['mean']:.3f}", "SD (paper)": f"{p['sd']:.3f}", "SD (mine)": f"{m['sd']:.3f}",
                     "rho(1) (paper)": f"{p['rho1']:.3f}", "rho(1) (mine)": f"{m['rho1']:.3f}",
                     "rho(12) (paper)": f"{p['rho12']:.3f}", "rho(12) (mine)": f"{m['rho12']:.3f}"})
    T["table1"] = {"columns": list(rows[0]), "rows": rows}
    rows = []
    for k in [str(m) for m in mats17]:
        p, m = tg["table2"]["rows"][k], res["table2"][k]
        rows.append({"Maturity": f"{k} months", "Mean (paper)": f"{p['mean']:.3f}", "Mean (mine)": f"{m['mean']:.3f}",
                     "RMSE (paper)": f"{p['rmse']:.3f}", "RMSE (mine)": f"{m['rmse']:.3f}",
                     "rho(1) (paper)": f"{p['rho1']:.3f}", "rho(1) (mine)": f"{m['rho1']:.3f}"})
    T["table2"] = {"columns": list(rows[0]), "rows": rows}
    rows = []
    for k in ("beta1", "beta2", "beta3"):
        p, m = tg["table3"]["rows"][k], res["table3"][k]
        for who, d in (("paper", p), ("mine", m)):
            rows.append({"Factor": k.replace("beta", "beta "), "Source": who, **{c: f"{d[s]:.3f}" for c, s in
                         (("Mean", "mean"), ("SD", "sd"), ("Min", "min"), ("Max", "max"), ("rho(1)", "rho1"),
                          ("rho(12)", "rho12"), ("rho(30)", "rho30"), ("ADF", "adf"))}})
    T["table3"] = {"columns": list(rows[0]), "rows": rows}
    for wname in ("registered", "targets"):
        for h, key in (("1", "table4"), ("6", "table5"), ("12", "table6")):
            T[f"rmse_{wname}_h{h}"] = fc_table(res["forecast"][wname], tg, h, key, cfg["forecast"]["models"], mats)
        rows = []
        for mt in mats:
            p = tg["table7"]["rows"][str(mt)]
            d = res["forecast"][wname]
            rows.append({"Maturity": MLAB[mt],
                         "h=1 vs RW": f"{d['1']['dm']['rw'][str(mt)]:.2f} ({p['h1_rw']:.2f})",
                         "h=1 vs FB": f"{d['1']['dm']['fb'][str(mt)]:.2f} ({p['h1_fb']:.2f})",
                         "h=12 vs RW": f"{d['12']['dm']['rw'][str(mt)]:.2f} ({p['h12_rw']:.2f})",
                         "h=12 vs FB": f"{d['12']['dm']['fb'][str(mt)]:.2f} ({p['h12_fb']:.2f})"})
        T[f"dm_{wname}"] = {"columns": list(rows[0]), "rows": rows}
    for wname in ("registered", "targets"):
        rows = []
        for h in ("1", "6", "12"):
            for m in cfg["extension"]["models"]:
                s = res["extension"][wname][h]["stats"][m]
                rows.append({"h": h, "Model": NAMES[m], **{MLAB[mt]: f"{s[str(mt)]['rmse']:.3f}" for mt in mats}})
        T[f"ext_{wname}"] = {"columns": list(rows[0]), "rows": rows}
        rows = []
        for h in ("1", "12"):
            d = res["extension"][wname][h]["dm"]
            for o in ("rw", "fb"):
                rows.append({"h": h, "Against": NAMES[o], **{MLAB[mt]: f"{d[o][str(mt)]:.2f}" for mt in mats}})
        T[f"ext_dm_{wname}"] = {"columns": list(rows[0]), "rows": rows}
    rows = []
    for per, d in res["gsw"].items():
        for m, v in d.items():
            rows.append({"Period": per, "Maturity": f"{int(m) // 12} years", "Months": v["n"],
                         "Mean gap": f"{v['mean']:+.3f}", "Mean abs gap": f"{v['mad']:.3f}",
                         "Max abs gap": f"{v['max']:.3f}", "Correlation": f"{v['corr']:.4f}"})
    T["gsw"] = {"columns": list(rows[0]), "rows": rows}
    lab = {"table1_mean_sd": "Table 1 means and SDs within 0.10 at all 17 maturities",
           "table1_rho1": "Table 1 rho(1) within 0.02 at all 17 maturities",
           "lambda_peak": "lambda = 0.0609 puts the curvature peak at 30 months",
           "identities": "Slope and curvature loading identities (pp.341-342) within 0.01",
           "factor_corr": "Each factor correlates with its empirical proxy at abs(r) >= 0.95, paper's sign",
           "table3_means": "Factor means within 0.25 of Table 3", "table3_rho1": "Factor rho(1) within 0.03 of Table 3",
           "adf_pattern": "ADF at 5%: beta 1 and beta 2 do not reject a unit root, beta 3 does",
           "residual_rmse": "Mean residual RMSE across maturities at most 0.10",
           "h1_ns_vs_rw": "h = 1: NS-AR RMSE within 5% of the random walk at all five maturities",
           "h12_ns_beats_rw_all": "h = 12: NS-AR beats the random walk at all five maturities",
           "h12_ns_best_all": "h = 12: NS-AR has the lowest RMSE of the twelve models at all five maturities",
           "h12_ns_var_worse": "h = 12: NS-VAR worse than NS-AR at all five maturities",
           "h12_dm_rw_sig": "h = 12: DM against the random walk significant at 10% at 3 or more maturities",
           "extension_h12_beats_rw": "2001-2025, h = 12: NS-AR beats the random walk at 3 or more maturities"}
    rows = []
    for k, v in res["claims"].items():
        p = res["claims_post_hoc"].get(k)
        rows.append({"Claim": lab[k], "Registered": "pass" if v["pass"] else "fail",
                     "Paper's window (post hoc)": ("pass" if p["pass"] else "fail") if p else "same"})
    T["claims"] = {"columns": list(rows[0]), "rows": rows}
    rows = []
    for name, src in (("Direct regression (the paper's method, my code)", None), ("Iterated one-step AR(1)", "iterated"),
                      ("Direct, fitted once on the whole sample (look-ahead)", "full_sample_lookahead")):
        for stat in ("mean", "rmse"):
            row = {"Version": name, "Statistic": "mean error" if stat == "mean" else "RMSE"}
            for mt in mats:
                v = (res["forecast"]["targets"]["12"]["stats"]["ns_ar"][str(mt)] if src is None
                     else res["ns_ar_variants"][src][str(mt)])[stat]
                row[MLAB[mt]] = f"{v:.3f}"
            rows.append(row)
    for stat in ("mean", "rmse"):
        rows.append({"Version": "Paper, Table 6", "Statistic": "mean error" if stat == "mean" else "RMSE",
                     **{MLAB[mt]: f"{tg['table6']['models']['ns_ar'][str(mt)][stat]:.3f}" for mt in mats}})
    T["ns_ar_variants"] = {"columns": list(rows[0]), "rows": rows}
    res["tables"] = T

    # values the prose refers to
    sm = lambda w, h, m, mt, k="rmse": res["forecast"][w][h]["stats"][m][str(mt)][k]
    P: dict = {"lam_peak": f"{res['lambda']['peak_months']:.1f}", "lam_30": f"{res['lambda']['lambda_for_30']:.4f}"}
    for w in ("registered", "targets"):
        P[f"ratio12_{w}"] = {str(mt): sm(w, "12", "ns_ar", mt) / sm(w, "12", "rw", mt) for mt in mats}
        P[f"beats12_{w}"] = sum(sm(w, "12", "ns_ar", mt) < sm(w, "12", "rw", mt) for mt in mats)
        P[f"best12_{w}"] = ", ".join(NAMES[b] for b in (res["claims"] if w == "registered" else res["claims_post_hoc"])
                                     ["h12_ns_best_all"]["best"])
        P[f"dm12_sig_{w}"] = sum(v < -cfg["forecast"]["dm"]["crit_10pct"] for v in res["forecast"][w]["12"]["dm"]["rw"].values())
        P[f"dm12_min_{w}"] = min(res["forecast"][w]["12"]["dm"]["rw"].values())
        P[f"rw_gap_{w}"] = max(abs(sm(w, h, "rw", mt) / tg[k]["models"]["rw"][str(mt)]["rmse"] - 1)
                               for h, k in (("1", "table4"), ("6", "table5"), ("12", "table6")) for mt in mats)
    P["rw12_3m_registered"] = sm("registered", "12", "rw", 3)
    P["rw12_3m_targets"] = sm("targets", "12", "rw", 3)
    P["ns_bias3"] = sm("targets", "12", "ns_ar", 3, "mean")
    P["ns_bias3_gap"] = P["ns_bias3"] - tg["table6"]["models"]["ns_ar"]["3"]["mean"]
    P["other_bias3_gap_max"] = max(abs(sm("targets", "12", m, 3, "mean") - tg["table6"]["models"][m]["3"]["mean"])
                                   for m in tg["table6"]["models"] if m != "ns_ar" and "3" in tg["table6"]["models"][m])
    P["ns_sd_gap_max"] = max(abs(sm("targets", "12", "ns_ar", mt, "sd") - tg["table6"]["models"]["ns_ar"][str(mt)]["sd"])
                             for mt in mats)
    for w in ("registered", "targets"):
        e = res["extension"][w]
        P[f"ext_worse_all_{w}"] = all(e[h]["stats"]["ns_ar"][str(mt)]["rmse"] > e[h]["stats"]["rw"][str(mt)]["rmse"]
                                      for h in e for mt in mats)
        P[f"ext_ratio12_{w}"] = {str(mt): e["12"]["stats"]["ns_ar"][str(mt)]["rmse"] / e["12"]["stats"]["rw"][str(mt)]["rmse"]
                                 for mt in mats}
        P[f"ext_dm_sig_{w}"] = {h: sum(v > cfg["forecast"]["dm"]["crit_10pct"] for v in e[h]["dm"]["rw"].values()) for h in e}
        P[f"ext_n12_{w}"] = e["12"]["n"]
    eb = res["extension"]["targets"]["12"]["stats"]
    P["ext_bias_ns_lo"] = min(eb["ns_ar"][str(mt)]["mean"] for mt in mats)
    P["ext_bias_ns_hi"] = max(eb["ns_ar"][str(mt)]["mean"] for mt in mats)
    P["ext_bias_rw_lo"] = min(eb["rw"][str(mt)]["mean"] for mt in mats)
    P["ext_bias_rw_hi"] = max(eb["rw"][str(mt)]["mean"] for mt in mats)
    P["ext_ratio12_min"] = min(P["ext_ratio12_targets"].values())
    P["ext_ratio12_max"] = max(P["ext_ratio12_targets"].values())
    P["ratio12_t_min"] = min(P["ratio12_targets"].values())
    P["ratio12_t_max"] = max(P["ratio12_targets"].values())
    P["lam_best_rmse_gap"] = max(abs(res["lambda_fit"]["rmse_ns_ar"]["targets"]["12"][str(mt)] - sm("targets", "12", "ns_ar", mt))
                                 for mt in mats)
    P["sse_gain"] = 1 - res["lambda_fit"]["sse_best"] / res["lambda_fit"]["sse_fixed"]
    lam = cfg["model"]["lambda"]
    P["loading_gap_30"] = res["lambda"]["peak_loading"] - float(ns.loadings([30.0], lam)[0, 2])
    P["paper_ratio12"] = {str(mt): tg["table6"]["models"]["ns_ar"][str(mt)]["rmse"] / tg["table6"]["models"]["rw"][str(mt)]["rmse"]
                          for mt in mats}
    gaps = []
    for m, cells in tg["table6"]["models"].items():
        if m in ("ns_ar", "ns_var", "rw"):
            continue
        for mt, v in cells.items():
            mine = sm("targets", "12", m, mt) / sm("targets", "12", "rw", mt)
            gaps.append(abs(mine - v["rmse"] / tg["table6"]["models"]["rw"][mt]["rmse"]))
    P["ratio_gap_other_max"] = max(gaps)
    P["ext_years"] = int(cfg["extension"]["oos_end"][:4]) - int(cfg["extension"]["oos_start"][:4]) + 1
    t6 = tg["table6"]["models"]
    P["paper_beats12"] = sum(t6["ns_ar"][str(mt)]["rmse"] < t6["rw"][str(mt)]["rmse"] for mt in mats)
    P["paper_best12"] = sum(min(t6, key=lambda m: t6[m].get(str(mt), {"rmse": np.inf})["rmse"]) == "ns_ar" for mt in mats)
    P["rmse_hits_targets"] = round(res["rmse_share"]["targets"] * res["rmse_cells"])
    P["rmse_hits_registered"] = round(res["rmse_share"]["registered"] * res["rmse_cells"])
    res["prose"] = P


if __name__ == "__main__":
    main()
