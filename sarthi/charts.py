"""
Sarthi — hand-rolled SVG charts
===============================
Streamlit strips ``<script>`` from ``st.markdown``, so these are static SVG with
native ``<title>`` tooltips for the hover layer — no JS, no chart library, and
they render identically wherever the app runs.

Palette (validated against this app's dark surface #0a0d1a with the dataviz
validator, not chosen by eye):

  single series ...... #7c5cff        L 0.55, inside the dark band, >3:1 on surface
  ordinal ramp ....... #ede9fe → #5b21b6   monotone L, all gaps >= 0.06, light end 2.15:1
  status ............. good #0ca30c · warning #fab219 · critical #d03b3b

Form choices follow the skill's rules: one axis per chart (turnover and tax are
separate charts, never a dual axis), a reference rule is chrome rather than a
series, single-series charts carry no legend because the title names them, and
every chart is backed by a table view in the page for accessibility.
"""

from __future__ import annotations

from typing import Any, Dict, List, Sequence

from rules_engine import fmt

# ── validated palette ─────────────────────────────────────────────────────────
SERIES = "#7c5cff"
RAMP = ["#ede9fe", "#c4b5fd", "#a78bfa", "#8b5cf6", "#7c3aed", "#5b21b6"]
GOOD, WARN, CRIT = "#0ca30c", "#fab219", "#d03b3b"

# ── chrome ────────────────────────────────────────────────────────────────────
GRID = "rgba(140,150,220,.13)"
AXIS = "rgba(140,150,220,.30)"
MUTED = "#8b93b8"
INK = "#eef1ff"
FONT = ("font-family='Plus Jakarta Sans,system-ui,-apple-system,Segoe UI,sans-serif'")


def _nice_ceiling(v: float) -> float:
    """Round an axis maximum up to something a person would actually write."""
    if v <= 0:
        return 1.0
    import math
    mag = 10 ** math.floor(math.log10(v))
    for step in (1, 1.5, 2, 2.5, 3, 4, 5, 7.5, 10):
        if v <= step * mag:
            return step * mag
    return 10 * mag


def _short(v: float) -> str:
    """Compact axis tick: 40L, 1.2Cr."""
    a = abs(v)
    if a >= 10_000_000:
        s = f"{v / 10_000_000:.2f}".rstrip("0").rstrip(".")
        return f"₹{s}Cr"
    if a >= 100_000:
        s = f"{v / 100_000:.1f}".rstrip("0").rstrip(".")
        return f"₹{s}L"
    if a >= 1_000:
        return f"₹{v / 1000:.0f}k"
    return f"₹{v:.0f}"


def _rounded_top(x: float, y: float, w: float, h: float, r: float = 4.0) -> str:
    """A bar with rounded top corners, square and anchored on the baseline."""
    r = max(0.0, min(r, w / 2, h))
    return (f"M{x:.2f},{y + h:.2f} V{y + r:.2f} Q{x:.2f},{y:.2f} {x + r:.2f},{y:.2f} "
            f"H{x + w - r:.2f} Q{x + w:.2f},{y:.2f} {x + w:.2f},{y + r:.2f} "
            f"V{y + h:.2f} Z")


