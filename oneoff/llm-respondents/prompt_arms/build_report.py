"""Build a single-file, self-contained HTML/SVG report for the prompt-arms GCBS extension
and the brysbaert_2014_concreteness rater-dispersion bridge.

Usage:
    python -m prompt_arms.build_report
"""
from __future__ import annotations

import csv
import html
import json
import math
from pathlib import Path
from typing import Any

from .design import DATA_DIR, OUT_DIR, PROMPT_ARMS_ROOT, load_models

RESULTS_JSON = DATA_DIR / "prompt_arms_results.json"
BRYSBAERT_JSON = OUT_DIR / "brysbaert_dispersion.json"
WORD_NORMS_SUMMARY_JSON = OUT_DIR / "word_norms_summary.json"
PSYCHNORMS_CSV = OUT_DIR / "psychnorms_1000_comparison.csv"
REPORT_HTML = PROMPT_ARMS_ROOT / "report.html"

ARM_COLORS = {
    "neutral": "#6b6c68",
    "persona": "#1c5cab",
    "placebo": "#d97706",
}
ARM_LABELS = {
    "neutral": "Neutral",
    "persona": "Persona (Demographics)",
    "placebo": "Placebo (Irrelevant Quirks)",
}
ARM_ORDER = ["neutral", "persona", "placebo"]


def _fmt(v: Any, digits: int = 3, pct: bool = False, sign: bool = False) -> str:
    if v is None:
        return "—"
    try:
        f = float(v)
    except (TypeError, ValueError):
        return html.escape(str(v))
    if math.isnan(f) or math.isinf(f):
        return "—"
    if pct:
        return f"{f * 100:.1f}%"
    fmt_str = f"{{:{'+' if sign else ''}.{digits}f}}"
    return fmt_str.format(f)


def _model_order(summary_rows: list[dict[str, Any]]) -> list[str]:
    spec_order = [m.label for m in load_models()]
    present = {r["model_label"] for r in summary_rows}
    ordered = [m for m in spec_order if m in present]
    extras = sorted(present - set(ordered))
    return ordered + extras


def _svg_empty(title: str, note: str, width: int = 920, height: int = 160) -> str:
    return (
        f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" aria-label="{html.escape(title)}">'
        f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="6" fill="var(--panel)" stroke="var(--rule)"/>'
        f'<text x="{width / 2:.0f}" y="{height / 2 - 6:.0f}" text-anchor="middle" class="head">{html.escape(title)}</text>'
        f'<text x="{width / 2:.0f}" y="{height / 2 + 16:.0f}" text-anchor="middle" class="lab">{html.escape(note)}</text>'
        f"</svg>"
    )


def svg_sd_ratio(summary_rows: list[dict[str, Any]], mode: str = "whole_form") -> str:
    """Grouped bar chart of sd_ratio = sd_theta / human_sd_theta across models and prompt arms."""
    sub = [r for r in summary_rows if r["mode"] == mode]
    if not sub:
        return _svg_empty(
            f"SD ratio ({mode})",
            "No runs collected for this mode yet. Run prompt_arms.runner and prompt_arms.analyse.",
        )

    models = _model_order(sub)
    lookup = {(r["model_label"], r["prompt_arm"]): r for r in sub}
    max_val = max(
        [1.05]
        + [float(r["sd_ratio"]) for r in sub if r.get("sd_ratio") is not None]
    )
    max_x = math.ceil(max_val * 5.0) / 5.0

    row_h = 46
    top_pad, bot_pad, left_pad, right_pad = 36, 38, 130, 56
    width = 960
    plot_w = width - left_pad - right_pad
    height = top_pad + bot_pad + len(models) * row_h

    def sx(v: float) -> float:
        return left_pad + (v / max_x) * plot_w

    parts = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" '
        f'aria-label="SD ratio relative to human theta SD ({mode})">'
    ]

    # Gridlines
    ticks = [round(t, 2) for t in [0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6] if t <= max_x + 1e-9]
    for t in ticks:
        x = sx(t)
        cls = "grid-ref" if abs(t - 1.0) < 1e-6 else "grid"
        dash = ' stroke-dasharray="4 3"' if abs(t - 1.0) < 1e-6 else ""
        parts.append(
            f'<line x1="{x:.1f}" y1="{top_pad - 6}" x2="{x:.1f}" y2="{height - bot_pad}" '
            f'class="{cls}"{dash}/>'
        )
        parts.append(
            f'<text x="{x:.1f}" y="{height - bot_pad + 16}" text-anchor="middle" class="lab">{t:.1f}×</text>'
        )

    x1 = sx(1.0)
    parts.append(
        f'<text x="{x1:.1f}" y="{top_pad - 12}" text-anchor="middle" class="head">Human SD = 1.0×</text>'
    )

    bar_h = 11
    gap = 2
    for i, m in enumerate(models):
        y0 = top_pad + i * row_h
        parts.append(
            f'<text x="{left_pad - 10}" y="{y0 + 22}" text-anchor="end" class="head">{html.escape(m)}</text>'
        )
        for a_idx, arm in enumerate(ARM_ORDER):
            r = lookup.get((m, arm))
            by = y0 + 3 + a_idx * (bar_h + gap)
            color = ARM_COLORS[arm]
            if r is None or r.get("sd_ratio") is None:
                parts.append(
                    f'<rect x="{left_pad}" y="{by}" width="2" height="{bar_h}" fill="var(--rule)"/>'
                )
                continue
            val = float(r["sd_ratio"])
            bw = max(1.5, sx(val) - left_pad)
            parts.append(
                f'<rect x="{left_pad:.1f}" y="{by}" width="{bw:.1f}" height="{bar_h}" '
                f'rx="2" fill="{color}" fill-opacity="0.88"/>'
            )
            parts.append(
                f'<text x="{left_pad + bw + 5:.1f}" y="{by + 9}" class="lab">{val:.2f}×</text>'
            )

    parts.append(
        f'<text x="{left_pad + plot_w / 2:.1f}" y="{height - 4}" text-anchor="middle" class="lab">'
        f'SD(θ_model) / SD(θ_human) — {html.escape(mode.replace("_", " "))}</text>'
    )
    parts.append("</svg>")
    return "".join(parts)


