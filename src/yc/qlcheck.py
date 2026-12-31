"""Independent check of the forward-rate arithmetic with QuantLib.

QuantLib's ZeroCurve is built from one month's zero yields (continuously compounded) on a 30/360 calendar whose
reference date is the first of a month, so k months is exactly k / 12 years and QuantLib's forwardRate can be
compared with forecast.forward to rounding error.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import QuantLib as ql


def check(Y: pd.DataFrame, row: int, pairs: list[tuple[int, int]]) -> dict:
    today = ql.Date(1, 1, 2001)
    ql.Settings.instance().evaluationDate = today
    dc = ql.Thirty360(ql.Thirty360.BondBasis)
    mats = [int(m) for m in Y.columns]
    dates = [today] + [today + ql.Period(m, ql.Months) for m in mats]
    zeros = Y.iloc[row].to_numpy() / 100
    curve = ql.ZeroCurve(dates, [float(zeros[0])] + [float(z) for z in zeros], dc, ql.NullCalendar(),
                         ql.Linear(), ql.Continuous)
    diffs, df_diffs = [], []
    for start, length in pairs:
        d1, d2 = today + ql.Period(start, ql.Months), today + ql.Period(start + length, ql.Months)
        q = curve.forwardRate(d1, d2, dc, ql.Continuous).rate() * 100
        y1, y2 = Y.iloc[row][start], Y.iloc[row][start + length]
        mine = ((start + length) * y2 - start * y1) / length
        diffs.append(abs(q - mine))
        df_diffs.append(abs(curve.discount(d2) - np.exp(-y2 / 100 * (start + length) / 12)))
    return {"max_abs_diff": float(max(diffs)), "max_df_diff": float(max(df_diffs)), "n": len(pairs)}
