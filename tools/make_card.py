"""Write reports/card.json, the portfolio card, from results.json.

The text comes from tokens. The thumbnail draws the stored ratio of Nelson-Siegel to random-walk RMSE a year ahead,
by maturity, for the paper, my 1994-2000 rebuild and 2001-2025, so the card carries no typed number.

    python tools/make_card.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from render import load_context, render_text  # noqa: E402

DESC = ("Rebuilt Diebold and Li's Nelson-Siegel yield curve forecasts on public CRSP-based zero yields: level, slope "
        "and curvature factors, twelve forecasting models and Diebold-Mariano tests. The factors replicate Table 3, but "
        "a year ahead Nelson-Siegel beats the random walk at {{results.prose.beats12_targets}} of 5 maturities, never "
        "significantly, and from 2001 to {{config.extension.oos_end}} it loses at every maturity "
        "({{results.prose.ext_ratio12_min:.2f}} to {{results.prose.ext_ratio12_max:.2f}} times the random walk's RMSE). "
        "Cross-checked against the Fed's GSW curve and QuantLib. "
        "{{results.n_pass}} of {{results.n_claims}} pre-registered claims hold.")


def thumb(ctx: dict) -> str:
    P = ctx["results"]["prose"]
    mats = [str(m) for m in ctx["config"]["forecast"]["maturities"]]
    series = [(P["paper_ratio12"], "#9aa5b1", "4 3", "paper"), (P["ratio12_targets"], "#257de0", "", "1994-2000"),
              (P["ext_ratio12_targets"], "#f47230", "", "2001-2025")]
    vals = [s[0][m] for s in series for m in mats]
    lo, hi = min(vals + [1.0]) - 0.05, max(vals + [1.0]) + 0.05
    x = lambda i: 30 + i * 62  # noqa: E731
    y = lambda v: 140 - (v - lo) / (hi - lo) * 105  # noqa: E731
    parts = ['<svg viewBox="0 0 320 160" preserveAspectRatio="none">',
             '<text x="160" y="16" font-family="IBM Plex Mono,monospace" font-size="8.5" fill="rgba(20,30,20,.45)" '
             'text-anchor="middle">NELSON-SIEGEL RMSE / RANDOM WALK, 12M AHEAD</text>',
             f'<line x1="20" y1="{y(1.0):.1f}" x2="300" y2="{y(1.0):.1f}" stroke="rgba(20,30,20,.35)" stroke-width="1"/>']
    for vals_, col, dash, lab in series:
        d = " ".join(f"{'M' if i == 0 else 'L'}{x(i):.1f},{y(vals_[m]):.1f}" for i, m in enumerate(mats))
        parts.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="2"'
                     + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")
        parts.append(f'<text x="{x(4) + 4:.1f}" y="{y(vals_[mats[-1]]) + 3:.1f}" font-family="IBM Plex Mono,monospace" '
                     f'font-size="7.5" fill="{col}" text-anchor="end" dx="-6" dy="-6">{lab}</text>')
    labs = {"3": "3m", "12": "1y", "36": "3y", "60": "5y", "120": "10y"}
    for i, m in enumerate(mats):
        parts.append(f'<text x="{x(i):.1f}" y="154" font-family="IBM Plex Mono,monospace" font-size="7.5" '
                     f'fill="rgba(20,30,20,.55)" text-anchor="middle">{labs[m]}</text>')
    parts.append("</svg>")
    return "".join(parts)


if __name__ == "__main__":
    ctx = load_context(ROOT)
    card = {"tag": "Replication",
            "title": "Can Three Numbers Forecast the Yield Curve? Replicating Diebold and Li (2006)",
            "desc": render_text(DESC, ctx),
            "stack": ["Python", "statsmodels", "QuantLib", "Fed GSW"],
            "page": "projects/yield-curve-forecasting-diebold-li-2006.html",
            "thumb": thumb(ctx)}
    out = ROOT / "reports" / "card.json"
    out.write_text(json.dumps(card, indent=1, ensure_ascii=False), encoding="utf-8")
    print(out.relative_to(ROOT))