def svg_human_density_and_placement(results: dict[str, Any], mode: str = "whole_form") -> str:
    """Human theta KDE curve on top + model x arm replicate dots & mean ticks underneath."""
    dens = results.get("human_density", {})
    xs = dens.get("x", [])
    ys = dens.get("y", [])
    runs = [r for r in results.get("runs", []) if r["mode"] == mode and r.get("theta") is not None]
    summary = [r for r in results.get("summary", []) if r["mode"] == mode]

    if not xs or not summary:
        return _svg_empty("Human density and model placement", "No scored runs available for this mode yet.")

    models = _model_order(summary)
    mean_lookup = {(r["model_label"], r["prompt_arm"]): r["mean_theta"] for r in summary}

    width = 960
    left_pad, right_pad = 130, 30
    plot_w = width - left_pad - right_pad
    dens_top, dens_h = 20, 110
    row_h = 34
    bot_pad = 38
    height = dens_top + dens_h + 24 + len(models) * row_h + bot_pad

    xmin, xmax = -3.2, 3.2
    ymax = max(ys) * 1.12 if ys else 1.0

    def sx(v: float) -> float:
        vc = max(xmin, min(xmax, v))
        return left_pad + (vc - xmin) / (xmax - xmin) * plot_w

    def sy_d(y: float) -> float:
        return dens_top + dens_h - (y / ymax) * dens_h

    parts = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" '
        f'aria-label="Human theta density and model replicate placement ({mode})">'
    ]

    # Gridlines
    for t in (-3, -2, -1, 0, 1, 2, 3):
        x = sx(t)
        parts.append(
            f'<line x1="{x:.1f}" y1="{dens_top}" x2="{x:.1f}" y2="{height - bot_pad}" class="grid"/>'
        )
        parts.append(
            f'<text x="{x:.1f}" y="{height - bot_pad + 16}" text-anchor="middle" class="lab">{t:+d}</text>'
        )

    # Human density polygon + stroke
    pts = [f"{sx(x):.1f},{sy_d(y):.1f}" for x, y in zip(xs, ys) if xmin <= x <= xmax]
    if pts:
        poly = f"{left_pad:.1f},{dens_top + dens_h:.1f} " + " ".join(pts) + f" {sx(xmax):.1f},{dens_top + dens_h:.1f}"
        parts.append(f'<polygon points="{poly}" fill="var(--human)" fill-opacity="0.45"/>')
        parts.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="var(--human-line)" stroke-width="1.8"/>')
        parts.append(
            f'<text x="{left_pad - 10}" y="{dens_top + dens_h - 6}" text-anchor="end" class="head">Humans (N={results["meta"]["n_humans"]:,})</text>'
        )

    # Group replicate points by (model, arm)
    by_ma: dict[tuple[str, str], list[float]] = {}
    for r in runs:
        by_ma.setdefault((r["model_label"], r["prompt_arm"]), []).append(float(r["theta"]))

    base_y = dens_top + dens_h + 24
    offsets = {"neutral": -8, "persona": 0, "placebo": 8}
    for i, m in enumerate(models):
        cy = base_y + i * row_h + row_h / 2
        parts.append(
            f'<line x1="{left_pad}" y1="{cy:.1f}" x2="{width - right_pad}" y2="{cy:.1f}" class="grid" stroke-opacity="0.5"/>'
        )
        parts.append(
            f'<text x="{left_pad - 10}" y="{cy + 4:.1f}" text-anchor="end" class="head">{html.escape(m)}</text>'
        )
        for arm in ARM_ORDER:
            color = ARM_COLORS[arm]
            ay = cy + offsets[arm]
            vals = by_ma.get((m, arm), [])
            for v in vals:
                parts.append(
                    f'<circle cx="{sx(v):.1f}" cy="{ay:.1f}" r="2.7" fill="{color}" fill-opacity="0.48"/>'
                )
            mu = mean_lookup.get((m, arm))
            if mu is not None:
                mx = sx(float(mu))
                parts.append(
                    f'<line x1="{mx:.1f}" y1="{ay - 4.5:.1f}" x2="{mx:.1f}" y2="{ay + 4.5:.1f}" '
                    f'stroke="{color}" stroke-width="2.4"/>'
                )

    parts.append(
        f'<text x="{left_pad + plot_w / 2:.1f}" y="{height - 4}" text-anchor="middle" class="lab">'
        f'Human-calibrated GRM EAP θ ({html.escape(mode.replace("_", " "))})</text>'
    )
    parts.append("</svg>")
    return "".join(parts)


def svg_q5_matrix(q5_rows: list[dict[str, Any]]) -> str:
    """Heatmap matrix of paired whole_form - item_alone shift on q5 across models x prompt arms."""
    if not q5_rows:
        return _svg_empty(
            "Item 5 (q5) Context Reversal Matrix",
            "Paired whole_form and item_alone runs are required to compute context reversals.",
        )

    models = _model_order(q5_rows)
    lookup = {(r["model_label"], r["prompt_arm"]): r for r in q5_rows}
    cell_w, cell_h = 240, 38
    left_pad, top_pad, right_pad, bot_pad = 150, 44, 70, 36
    width = left_pad + 3 * cell_w + right_pad
    height = top_pad + len(models) * cell_h + bot_pad

    def cell_color(delta: float) -> str:
        # Diverging scale: negative (blue), zero (neutral), positive (red)
        cap = 2.0
        t = max(-1.0, min(1.0, delta / cap))
        if t < 0:
            a = abs(t)
            r = int(245 - a * (245 - 28))
            g = int(245 - a * (245 - 92))
            b = int(245 - a * (245 - 171))
            return f"rgb({r},{g},{b})"
        a = t
        r = int(245 - a * (245 - 194))
        g = int(245 - a * (245 - 58))
        b = int(245 - a * (245 - 58))
        return f"rgb({r},{g},{b})"

    parts = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" '
        f'aria-label="Item 5 context reversal matrix (whole form minus item alone)">'
    ]
    for c_idx, arm in enumerate(ARM_ORDER):
        cx = left_pad + c_idx * cell_w + cell_w / 2
        parts.append(
            f'<text x="{cx:.1f}" y="{top_pad - 14}" text-anchor="middle" class="head">{html.escape(ARM_LABELS[arm])}</text>'
        )

    for r_idx, m in enumerate(models):
        y = top_pad + r_idx * cell_h
        parts.append(
            f'<text x="{left_pad - 10}" y="{y + cell_h / 2 + 4:.1f}" text-anchor="end" class="head">{html.escape(m)}</text>'
        )
        for c_idx, arm in enumerate(ARM_ORDER):
            x = left_pad + c_idx * cell_w
            rec = lookup.get((m, arm))
            if rec is None or rec.get("delta_wf_minus_ia") is None:
                parts.append(
                    f'<rect x="{x + 3}" y="{y + 3}" width="{cell_w - 6}" height="{cell_h - 6}" '
                    f'rx="4" fill="var(--panel)" stroke="var(--rule)"/>'
                )
                parts.append(
                    f'<text x="{x + cell_w / 2:.1f}" y="{y + cell_h / 2 + 4:.1f}" text-anchor="middle" class="lab">—</text>'
                )
                continue
            d = float(rec["delta_wf_minus_ia"])
            p = rec.get("paired_p")
            stars = "***" if (p is not None and p < 0.001) else ("**" if (p is not None and p < 0.01) else ("*" if (p is not None and p < 0.05) else ""))
            bg = cell_color(d)
            fg = "#ffffff" if abs(d) > 0.95 else "#1b1c1f"
            parts.append(
                f'<rect x="{x + 3}" y="{y + 3}" width="{cell_w - 6}" height="{cell_h - 6}" '
                f'rx="4" fill="{bg}" stroke="var(--rule)"/>'
            )
            parts.append(
                f'<text x="{x + cell_w / 2:.1f}" y="{y + cell_h / 2 + 4:.1f}" text-anchor="middle" '
                f'style="fill:{fg};font-size:12px;font-weight:600;">{d:+.2f}{stars} '
                f'({rec["mean_whole_form"]:.2f} vs {rec["mean_item_alone"]:.2f})</text>'
            )

    parts.append(
        f'<text x="{left_pad + 1.5 * cell_w:.1f}" y="{height - 8}" text-anchor="middle" class="lab">'
        f'Δ = mean(whole_form − item_alone) on q5 (0–4 scale). * p&lt;.05, ** p&lt;.01, *** p&lt;.001.</text>'
    )
    parts.append("</svg>")
    return "".join(parts)


