"""Download and parse the yield data: Liu-Wu monthly zero yields and the Fed's GSW zero curve.

Both files are cached in data/ (not committed). Liu and Wu (2021) build their yields from CRSP Treasury quotes, the
same source as the Fama-Bliss yields in the paper, so the raw file stays out of the repository and is downloaded here.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import requests

from .config import ROOT

DL = ROOT / "data" / "dl"
UA = {"User-Agent": "Mozilla/5.0"}


def _get(url: str, path: Path) -> Path:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        r = requests.get(url, headers=UA, timeout=120)
        r.raise_for_status()
        path.write_bytes(r.content)
    return path


def liu_wu(cfg: dict) -> pd.DataFrame:
    """All Liu-Wu maturities (1 to 360 months) by month, percent, continuously compounded."""
    path = _get(cfg["data"]["yields_url"], DL / "lw_monthly.xlsx")
    raw = pd.read_excel(path, sheet_name=0, header=None)
    head = int(raw.index[raw.iloc[:, 1].astype(str).str.strip().str.endswith(" m")][0])
    y = raw.iloc[head + 1:].copy()
    y = y[pd.to_numeric(y[0], errors="coerce").notna()]
    y.index = pd.PeriodIndex([pd.Period(f"{int(v) // 100}-{int(v) % 100:02d}", "M") for v in y[0]], freq="M")
    y = y.drop(columns=0)
    y.columns = [int(str(c).strip().split()[0]) for c in raw.iloc[head, 1:]]
    return y.apply(pd.to_numeric, errors="coerce").astype(float)


def gsw(cfg: dict) -> pd.DataFrame:
    """GSW zero-coupon yields at whole-year maturities, last business day of each month, percent."""
    path = _get(cfg["data"]["gsw_url"], DL / "feds200628.csv")
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    skip = next(i for i, line in enumerate(lines) if line.startswith("Date,"))
    d = pd.read_csv(path, skiprows=skip, na_values=["NA"], low_memory=False)
    d["Date"] = pd.to_datetime(d["Date"])
    cols = [f"SVENY{n:02d}" for n in cfg["data"]["gsw_maturities_years"]]
    d = d.set_index("Date")[cols].astype(float).sort_index()
    m = d.groupby(d.index.to_period("M")).last()
    m.columns = [12 * n for n in cfg["data"]["gsw_maturities_years"]]
    return m
