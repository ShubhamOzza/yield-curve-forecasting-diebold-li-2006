"""Write paper/targets.json from the text of Diebold and Li (2006), so no paper number is typed by hand.

Reads paper/diebold_li.txt (pypdf extraction of the authors' posted PDF, "=== page N" markers; not committed).
Printed journal page = PDF page + 336.

    python tools/extract_targets.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TXT = (ROOT / "paper" / "diebold_li.txt").read_text(encoding="utf-8")
NUM = r"(?:/C0)?\d+\.\d+(?:/C3)?"


def num(s: str) -> float:
    return float(s.replace("/C3", "").replace("/C0", "-"))


def page_text(pdf_page: int) -> str:
    return TXT.split(f"=== page {pdf_page}\n")[1].split("=== page")[0]


def rows(block: str, label: str, n: int) -> list[list[float]]:
    out = []
    for line in block.splitlines():
        m = re.match(rf"^{label}\s+((?:{NUM}\s*){{{n}}})$", line.strip())
        if m:
            out.append([num(x) for x in re.findall(NUM, m.group(1))])
    return out


def table1() -> dict:
    b = page_text(9)
    b = b[b.index("Table 1"):b.index("Note:")]
    cols = ["mean", "sd", "min", "max", "rho1", "rho12", "rho30"]
    out = {}
    for line in b.splitlines():
        m = re.match(rf"^(\d+|Slope|Curvature)(?: \(level\))?\s+((?:{NUM}\s*){{7}})$", line.strip())
        if m:
            out[m.group(1).lower()] = dict(zip(cols, [num(x) for x in re.findall(NUM, m.group(2))]))
    assert len(out) == 19, len(out)
    return {"where": "Table 1, p.345", "rows": out}


def table2() -> dict:
    b = page_text(13)
    b = b[b.index("Table 2"):b.index("Note:")]
    cols = ["mean", "sd", "min", "max", "mae", "rmse", "rho1", "rho12", "rho30"]
    out = {}
    for line in b.splitlines():
        m = re.match(rf"^(\d+)\s+((?:{NUM}\s*){{9}})$", line.strip())
        if m:
            out[m.group(1)] = dict(zip(cols, [num(x) for x in re.findall(NUM, m.group(2))]))
    assert len(out) == 17, len(out)
    return {"where": "Table 2, p.349", "rows": out}


def table3() -> dict:
    b = page_text(15)
    b = b[b.index("Table 3"):b.index("Note:")]
    cols = ["mean", "sd", "min", "max", "rho1", "rho12", "rho30", "adf"]
    out = {}
    for i, line in enumerate(l for l in b.splitlines() if l.startswith("^b")):
        vals = re.findall(NUM, line)
        out[f"beta{i + 1}"] = dict(zip(cols, [num(x) for x in vals[-8:]]))
    assert len(out) == 3
    return {"where": "Table 3, p.351", "rows": out}


MODELS = ["Nelson–Siegel with AR(1) factor dynamics", "Nelson–Siegel with VAR(1) factor dynamics", "Random walk",
          "Slope regression", "Fama–Bliss forward rate regression", "Cochrane–Piazzesi forward curve regression",
          "Univariate AR(1)s on yield levels", "VAR(1) on yield levels", "VAR(1) on yield changes",
          "ECM(1) with one common trend", "ECM(1) with two common trends",
          "Direct regression on three AR(1) principal components"]
KEYS = ["ns_ar", "ns_var", "rw", "slope", "fb", "cp", "ar_yields", "var_levels", "var_changes", "ecm1", "ecm2", "pca"]
MAT = {"3 months": 3, "1 year": 12, "3 years": 36, "5 years": 60, "10 years": 120}


def forecast_table(pages: list[int], title: str, h: int, where: str) -> dict:
    b = "".join(page_text(p) for p in pages)
    b = b[b.index(title):]
    b = b[:b.index("Note: We present the results")]
    lines = [l.strip() for l in b.splitlines()]
    out, model = {}, None
    for line in lines:
        if line in MODELS:
            model = KEYS[MODELS.index(line)]
            out[model] = {}
            continue
        m = re.match(r"^(3 months|1 year|3 years|5 years|10 years)\s+(.*)$", line)
        if m and model:
            vals = m.group(2).split()
            if vals[0] == "NA":
                continue
            v = [num(x) for x in vals]
            out[model][str(MAT[m.group(1)])] = {"mean": v[0], "sd": v[1], "rmse": v[2]}
    return {"where": where, "horizon": h, "models": out}


def table7() -> dict:
    b = page_text(24)
    b = b[b.index("Table 7"):b.index("Note:")]
    out = {}
    for line in b.splitlines():
        m = re.match(rf"^(3 months|1 year|3 years|5 years|10 years)\s+((?:{NUM}\s*){{4}})$", line.strip())
        if m:
            raw = re.findall(NUM, m.group(2))
            v = [num(x) for x in raw]
            out[str(MAT[m.group(1)])] = {"h1_rw": v[0], "h1_fb": v[1], "h12_rw": v[2], "h12_fb": v[3],
                                         "h12_rw_sig10": "/C3" in raw[2], "h12_fb_sig10": "/C3" in raw[3]}
    assert len(out) == 5
    return {"where": "Table 7, p.360: Diebold-Mariano statistics, negative favours Nelson-Siegel AR(1); "
                     "asterisk = significant at 10%", "rows": out}


def main() -> None:
    t = {"source": "Diebold, F. X. and Li, C. (2006). Forecasting the term structure of government bond yields. "
                   "Journal of Econometrics 130(2), 337-364. Page numbers are journal pages.",
         "lambda": {"value": 0.0609, "peak_months": 30, "where": "p.347: lambda that maximizes the curvature loading at exactly 30 months"},
         "slope_identity": {"b2": -0.78, "b3": 0.06, "where": "p.341: y(120) - y(3) = -0.78 b2 + 0.06 b3"},
         "curvature_identity": {"b2": 0.00053, "b3": 0.37, "where": "p.342: 2y(24) - y(3) - y(120) = 0.00053 b2 + 0.37 b3"},
         "factor_corr": {"level": 0.97, "slope": -0.99, "curvature": 0.99,
                         "where": "p.348: correlations of the factors with the empirical level, slope and curvature"},
         "adf_crit": {"1%": -3.4518, "5%": -2.8704, "10%": -2.5714, "where": "p.350, footnote 10 (MacKinnon, SIC lags)"},
         "sample": {"start": "1985-01", "end": "2000-12", "oos_start": "1994-01",
                    "maturities": [3, 6, 9, 12, 15, 18, 21, 24, 30, 36, 48, 60, 72, 84, 96, 108, 120],
                    "where": "p.344 (data) and p.353 (recursive forecasts from 1994:1)"},
         "table1": table1(), "table2": table2(), "table3": table3(),
         "table4": forecast_table([17, 18], "Table 4", 1, "Table 4, pp.353-354"),
         "table5": forecast_table([18, 19], "Table 5", 6, "Table 5, pp.354-355"),
         "table6": forecast_table([20, 21], "Table 6", 12, "Table 6, pp.356-357"),
         "table7": table7(),
         "notes": ["The paper's data are unsmoothed Fama-Bliss zero yields from CRSP (licensed); this replication uses "
                   "Liu and Wu (2021) zero yields, also built from CRSP Treasury quotes, which are public."]}
    for k in ("table4", "table5", "table6"):
        n = {m: len(v) for m, v in t[k]["models"].items()}
        print(k, n)
    (ROOT / "paper" / "targets.json").write_text(json.dumps(t, indent=1, ensure_ascii=False), encoding="utf-8")
    print("wrote paper/targets.json")


if __name__ == "__main__":
    main()