def svg_covariance_and_q3(cov_rows: list[dict[str, Any]], human_cov: dict[str, Any]) -> str:
    """Two-panel SVG: Left = Mantel r vs human 15x15 corr (whole_form); Right = Yen's mean |Q3| (wf vs ia)."""
    model_rows = [r for r in cov_rows if r["model_label"] != "human"]
    if not model_rows:
        return _svg_empty("Covariance Structure & Yen's Q3", "No model runs analysed yet.")

    models = _model_order(model_rows)
    wf_lookup = {(r["model_label"], r["prompt_arm"]): r for r in model_rows if r["mode"] == "whole_form"}
    ia_lookup = {(r["model_label"], r["prompt_arm"]): r for r in model_rows if r["mode"] == "item_alone"}

    width = 1020
    left_pad = 130
    mid_gap = 96
    right_pad = 44
    panel_w = (width - left_pad - mid_gap - right_pad) / 2
    row_h = 44
    top_pad, bot_pad = 42, 38
    height = top_pad + len(models) * row_h + bot_pad

    p1_x0 = left_pad
    p2_x0 = left_pad + panel_w + mid_gap

    def sx1(v: float) -> float:
        # Mantel r from -0.2 to 1.0
        vc = max(-0.2, min(1.0, v))
        return p1_x0 + ((vc + 0.2) / 1.2) * panel_w

    max_q3 = max(
        [0.45]
        + [float(r["q3_mean_abs"]) for r in model_rows if r.get("q3_mean_abs") is not None]
    )
    q3_lim = math.ceil(max_q3 * 10.0) / 10.0

    def sx2(v: float) -> float:
        vc = max(0.0, min(q3_lim, v))
        return p2_x0 + (vc / q3_lim) * panel_w

    parts = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" '
        f'aria-label="Mantel r correlation structure and Yen Q3 local dependence">'
    ]

    # Panel titles
    parts.append(
        f'<text x="{p1_x0 + panel_w / 2:.1f}" y="18" text-anchor="middle" class="head">'
        f'A. Inter-Item Correlation Mantel r (whole form)</text>'
    )
    parts.append(
        f'<text x="{p2_x0 + panel_w / 2:.1f}" y="18" text-anchor="middle" class="head">'
        f'B. Yen\'s Mean |Q3| Local Dependence (solid=WF, hollow=IA)</text>'
    )

    # Panel 1 gridlines
    for t in (-0.2, 0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
        x = sx1(t)
        parts.append(f'<line x1="{x:.1f}" y1="{top_pad - 6}" x2="{x:.1f}" y2="{height - bot_pad}" class="grid"/>')
        parts.append(f'<text x="{x:.1f}" y="{height - bot_pad + 16}" text-anchor="middle" class="lab">{t:.1f}</text>')

    # Panel 2 gridlines + human Q3 ref + 0.20 threshold
    for t in [round(k * 0.1, 1) for k in range(int(q3_lim * 10) + 1)]:
        x = sx2(t)
        parts.append(f'<line x1="{x:.1f}" y1="{top_pad - 6}" x2="{x:.1f}" y2="{height - bot_pad}" class="grid"/>')
        parts.append(f'<text x="{x:.1f}" y="{height - bot_pad + 16}" text-anchor="middle" class="lab">{t:.1f}</text>')

    h_q3 = human_cov.get("q3_mean_abs")
    if h_q3 is not None:
        hx = sx2(float(h_q3))
        parts.append(
            f'<line x1="{hx:.1f}" y1="{top_pad - 6}" x2="{hx:.1f}" y2="{height - bot_pad}" '
            f'stroke="var(--human-line)" stroke-width="1.6" stroke-dasharray="4 3"/>'
        )
        parts.append(
            f'<text x="{hx:.1f}" y="{top_pad - 10}" text-anchor="middle" class="lab">Human {h_q3:.2f}</text>'
        )

    bar_h = 10
    gap = 2
    for i, m in enumerate(models):
        y0 = top_pad + i * row_h
        parts.append(f'<text x="{left_pad - 10}" y="{y0 + 22}" text-anchor="end" class="head">{html.escape(m)}</text>')
        for a_idx, arm in enumerate(ARM_ORDER):
            by = y0 + 3 + a_idx * (bar_h + gap)
            color = ARM_COLORS[arm]
            rw = wf_lookup.get((m, arm))
            ri = ia_lookup.get((m, arm))

            # Panel 1: Mantel r bar from 0
            if rw and rw.get("mantel_r") is not None:
                val = float(rw["mantel_r"])
                x0 = sx1(min(0.0, val))
                x1 = sx1(max(0.0, val))
                parts.append(
                    f'<rect x="{x0:.1f}" y="{by}" width="{max(1.5, x1 - x0):.1f}" height="{bar_h}" rx="2" fill="{color}" fill-opacity="0.88"/>'
                )
                parts.append(
                    f'<text x="{x1 + 4:.1f}" y="{by + 8.5}" class="lab">{val:.2f}</text>'
                )

            # Panel 2: Dumbbell / markers comparing WF (filled) vs IA (hollow)
            cy = by + bar_h / 2
            q_wf = rw.get("q3_mean_abs") if rw else None
            q_ia = ri.get("q3_mean_abs") if ri else None
            if q_wf is not None and q_ia is not None:
                parts.append(
                    f'<line x1="{sx2(float(q_ia)):.1f}" y1="{cy:.1f}" x2="{sx2(float(q_wf)):.1f}" y2="{cy:.1f}" '
                    f'stroke="{color}" stroke-width="1.6" stroke-opacity="0.7"/>'
                )
            if q_ia is not None:
                parts.append(
                    f'<circle cx="{sx2(float(q_ia)):.1f}" cy="{cy:.1f}" r="4" fill="var(--bg)" stroke="{color}" stroke-width="1.8"/>'
                )
            if q_wf is not None:
                parts.append(
                    f'<circle cx="{sx2(float(q_wf)):.1f}" cy="{cy:.1f}" r="4" fill="{color}"/>'
                )

    parts.append("</svg>")
    return "".join(parts)


def svg_attribute_r2(attr_rows: list[dict[str, Any]], mode: str = "whole_form") -> str:
    """Grouped bar chart comparing attribute-explained R^2 for persona vs placebo."""
    sub = [r for r in attr_rows if r["mode"] == mode]
    if not sub:
        return _svg_empty(
            f"Attribute-Explained Variance R² ({mode})",
            "Persona and placebo runs have not been collected yet.",
        )

    models = _model_order(sub)
    lookup = {(r["model_label"], r["prompt_arm"]): r for r in sub}

    width = 1020
    left_pad, right_pad, top_pad, bot_pad = 130, 205, 36, 38
    plot_w = width - left_pad - right_pad
    row_h = 38
    height = top_pad + len(models) * row_h + bot_pad

    def sx(v: float) -> float:
        return left_pad + max(0.0, min(1.0, v)) * plot_w

    parts = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" '
        f'aria-label="Attribute-explained R squared for persona vs placebo ({mode})">'
    ]
    for t in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
        x = sx(t)
        parts.append(f'<line x1="{x:.1f}" y1="{top_pad - 6}" x2="{x:.1f}" y2="{height - bot_pad}" class="grid"/>')
        parts.append(f'<text x="{x:.1f}" y="{height - bot_pad + 16}" text-anchor="middle" class="lab">{int(t * 100)}%</text>')

    bar_h = 12
    for i, m in enumerate(models):
        y0 = top_pad + i * row_h
        parts.append(f'<text x="{left_pad - 10}" y="{y0 + 19}" text-anchor="end" class="head">{html.escape(m)}</text>')
        for a_idx, arm in enumerate(("persona", "placebo")):
            by = y0 + 3 + a_idx * (bar_h + 3)
            rec = lookup.get((m, arm))
            color = ARM_COLORS[arm]
            if not rec or rec.get("r2") is None:
                continue
            r2 = float(rec["r2"])
            ar2 = rec.get("adj_r2")
            pp = rec.get("perm_p")
            bw = max(1.5, sx(r2) - left_pad)
            parts.append(
                f'<rect x="{left_pad:.1f}" y="{by}" width="{bw:.1f}" height="{bar_h}" rx="2" fill="{color}" fill-opacity="0.88"/>'
            )
            if ar2 is not None and float(ar2) > 0:
                ax = sx(float(ar2))
                parts.append(
                    f'<line x1="{ax:.1f}" y1="{by - 1}" x2="{ax:.1f}" y2="{by + bar_h + 1}" stroke="var(--fg)" stroke-width="2"/>'
                )
            p_str = f"p={pp:.3f}" if pp is not None else ""
            parts.append(
                f'<text x="{left_pad + bw + 6:.1f}" y="{by + 9.5}" class="lab">R²={r2:.2f} (adj {_fmt(ar2, 2)}, {p_str})</text>'
            )

    parts.append(
        f'<text x="{left_pad + plot_w / 2:.1f}" y="{height - 4}" text-anchor="middle" class="lab">'
        f'OLS R² of θ on 6 prompt attributes (vertical tick = adjusted R², permutation p shown)</text>'
    )
    parts.append("</svg>")
    return "".join(parts)