# ══════════════════════════════════════════════════════════════════════════════
# 1. TURNOVER OVER TIME — single series line, with a threshold reference rule
# ══════════════════════════════════════════════════════════════════════════════
def turnover_line(rows: List[Dict[str, Any]], threshold: int,
                  threshold_label: str = "GST threshold") -> str:
    W, H = 720, 260
    PAD_L, PAD_R, PAD_T, PAD_B = 62, 22, 22, 34
    pw, ph = W - PAD_L - PAD_R, H - PAD_T - PAD_B

    vals = [r["turnover"] for r in rows]
    top = _nice_ceiling(max(max(vals), threshold) * 1.12)

    def X(i: int) -> float:
        return PAD_L + (pw * i / max(1, len(rows) - 1))

    def Y(v: float) -> float:
        return PAD_T + ph - (ph * v / top)

    parts: List[str] = []

    # gridlines + y ticks (recessive)
    for k in range(5):
        v = top * k / 4
        y = Y(v)
        parts.append(f"<line x1='{PAD_L}' y1='{y:.1f}' x2='{W - PAD_R}' y2='{y:.1f}' "
                     f"stroke='{GRID}' stroke-width='1'/>")
        parts.append(f"<text x='{PAD_L - 10}' y='{y + 4:.1f}' text-anchor='end' "
                     f"font-size='10.5' fill='{MUTED}' {FONT}>{_short(v)}</text>")

    # the threshold is chrome, not a series
    if 0 < threshold <= top:
        ty = Y(threshold)
        parts.append(f"<line x1='{PAD_L}' y1='{ty:.1f}' x2='{W - PAD_R}' y2='{ty:.1f}' "
                     f"stroke='{WARN}' stroke-width='1.5' stroke-dasharray='5 4' opacity='.85'/>")
        parts.append(f"<text x='{W - PAD_R}' y='{ty - 7:.1f}' text-anchor='end' "
                     f"font-size='10.5' font-weight='700' fill='{WARN}' {FONT}>"
                     f"{threshold_label} · {fmt(threshold)}</text>")

    # area fill then line
    pts = [(X(i), Y(r["turnover"])) for i, r in enumerate(rows)]
    line_d = "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts)
    area_d = (line_d + f" L{pts[-1][0]:.2f},{PAD_T + ph:.2f} "
                       f"L{pts[0][0]:.2f},{PAD_T + ph:.2f} Z")

    parts.append(
        "<defs><linearGradient id='tgrad' x1='0' y1='0' x2='0' y2='1'>"
        f"<stop offset='0%' stop-color='{SERIES}' stop-opacity='.34'/>"
        f"<stop offset='100%' stop-color='{SERIES}' stop-opacity='0'/>"
        "</linearGradient></defs>"
    )
    parts.append(f"<path d='{area_d}' fill='url(#tgrad)'/>")
    parts.append(f"<path d='{line_d}' fill='none' stroke='{SERIES}' stroke-width='2' "
                 f"stroke-linecap='round' stroke-linejoin='round'/>")

    # x labels, markers, tooltips, selective direct labels
    for i, r in enumerate(rows):
        x, y = pts[i]
        parts.append(f"<text x='{x:.1f}' y='{H - 12}' text-anchor='middle' font-size='10.5' "
                     f"fill='{MUTED}' {FONT}>{r['label']}</text>")
        # 2px surface ring so markers stay legible where the line doubles back
        parts.append(f"<circle cx='{x:.2f}' cy='{y:.2f}' r='4' fill='{SERIES}' "
                     f"stroke='#0a0d1a' stroke-width='2'>"
                     f"<title>{r['label']}: {fmt(r['turnover'])} turnover · "
                     f"income tax {fmt(r['income_tax'])}</title></circle>")

    for i in (0, len(rows) - 1):                       # first and last only
        x, y = pts[i]
        anchor = "start" if i == 0 else "end"
        dx = 6 if i == 0 else -6
        parts.append(f"<text x='{x + dx:.1f}' y='{y - 12:.1f}' text-anchor='{anchor}' "
                     f"font-size='12' font-weight='800' fill='{INK}' {FONT}>"
                     f"{fmt(rows[i]['turnover'])}</text>")

    parts.append(f"<line x1='{PAD_L}' y1='{PAD_T + ph}' x2='{W - PAD_R}' y2='{PAD_T + ph}' "
                 f"stroke='{AXIS}' stroke-width='1'/>")

    return (f"<svg viewBox='0 0 {W} {H}' width='100%' "
            f"role='img' aria-label='Turnover projection' "
            f"style='display:block;overflow:visible'>{''.join(parts)}</svg>")


# ══════════════════════════════════════════════════════════════════════════════
# 2. ANNUAL OUTGO — single series bars
# ══════════════════════════════════════════════════════════════════════════════
def outgo_bars(rows: List[Dict[str, Any]]) -> str:
    W, H = 720, 210
    PAD_L, PAD_R, PAD_T, PAD_B = 62, 22, 26, 32
    pw, ph = W - PAD_L - PAD_R, H - PAD_T - PAD_B

    vals = [r["income_tax"] + r["gst_cost"] for r in rows]
    top = _nice_ceiling(max(max(vals), 1) * 1.2)

    n = len(rows)
    slot = pw / n
    bw = max(10.0, slot - 14)                          # >=2px surface gap between bars

    parts: List[str] = []
    for k in range(4):
        v = top * k / 3
        y = PAD_T + ph - ph * v / top
        parts.append(f"<line x1='{PAD_L}' y1='{y:.1f}' x2='{W - PAD_R}' y2='{y:.1f}' "
                     f"stroke='{GRID}' stroke-width='1'/>")
        parts.append(f"<text x='{PAD_L - 10}' y='{y + 4:.1f}' text-anchor='end' "
                     f"font-size='10.5' fill='{MUTED}' {FONT}>{_short(v)}</text>")

    for i, r in enumerate(rows):
        v = r["income_tax"] + r["gst_cost"]
        h = ph * v / top
        x = PAD_L + slot * i + (slot - bw) / 2
        y = PAD_T + ph - h
        title = (f"{r['label']}: income tax {fmt(r['income_tax'])}"
                 + (f" + GST {fmt(r['gst_cost'])}" if r["gst_cost"] else "")
                 + f" = {fmt(v)}")
        if h < 1.2:                                     # zero-height bars still need a tooltip
            parts.append(f"<rect x='{x:.2f}' y='{PAD_T + ph - 3:.2f}' width='{bw:.2f}' height='3' "
                         f"fill='{SERIES}' opacity='.30' rx='1.5'><title>{title}</title></rect>")
        else:
            parts.append(f"<path d='{_rounded_top(x, y, bw, h)}' fill='{SERIES}'>"
                         f"<title>{title}</title></path>")
        parts.append(f"<text x='{x + bw / 2:.1f}' y='{H - 11}' text-anchor='middle' "
                     f"font-size='10.5' fill='{MUTED}' {FONT}>{r['label']}</text>")

    # one direct label, on the last bar
    last = rows[-1]["income_tax"] + rows[-1]["gst_cost"]
    lh = ph * last / top
    lx = PAD_L + slot * (n - 1) + slot / 2
    parts.append(f"<text x='{lx:.1f}' y='{PAD_T + ph - lh - 9:.1f}' text-anchor='middle' "
                 f"font-size='12' font-weight='800' fill='{INK}' {FONT}>{fmt(last)}</text>")

    parts.append(f"<line x1='{PAD_L}' y1='{PAD_T + ph}' x2='{W - PAD_R}' y2='{PAD_T + ph}' "
                 f"stroke='{AXIS}' stroke-width='1'/>")

    return (f"<svg viewBox='0 0 {W} {H}' width='100%' "
            f"role='img' aria-label='Annual tax and GST outgo' "
            f"style='display:block;overflow:visible'>{''.join(parts)}</svg>")