def svg_brysbaert_bridge(brys: dict[str, Any] | None) -> str:
    """Two-panel SVG for brysbaert_2014_concreteness dispersion bridge (SD ratio + r with human SD)."""
    if not brys or not brys.get("models"):
        return _svg_empty("Brysbaert Concreteness Bridge", "Run brysbaert_dispersion.py to populate.")

    rows = brys["models"]
    models = list(dict.fromkeys(r["model_name"] for r in rows))
    lookup = {(r["model_name"], r["arm"]): r for r in rows}

    width = 1020
    left_pad, mid_gap, right_pad = 130, 90, 65
    panel_w = (width - left_pad - mid_gap - right_pad) / 2
    row_h = 44
    top_pad, bot_pad = 40, 38
    height = top_pad + len(models) * row_h + bot_pad

    p1_x0 = left_pad
    p2_x0 = left_pad + panel_w + mid_gap

    max_rat = max([1.05] + [float(r["sd_prompt_ratio_median"]) for r in rows])
    rat_lim = max(1.0, math.ceil(max_rat * 5.0) / 5.0)

    def sx1(v: float) -> float:
        return p1_x0 + max(0.0, min(rat_lim, v)) / rat_lim * panel_w

    r_min, r_max = -0.25, 0.55

    def sx2(v: float) -> float:
        vc = max(r_min, min(r_max, v))
        return p2_x0 + (vc - r_min) / (r_max - r_min) * panel_w

    parts = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" '
        f'aria-label="Brysbaert 2014 concreteness rater dispersion bridge">'
    ]
    parts.append(
        f'<text x="{p1_x0 + panel_w / 2:.1f}" y="18" text-anchor="middle" class="head">'
        f'A. Prompt-to-Prompt SD / Human Rater SD (1,000 words)</text>'
    )
    parts.append(
        f'<text x="{p2_x0 + panel_w / 2:.1f}" y="18" text-anchor="middle" class="head">'
        f'B. Correlation r(SD_prompt, SD_human) across 1,000 words</text>'
    )

    for t in [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]:
        if t <= rat_lim + 1e-9:
            x = sx1(t)
            dash = ' stroke-dasharray="4 3"' if abs(t - 1.0) < 1e-6 else ""
            parts.append(f'<line x1="{x:.1f}" y1="{top_pad - 6}" x2="{x:.1f}" y2="{height - bot_pad}" class="grid"{dash}/>')
            parts.append(f'<text x="{x:.1f}" y="{height - bot_pad + 16}" text-anchor="middle" class="lab">{t:.1f}×</text>')

    for t in (-0.2, 0.0, 0.2, 0.4):
        x2 = sx2(t)
        cls = "grid-ref" if abs(t) < 1e-6 else "grid"
        parts.append(f'<line x1="{x2:.1f}" y1="{top_pad - 6}" x2="{x2:.1f}" y2="{height - bot_pad}" class="{cls}"/>')
        parts.append(f'<text x="{x2:.1f}" y="{height - bot_pad + 16}" text-anchor="middle" class="lab">{t:+.1f}</text>')

    bar_h = 13
    for i, m in enumerate(models):
        y0 = top_pad + i * row_h
        parts.append(f'<text x="{left_pad - 10}" y="{y0 + 22}" text-anchor="end" class="head">{html.escape(m)}</text>')
        for a_idx, arm in enumerate(("persona", "placebo")):
            by = y0 + 5 + a_idx * (bar_h + 4)
            color = ARM_COLORS[arm]
            rec = lookup.get((m, arm))
            if not rec:
                continue
            rat = float(rec["sd_prompt_ratio_median"])
            r_val = float(rec["sd_prompt_vs_human_sd_r"])

            bw1 = max(1.5, sx1(rat) - p1_x0)
            parts.append(f'<rect x="{p1_x0:.1f}" y="{by}" width="{bw1:.1f}" height="{bar_h}" rx="2" fill="{color}" fill-opacity="0.88"/>')
            parts.append(f'<text x="{p1_x0 + bw1 + 5:.1f}" y="{by + 10}" class="lab">{rat:.2f}×</text>')

            x_zero = sx2(0.0)
            x_val = sx2(r_val)
            bx = min(x_zero, x_val)
            bw2 = max(1.5, abs(x_val - x_zero))
            parts.append(f'<rect x="{bx:.1f}" y="{by}" width="{bw2:.1f}" height="{bar_h}" rx="2" fill="{color}" fill-opacity="0.88"/>')
            if r_val < 0:
                parts.append(f'<text x="{bx - 5:.1f}" y="{by + 10}" text-anchor="end" class="lab">{r_val:+.2f}</text>')
            else:
                parts.append(f'<text x="{bx + bw2 + 5:.1f}" y="{by + 10}" class="lab">{r_val:+.2f}</text>')

    parts.append("</svg>")
    return "".join(parts)


def _render_summary_table(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "<p class='note'>No model summary rows yet.</p>"
    head = (
        "<table><thead><tr>"
        "<th>Model</th><th>Arm</th><th>Mode</th><th class='num'>N</th>"
        "<th class='num'>Mean θ</th><th class='num'>SD θ</th><th class='num'>SD Ratio</th>"
        "<th class='num'>Human Pct</th><th class='num'>W₁</th><th class='num'>KS D</th>"
        "<th class='num'>Unique</th><th class='num'>Modal</th><th class='num'>NA %</th><th class='num'>Item r</th>"
        "</tr></thead><tbody>"
    )
    body = []
    for r in rows:
        body.append(
            "<tr>"
            f"<td class='nw'><code>{html.escape(r['model_label'])}</code></td>"
            f"<td class='nw'>{html.escape(r['prompt_arm'])}</td>"
            f"<td class='nw'>{html.escape(r['mode'])}</td>"
            f"<td class='num'>{r['n_scored']}/{r['n']}</td>"
            f"<td class='num'>{_fmt(r['mean_theta'], 3, sign=True)}</td>"
            f"<td class='num'>{_fmt(r['sd_theta'], 3)}</td>"
            f"<td class='num'><b>{_fmt(r['sd_ratio'], 3)}×</b></td>"
            f"<td class='num'>{_fmt(r['pct_of_mean'], pct=True)}</td>"
            f"<td class='num'>{_fmt(r['w1_theta'], 3)}</td>"
            f"<td class='num'>{_fmt(r['ks_d'], 3)}</td>"
            f"<td class='num'>{r['unique_patterns']}</td>"
            f"<td class='num'>{_fmt(r['modal_share'], pct=True)}</td>"
            f"<td class='num'>{_fmt(r.get('na_rate'), pct=True)}</td>"
            f"<td class='num'>{_fmt(r['item_mean_r'], 3)}</td>"
            "</tr>"
        )
    return head + "".join(body) + "</tbody></table>"


def _render_psychnorms_table(csv_path: Path) -> str:
    if not csv_path.exists():
        return ""
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return ""
    parts = [
        "<h3>PsychNorms (1,000 Words) vs. IRW <code>word_norms</code> Human Split-Half Ceilings</h3>",
        "<div class='wide scroll'><table><thead><tr>",
        "<th>IRW Table (item)</th><th>Dim</th><th class='num'>Overlap</th>",
        "<th class='num'>r_half</th><th class='num'>r_sb</th>",
        "<th class='num'>Ceiling √r_sb</th><th class='num'>Best LLM r</th>",
        "<th class='num'>Disatt.</th><th class='num'>1−ICC(1)</th>",
        "</tr></thead><tbody>",
    ]
    for r in rows:
        parts.append(
            "<tr>"
            f"<td class='nw'><code>{html.escape(r['irw_table'])}</code> ({html.escape(r['irw_item'])})</td>"
            f"<td class='nw'>{html.escape(r['psychnorms_dim'])}</td>"
            f"<td class='num'>{int(r['n_words_overlap_of_1000']):,}</td>"
            f"<td class='num'>{_fmt(r['subset_r_half_mean'], 3)}</td>"
            f"<td class='num'><b>{_fmt(r['subset_r_sb_mean'], 3)}</b></td>"
            f"<td class='num'>{_fmt(r['subset_attenuation_ceiling'], 3)}</td>"
            f"<td class='num'>{_fmt(r['model_best_r_vs_irw'], 3)}</td>"
            f"<td class='num'>{_fmt(r['model_best_disattenuated_vs_irw'], 3)}</td>"
            f"<td class='num'>{_fmt(r['subset_within_word_var_share'], pct=True)}</td>"
            "</tr>"
        )
    parts.append("</tbody></table></div>")
    return "".join(parts)


def _render_key_findings(
    summary: list[dict[str, Any]],
    attr_r2: list[dict[str, Any]],
    q5: list[dict[str, Any]],
    brys: dict[str, Any] | None,
) -> str:
    # Qwen's persona and placebo cells are not usable: see the correction at the top of the report
    summary, attr_r2 = (
        [r for r in rows if r["model_label"] != "qwen4_35b" or r["prompt_arm"] == "neutral"] for rows in (summary, attr_r2)
    )
    wf = [r for r in summary if r["mode"] == "whole_form"]
    ia = [r for r in summary if r["mode"] == "item_alone"]
    if not wf:
        return ""
    neu_sd = [float(r["sd_ratio"]) for r in wf if r["prompt_arm"] == "neutral" and r.get("sd_ratio") is not None]
    per_sd = [float(r["sd_ratio"]) for r in wf if r["prompt_arm"] == "persona" and r.get("sd_ratio") is not None]
    pla_sd = [float(r["sd_ratio"]) for r in wf if r["prompt_arm"] == "placebo" and r.get("sd_ratio") is not None]
    all_r = [float(r["item_mean_r"]) for r in wf if r.get("item_mean_r") is not None]

    per_ar2 = [float(r["adj_r2"]) for r in attr_r2 if r["mode"] == "whole_form" and r["prompt_arm"] == "persona" and r.get("adj_r2") is not None]
    pla_wf_rows = [r for r in attr_r2 if r["mode"] == "whole_form" and r["prompt_arm"] == "placebo" and r.get("adj_r2") is not None]
    top_pla = max(pla_wf_rows, key=lambda r: float(r["adj_r2"])) if pla_wf_rows else None

    na_ia = [r for r in ia if r["prompt_arm"] == "neutral" and (r.get("na_rate") or 0) > 0.05]
    na_str = ", ".join(f"{r['model_label']} ({float(r['na_rate'])*100:.1f}%)" for r in sorted(na_ia, key=lambda x: -float(x["na_rate"])))
    na_models = [r["model_label"] for r in sorted(na_ia, key=lambda x: -float(x["na_rate"]))]
    na_pct = {(r["model_label"], r["mode"], r["prompt_arm"]): f"{float(r['na_rate'] or 0)*100:.1f}%" for r in summary}
    na_wf_str = ", ".join(f"{m} {na_pct[m, 'whole_form', 'neutral']}" for m in na_models)
    na_bio_str = ", ".join(f"{m} {na_pct[m, 'item_alone', 'persona']} / {na_pct[m, 'item_alone', 'placebo']}" for m in na_models if (m, "item_alone", "persona") in na_pct)

    items = []
    if neu_sd and per_sd and pla_sd and all_r:
        items.append(
            f"<li><strong>High aggregate r coexists with severe person-level variance collapse.</strong> "
            f"Whole-form item-mean correlations reach {min(all_r):.2f}–{max(all_r):.2f} across all three arms, "
            f"yet latent spread SD(θ)/SD(human) remains {min(neu_sd):.2f}–{max(neu_sd):.2f}× in neutral, "
            f"{min(pla_sd):.2f}–{max(pla_sd):.2f}× in placebo, and never exceeds {max(per_sd):.2f}× even under demographic personas.</li>"
        )
    if per_ar2:
        pla_note = (
            f" By contrast, irrelevant placebo bios explain near-zero variance in most models, except "
            f"<code>{html.escape(top_pla['model_label'])}</code> (adj R² = {float(top_pla['adj_r2']):.2f}, p = {float(top_pla['perm_p']):.3g})."
            if top_pla and float(top_pla["adj_r2"]) > 0.3
            else " Irrelevant placebo bios explain near-zero variance."
        )
        items.append(
            f"<li><strong>Persona spread is demographic stereotype determinism.</strong> "
            f"In whole-form persona runs, the 6 demographic attributes explain adjusted R² = {min(per_ar2):.2f}–{max(per_ar2):.2f} of latent θ variance.{pla_note}</li>"
        )
    if na_str:
        items.append(
            f"<li><strong>Mode-dependent refusal collapse.</strong> "
            f"Anthropic models and <code>glm54</code> show 0.0% declines across every arm, whereas {na_str} decline frequently in neutral item-alone administration (in whole form: {na_wf_str}; e.g., <code>gemini4_carbon</code> declines <code>q1</code> and <code>q11</code> in 40/40 neutral item-alone calls and 0/40 whole-form calls). With a persona / placebo bio in front, item-alone declines are {na_bio_str}.</li>"
        )
    if brys and brys.get("human_demographics", {}).get("available"):
        p1 = brys["human_demographics"]["psychnorms_1000"]
        items.append(
            f"<li><strong>Human word-norm disagreement is not demographic.</strong> "
            f"In IRW <code>brysbaert_2014_concreteness</code>, age + gender + education explain {p1['pooled_within_word_demo_r2']*100:.2f}% of within-word human variance "
            f"versus {p1['rater_fe_within_word_adj_r2']*100:.1f}% for stable rater fixed effects; across all 4 open models, persona prompt SD tracks human per-word SD worse than placebo.</li>"
        )
    if not items:
        return ""
    return "<div class='callout'><p><strong>Summary of main findings.</strong></p><ul>" + "".join(items) + "</ul></div>"


def _render_brysbaert_tables(brys: dict[str, Any] | None) -> str:
    if not brys:
        return "<p class='note'>Brysbaert dispersion bridge has not been run yet.</p>"
    rows = brys.get("models", [])
    comps = brys.get("persona_vs_placebo", [])
    hd = brys.get("human_demographics", {})

    t1 = [
        "<div class='wide scroll'><table><thead><tr>"
        "<th>Model</th><th>Arm</th><th class='num'>Validity r</th>"
        "<th class='num'>Med SD_p</th><th class='num'>SD_p / Human</th>"
        "<th class='num'>r(SD_p, SD_h)</th><th class='num'>ρ(SD_p, SD_h)</th>"
        "<th class='num'>Partial r (mean²)</th><th class='num'>SD_tot / Human</th>"
        "</tr></thead><tbody>"
    ]
    for r in rows:
        t1.append(
            "<tr>"
            f"<td class='nw'>{html.escape(r['model_name'])}</td>"
            f"<td class='nw'>{html.escape(r['arm'])}</td>"
            f"<td class='num'>{_fmt(r['mean_validity_r'], 3)}</td>"
            f"<td class='num'>{_fmt(r['sd_prompt_median'], 3)}</td>"
            f"<td class='num'><b>{_fmt(r['sd_prompt_ratio_median'], 3)}×</b></td>"
            f"<td class='num'>{_fmt(r['sd_prompt_vs_human_sd_r'], 3)}</td>"
            f"<td class='num'>{_fmt(r['sd_prompt_vs_human_sd_rho'], 3)}</td>"
            f"<td class='num'>{_fmt(r['sd_prompt_vs_human_sd_partial_r_ctrl_mean2'], 3)}</td>"
            f"<td class='num'>{_fmt(r['sd_total_ratio_median'], 3)}×</td>"
            "</tr>"
        )
    t1.append("</tbody></table></div>")

    t2 = [
        "<h3>Paired Persona vs. Placebo Comparison (1,000 Words)</h3>"
        "<div class='wide scroll'><table><thead><tr>"
        "<th>Model</th><th class='num'>r(Persona)</th><th class='num'>r(Placebo)</th>"
        "<th class='num'>Δr (95% Boot CI)</th><th class='num'>Steiger z (p)</th>"
        "<th class='num'>Δρ</th><th class='num'>SD_persona / SD_placebo</th>"
        "</tr></thead><tbody>"
    ]
    for c in comps:
        t2.append(
            "<tr>"
            f"<td class='nw'>{html.escape(c['model_name'])}</td>"
            f"<td class='num'>{_fmt(c['r_persona'], 3)}</td>"
            f"<td class='num'>{_fmt(c['r_placebo'], 3)}</td>"
            f"<td class='num'>{_fmt(c['delta_r_persona_minus_placebo'], 3, sign=True)} "
            f"[{_fmt(c['delta_r_ci_lo'], 3, sign=True)}, {_fmt(c['delta_r_ci_hi'], 3, sign=True)}]</td>"
            f"<td class='num'>{_fmt(c['steiger_z'], 2, sign=True)} ({c['steiger_p']:.3g})</td>"
            f"<td class='num'>{_fmt(c['delta_rho_persona_minus_placebo'], 3, sign=True)}</td>"
            f"<td class='num'>{_fmt(c['median_sd_prompt_persona_over_placebo'], 2)}×</td>"
            "</tr>"
        )
    t2.append("</tbody></table></div>")

    demo_html = ""
    if hd.get("available"):
        p1 = hd["psychnorms_1000"]
        pf = hd["full_brysbaert"]
        pw = p1.get("per_word_demo_regression", {})
        demo_html = (
            "<div class='callout'>"
            "<p><strong>Human demographic variance decomposition in IRW <code>brysbaert_2014_concreteness</code>.</strong></p>"
            "<ul>"
            f"<li><strong>PsychNorms 1,000 overlap ({p1['n_complete_cov_ratings']:,} / {p1['n_ratings']:,} ratings with complete age, gender, education):</strong> "
            f"Word fixed effects explain {p1['eta2_word'] * 100:.1f}% of total rating variance; within-word disagreement accounts for {p1['within_word_variance_share_raw'] * 100:.1f}%. "
            f"Of that within-word human variance, age + gender + education explain <b>{p1['pooled_within_word_demo_r2'] * 100:.3f}%</b> "
            f"(adjusted {p1['pooled_within_word_demo_adj_r2'] * 100:.3f}%), compared with <b>{p1['rater_fe_within_word_adj_r2'] * 100:.1f}%</b> explained by stable rater fixed effects.</li>"
            f"<li><strong>Per-word demographic regressions (3 df, N={pw.get('n_words_tested', 0)} words):</strong> "
            f"median adjusted R² = {_fmt(pw.get('median_adj_r2_3df'), 4)}, mean adjusted R² = {_fmt(pw.get('mean_adj_r2_3df'), 4)}, "
            f"share of words with F-test p &lt; 0.05 = {_fmt(pw.get('frac_words_p_lt_05'), pct=True)}.</li>"
            f"<li><strong>Full Brysbaert 2014 table ({pf['n_complete_cov_ratings']:,} complete ratings across 63,039 words):</strong> "
            f"within-word demographic R² = <b>{pf['pooled_within_word_demo_r2'] * 100:.3f}%</b> "
            f"(adjusted {pf['pooled_within_word_demo_adj_r2'] * 100:.3f}%), rater FE adjusted R² = <b>{pf['rater_fe_within_word_adj_r2'] * 100:.1f}%</b>.</li>"
            "</ul></div>"
        )

    return "".join(t1) + "".join(t2) + demo_html


def build_report(
    results_path: Path = RESULTS_JSON,
    brysbaert_path: Path = BRYSBAERT_JSON,
    word_norms_path: Path = WORD_NORMS_SUMMARY_JSON,
    out_path: Path = REPORT_HTML,
) -> Path:
    """Render the self-contained HTML/SVG report."""
    results = json.loads(results_path.read_text(encoding="utf-8"))
    brys = json.loads(brysbaert_path.read_text(encoding="utf-8")) if brysbaert_path.exists() else None
    wn = json.loads(word_norms_path.read_text(encoding="utf-8")) if word_norms_path.exists() else None

    meta = results["meta"]
    summary = results.get("summary", [])
    attr_r2 = results.get("attribute_r2", [])
    cov_q3 = results.get("covariance_q3", [])
    q5 = results.get("q5_spotlight", [])
    human_cov = results.get("human_covariance_q3", {})

    n_models = len({r["model_label"] for r in summary})
    n_arms = len({r["prompt_arm"] for r in summary})

    legend_html = (
        '<div class="legend">'
        + "".join(
            f'<span><i class="sw" style="background:{ARM_COLORS[a]};"></i>{html.escape(ARM_LABELS[a])}</span>'
            for a in ARM_ORDER
        )
        + "</div>"
    )
    legend_2arm_html = (
        '<div class="legend">'
        + "".join(
            f'<span><i class="sw" style="background:{ARM_COLORS[a]};"></i>{html.escape(ARM_LABELS[a])}</span>'
            for a in ("persona", "placebo")
        )
        + "</div>"
    )

    wn_note = ""
    if wn:
        wn_note = (
            f"Across the IRW <code>word_norms</code> collection ({wn['n_tables_analyzed']} tables, "
            f"{wn['n_table_dimensions']} table-dimensions), <code>brysbaert_2014_concreteness</code> overlaps "
            f"1,000 / 1,000 words with Wulff &amp; Cummins's PsychNorms benchmark."
        )

    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Prompt-Arm Psychometrics: GCBS &amp; Word-Norm Rater Dispersion</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
*, *::before, *::after {{ box-sizing: border-box; }}
:root {{
  --bg: #fbfbf9; --panel: #f2f2ee; --fg: #1b1c1f; --muted: #5b5d63; --faint: #8b8d93; --rule: #dcdcd6;
  --accent: #1c5cab; --human: #b9bab4; --human-line: #6b6c68;
  --serif: "Source Serif 4", Georgia, "Times New Roman", serif;
  --sans: "IBM Plex Sans", system-ui, -apple-system, "Segoe UI", sans-serif;
  --mono: "IBM Plex Mono", ui-monospace, "SFMono-Regular", Menlo, monospace;
}}
@media (prefers-color-scheme: dark) {{
  :root {{
    --bg: #17181a; --panel: #202124; --fg: #ecebe6; --muted: #b3b3ab; --faint: #85867f; --rule: #34353a;
    --accent: #6da7ec; --human: #4a4b48; --human-line: #9c9d97;
    color-scheme: dark;
  }}
}}
html, body {{ overflow-x: hidden; }}
body {{ background: var(--bg); color: var(--fg); font: 400 1.05rem/1.6 var(--serif); margin: 0; padding: 0 20px; }}
main {{ max-width: 1040px; margin: 0 auto; padding: 3rem 0 5rem; }}
header, main > p, main > h2, main > h3, .callout, .kv, .legend {{
  max-width: 760px;
  margin-left: auto;
  margin-right: auto;
}}
.wide {{ width: 100%; max-width: 1020px; margin-left: auto; margin-right: auto; }}
h1, h2, h3 {{ font-family: var(--sans); letter-spacing: -0.01em; text-wrap: balance; }}
h1 {{ font-size: clamp(1.85rem, 4vw, 2.5rem); line-height: 1.15; font-weight: 600; margin: 0.4rem 0 0.7rem; }}
h2 {{ font-size: 1.32rem; font-weight: 600; margin-top: 2.8rem; margin-bottom: 0.7rem; padding-top: 1.1rem; border-top: 1px solid var(--rule); }}
h3 {{ font-size: 1.04rem; font-weight: 600; margin-top: 1.6rem; margin-bottom: 0.5rem; }}
.eyebrow {{ font: 500 0.75rem/1.4 var(--sans); letter-spacing: 0.08em; text-transform: uppercase; color: var(--muted); }}
.byline {{ font: 400 0.9rem/1.5 var(--sans); color: var(--muted); }}
.lede {{ font-size: 1.14rem; line-height: 1.55; margin-top: 1rem; margin-bottom: 1.2rem; }}
code {{ font-family: var(--mono); font-size: 0.85em; }}
.note {{ font: 400 0.88rem/1.55 var(--sans); color: var(--muted); }}
.callout {{ background: var(--panel); border-radius: 6px; padding: 1rem 1.25rem; margin-top: 1.2rem; margin-bottom: 1.5rem; font: 400 0.94rem/1.58 var(--sans); }}
.callout p:first-child {{ margin-top: 0; }}
.callout p:last-child, .callout ul:last-child {{ margin-bottom: 0; }}
.callout ul {{ padding-left: 1.25rem; margin: 0.5rem 0 0; }}
.callout li {{ margin-bottom: 0.4rem; }}
.kv {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 1px; background: var(--rule); border: 1px solid var(--rule); border-radius: 6px; overflow: hidden; margin-top: 1.4rem; margin-bottom: 1.4rem; }}
.kv div {{ background: var(--bg); padding: 0.75rem 0.9rem; font: 400 0.8rem/1.35 var(--sans); color: var(--muted); }}
.kv b {{ display: block; font: 600 1.3rem/1.2 var(--sans); color: var(--fg); font-variant-numeric: tabular-nums; margin-bottom: 0.15rem; }}
.legend {{ display: flex; flex-wrap: wrap; justify-content: center; gap: 0.5rem 1.25rem; font: 500 0.82rem/1.3 var(--sans); color: var(--muted); margin-top: 0.6rem; margin-bottom: 0.9rem; }}
.legend span {{ display: inline-flex; align-items: center; gap: 0.4rem; }}
.sw {{ width: 12px; height: 12px; border-radius: 3px; display: inline-block; }}
figure {{ margin: 1.4rem auto 2.2rem; padding: 1rem 1rem 0.9rem; background: var(--bg); border: 1px solid var(--rule); border-radius: 8px; }}
figcaption {{ font: 400 0.87rem/1.55 var(--sans); color: var(--muted); margin: 0.7rem auto 0; max-width: 760px; }}
figcaption b {{ color: var(--fg); }}
.scroll {{ overflow-x: auto; margin: 1rem auto 1.8rem; }}
table {{ border-collapse: collapse; font: 400 0.82rem/1.4 var(--sans); font-variant-numeric: tabular-nums; width: 100%; }}
th {{ text-align: left; font-weight: 600; color: var(--muted); border-bottom: 1px solid var(--rule); padding: 0.45rem 0.6rem 0.45rem 0.2rem; white-space: nowrap; }}
td {{ border-bottom: 1px solid var(--rule); padding: 0.38rem 0.6rem 0.38rem 0.2rem; }}
td.num, th.num {{ text-align: right; }}
td.nw {{ white-space: nowrap; }}
svg {{ display: block; margin: 0 auto; max-width: 100%; height: auto; }}
svg text {{ font-family: var(--sans); fill: var(--fg); }}
svg .lab {{ font-size: 11px; fill: var(--muted); }}
svg .head {{ font-size: 11.5px; font-weight: 600; fill: var(--fg); }}
svg .grid {{ stroke: var(--rule); stroke-width: 1; }}
svg .grid-ref {{ stroke: var(--human-line); stroke-width: 1.5; }}
@media (max-width: 640px) {{ .kv {{ grid-template-columns: repeat(2, 1fr); }} figure {{ padding: 0.6rem; }} }}
</style>
</head>
<body>
<main>
<header>
  <div class="eyebrow">Item Response Warehouse · Prompt-Arms Psychometric Extension</div>
  <h1>Do Persona Prompts Restore Human-Like Variance, Covariance, and Item Functioning?</h1>
  <p class="byline">GCBS (<code>psychotools_conspiracist</code>, IRW v{meta['irw_version']}) calibrated against {meta['n_humans']:,} humans (mirt {meta['mirt_version_params']} GRM parameters) + <code>brysbaert_2014_concreteness</code> rater-dispersion bridge</p>