# ══════════════════════════════════════════════════════════════════════════════
# 3. SURPLUS ALLOCATION — ranked horizontal bars, ordinal ramp
# ══════════════════════════════════════════════════════════════════════════════
def allocation_bars(steps: Sequence[Dict[str, Any]]) -> str:
    rowh, gap = 34, 8
    W = 720
    PAD_L, PAD_R, PAD_T = 176, 96, 8
    H = PAD_T + len(steps) * (rowh + gap)
    pw = W - PAD_L - PAD_R

    top = max([s["monthly"] for s in steps] + [1])
    parts: List[str] = []

    for i, s in enumerate(steps):
        y = PAD_T + i * (rowh + gap)
        bh = rowh - 12
        w = max(3.0, pw * s["monthly"] / top)
        colour = RAMP[min(i, len(RAMP) - 1)]

        parts.append(f"<text x='{PAD_L - 12}' y='{y + rowh / 2 + 4:.1f}' text-anchor='end' "
                     f"font-size='12.5' font-weight='650' fill='{INK}' {FONT}>{s['label']}</text>")
        # rounded data-end, anchored square to the axis
        parts.append(
            f"<path d='M{PAD_L},{y + 6:.1f} H{PAD_L + w - 4:.1f} "
            f"a4,4 0 0 1 4,4 V{y + 6 + bh - 4:.1f} a4,4 0 0 1 -4,4 H{PAD_L} Z' "
            f"fill='{colour}'><title>{s['label']}: ₹{s['monthly']:,}/month "
            f"(₹{s['annual']:,} a year) — {s['share']}% of surplus</title></path>"
        )
        parts.append(f"<text x='{W - PAD_R + 12}' y='{y + rowh / 2 + 4:.1f}' "
                     f"font-size='12.5' font-weight='800' fill='{INK}' {FONT} "
                     f"style='font-variant-numeric:tabular-nums'>₹{s['monthly']:,}</text>")

    parts.append(f"<line x1='{PAD_L}' y1='{PAD_T}' x2='{PAD_L}' y2='{H}' "
                 f"stroke='{AXIS}' stroke-width='1'/>")

    return (f"<svg viewBox='0 0 {W} {H}' width='100%' "
            f"role='img' aria-label='Suggested monthly allocation of surplus' "
            f"style='display:block;overflow:visible'>{''.join(parts)}</svg>")


# ══════════════════════════════════════════════════════════════════════════════
# 4. COST vs BENEFIT — two opposed bars, status colours with labels
# ══════════════════════════════════════════════════════════════════════════════
def cost_benefit(total_gain: int, total_cost: int) -> str:
    W, H = 720, 132
    PAD_L, PAD_R = 150, 20
    pw = W - PAD_L - PAD_R
    top = max(total_gain, total_cost, 1)

    rows = [("Value unlocked", total_gain, GOOD), ("Tax + filing cost", total_cost, CRIT)]
    parts: List[str] = []
    for i, (label, val, colour) in enumerate(rows):
        y = 16 + i * 52
        w = max(3.0, pw * val / top)
        parts.append(f"<text x='{PAD_L - 12}' y='{y + 22}' text-anchor='end' font-size='12.5' "
                     f"font-weight='650' fill='{INK}' {FONT}>{label}</text>")
        parts.append(
            f"<path d='M{PAD_L},{y + 4} H{PAD_L + w - 4:.1f} a4,4 0 0 1 4,4 V{y + 28} "
            f"a4,4 0 0 1 -4,4 H{PAD_L} Z' fill='{colour}'>"
            f"<title>{label}: {fmt(val)} a year</title></path>"
        )
        parts.append(f"<text x='{PAD_L + w + 12:.1f}' y='{y + 24}' font-size='14' "
                     f"font-weight='800' fill='{INK}' {FONT}>{fmt(val)}</text>")

    return (f"<svg viewBox='0 0 {W} {H}' width='100%' "
            f"role='img' aria-label='Annual value unlocked against annual cost' "
            f"style='display:block;overflow:visible'>{''.join(parts)}</svg>")