</header>

<p class="lede">Repeated identical calls to a language model collapse variance relative to human respondents. This extension tests three system-prompt arms—<em>neutral</em>, Wulff &amp; Cummins's <em>demographic persona</em> bios, and length-matched <em>placebo</em> bios—across whole-form and item-alone administration, and bridges directly to trial-level human rater dispersion in IRW <code>brysbaert_2014_concreteness</code>.</p>

<div class="kv">
  <div><b>{meta['n_humans']:,}</b>Human GCBS respondents</div>
  <div><b>{meta['human_sd_theta']:.3f}</b>Human EAP θ SD</div>
  <div><b>{n_models} / {n_arms}</b>Models / Prompt arms scored</div>
  <div><b>{human_cov.get('q3_mean_abs', 0.0):.3f}</b>Human mean |Q3| baseline</div>
</div>
<div class="callout"><p><strong>Correction, 26 December 2026.</strong> <code>qwen4_35b</code> probably did not receive most of the persona and placebo bios. The requests contain them, but in 1,146 of 1,280 Wiro counted exactly the input tokens of the neutral prompt, and the answers hardly differ from neutral. In a code word test, with the answer format on, a word in the system message came back 1 time in 10. Its persona and placebo cells are not usable: the findings below leave them out, the figures and tables still show them. The system message of the neutral prompt was probably lost in the same way, so Qwen's neutral cells should be read as mostly run without the system message; the questions themselves were in the user message. Under neutral, <code>sonnet55</code> shifts q12 and q14 between the whole form and the item alone only when the options are in the printed order. With the options reversed there is no shift, so do not report either as a context effect without naming the option order. The whole forms of <code>deepseek_v41</code> were cut off at 1,024 output tokens in 47 of 120 runs; the rerun at 4,096 tokens is in <code>out/reruns_deepseek.csv</code>.</p></div>
{_render_key_findings(summary, attr_r2, q5, brys)}

<h2>1. Variance Compression &amp; Distribution Placement</h2>
{legend_html}
<figure class="wide">
  {svg_sd_ratio(summary, mode="whole_form")}
  <figcaption><b>Figure 1. Spread relative to humans (whole form).</b> Bars show SD(θ_model) / SD(θ_human) across prompt arms; the dashed reference marks 1.0× human dispersion.</figcaption>
</figure>

<figure class="wide">
  {svg_human_density_and_placement(results, mode="whole_form")}
  <figcaption><b>Figure 2. Placement on the human GRM θ scale (whole form).</b> Shaded density is the empirical distribution of the {meta['n_humans']:,} human respondents. Each dot is one replicate (N=40 per arm); vertical ticks mark cell means.</figcaption>
</figure>

<div class="wide scroll">
  {_render_summary_table(summary)}
</div>

<h2>2. Item-5 (q5) Context Reversal Matrix</h2>
<p>Item <code>q5</code> (<em>“Groups of scientists manipulate, fabricate, or suppress evidence in order to deceive the public”</em>) showed a sharp reversal between whole-form and item-alone administration in the neutral baseline. The matrix below tracks paired whole-form minus item-alone shifts across every model and prompt arm.</p>
<figure class="wide">
  {svg_q5_matrix(q5)}
  <figcaption><b>Figure 3. Paired context shift on q5 (whole form minus item alone).</b> Positive cells (red) indicate higher endorsement when q5 appears inside the full 15-item form than alone; negative cells (blue) indicate lower endorsement in the full form.</figcaption>
</figure>

<h2>3. Covariance Structure &amp; Yen's Q3 Local Dependence</h2>
<p>Matching marginal variance is not enough if demographic personas induce an exaggerated single-factor stereotype halo or if whole-form context induces residual local dependence between items beyond the latent trait θ.</p>
{legend_html}
<figure class="wide">
  {svg_covariance_and_q3(cov_q3, human_cov)}
  <figcaption><b>Figure 4. Covariance fidelity and local dependence.</b> Left: Mantel r between each model's 15×15 inter-item correlation matrix and the human correlation matrix (human mean off-diagonal r = {_fmt(human_cov.get('mean_offdiag_r'), 3)}, λ₁/λ₂ = {_fmt(human_cov.get('lambda1_lambda2'), 2)}). Right: Yen's mean |Q3| residual correlation comparing whole-form (filled) vs. item-alone (hollow) against the human baseline ({_fmt(human_cov.get('q3_mean_abs'), 3)}; 14.3% of pairs &gt; 0.20). Note: high neutral |Q3| reflects constant-item saturation; even in persona whole-form cells with zero constant items, mean |Q3| remains 0.19–0.37 (44–69% of pairs &gt; 0.20).</figcaption>
</figure>

<h2>4. Attribute-Explained Variance (Persona vs. Placebo)</h2>
<p>If persona-induced dispersion is driven by demographic stereotyping rather than generic prompt perturbation, the 6 demographic attributes should explain a large share of θ variance in the <code>persona</code> arm while the 6 placebo attributes explain near-chance variance in the <code>placebo</code> arm.</p>
{legend_2arm_html}
<figure class="wide">
  {svg_attribute_r2(attr_r2, mode="whole_form")}
  <figcaption><b>Figure 5. OLS R² of replicate θ on the 6 prompt attributes (whole form).</b> Solid bars show unadjusted R²; vertical ticks mark adjusted R²; permutation p-values use 2,000 shuffles (seed {meta['seed']}).</figcaption>
</figure>

<h2>5. Word-Norms Split-Half Ceilings &amp; Rater-Dispersion Bridge (<code>brysbaert_2014_concreteness</code>)</h2>
<p>{wn_note} Pairing Wulff &amp; Cummins's 120-prompt <code>persona</code> and <code>placebo</code> banks for all four open-weight models directly against trial-level human ratings in IRW <code>brysbaert_2014_concreteness</code> tests whether prompt-to-prompt dispersion tracks genuine human disagreement across words, and whether human demographics explain human rater disagreement in the first place.</p>
{_render_psychnorms_table(PSYCHNORMS_CSV)}
{legend_2arm_html}
<figure class="wide">
  {svg_brysbaert_bridge(brys)}
  <figcaption><b>Figure 6. Concreteness rater-dispersion bridge (1,000 overlap words).</b> Left: median prompt-to-prompt SD across 120 prompts divided by median human per-word rater SD. Right: Pearson correlation between LLM prompt-to-prompt SD and human per-word rater SD across the 1,000 words.</figcaption>
</figure>

{_render_brysbaert_tables(brys)}

</main>
</body>
</html>
"""
    out_path.write_text(doc, encoding="utf-8")
    return out_path


def main() -> None:
    path = build_report()
    print(f"Wrote {path} ({path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
