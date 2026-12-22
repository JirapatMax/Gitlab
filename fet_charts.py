"""Server-rendered SVG charts for Lab 06 FET Q-point analysis.

Charts are drawn only from solver-computed data (no hard-coded Q-points).
"""

from __future__ import annotations

import math
from collections.abc import Mapping

WIDTH = 640
HEIGHT = 340
LEFT = 62
RIGHT = 28
TOP = 24
BOTTOM = 46
PLOT_W = WIDTH - LEFT - RIGHT
PLOT_H = HEIGHT - TOP - BOTTOM


def _finite(v) -> bool:
    return isinstance(v, (int, float)) and math.isfinite(float(v))


def _svg_open(css: str, label: str) -> list[str]:
    return [
        f'<svg class="chart {css}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="{label}">',
        f"<title>{label}</title>",
    ]


def _frame() -> list[str]:
    parts = [f'<rect x="{LEFT}" y="{TOP}" width="{PLOT_W}" height="{PLOT_H}" fill="#fbfdff" stroke="#ccdce5"/>']
    for i in range(5):
        y = TOP + i * PLOT_H / 4
        parts.append(f'<line x1="{LEFT}" y1="{y:.2f}" x2="{LEFT + PLOT_W}" y2="{y:.2f}" stroke="#e6eef4"/>')
        x = LEFT + i * PLOT_W / 4
        parts.append(f'<line x1="{x:.2f}" y1="{TOP}" x2="{x:.2f}" y2="{TOP + PLOT_H}" stroke="#e6eef4"/>')
    parts.append(f'<line x1="{LEFT}" y1="{TOP}" x2="{LEFT}" y2="{TOP + PLOT_H}" stroke="#6b7f90"/>')
    parts.append(f'<line x1="{LEFT}" y1="{TOP + PLOT_H}" x2="{LEFT + PLOT_W}" y2="{TOP + PLOT_H}" stroke="#6b7f90"/>')
    return parts


def _ticks(xmin, xmax, ymin, ymax, x_label, y_label) -> list[str]:
    parts = []
    for i in range(5):
        xv = xmin + i * (xmax - xmin) / 4
        x = LEFT + i * PLOT_W / 4
        parts.append(f'<text x="{x:.2f}" y="{TOP + PLOT_H + 18}" text-anchor="middle" font-size="11" fill="#486275">{xv:.3g}</text>')
        yv = ymax - i * (ymax - ymin) / 4
        y = TOP + i * PLOT_H / 4
        parts.append(f'<text x="{LEFT - 8}" y="{y + 4:.2f}" text-anchor="end" font-size="11" fill="#486275">{yv:.3g}</text>')
    parts.append(f'<text x="{LEFT + PLOT_W/2:.2f}" y="{HEIGHT - 6}" text-anchor="middle" font-size="12" fill="#17344b">{x_label}</text>')
    parts.append(f'<text x="16" y="{TOP + PLOT_H/2:.2f}" transform="rotate(-90 16 {TOP + PLOT_H/2:.2f})" text-anchor="middle" font-size="12" fill="#17344b">{y_label}</text>')
    return parts


def _poly(points: list[tuple[float, float]], color: str, dash: str = "") -> str:
    if len(points) < 2:
        return ""
    coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<polyline fill="none" stroke="{color}" stroke-width="2.5" points="{coords}"{dash_attr}/>'


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


def transfer_svg(result: Mapping) -> str:
    if result.get("status") in (None, "invalid"):
        return ""
    cd = result.get("curve_data")
    if not isinstance(cd, Mapping):
        return ""
    vgs = cd.get("vgs") or []
    ids = cd.get("id_ma") or []
    bias_vgs = cd.get("bias_vgs") or []
    bias_id = cd.get("bias_id_ma") or []
    q = cd.get("q")
    if len(vgs) < 2 or len(vgs) != len(ids):
        return ""
    points = [(float(x), float(y)) for x, y in zip(vgs, ids) if _finite(x) and _finite(y)]
    bias_points = [(float(x), float(y)) for x, y in zip(bias_vgs, bias_id) if _finite(x) and _finite(y)]
    if len(points) < 2:
        return ""
    xs = [p[0] for p in points] + [p[0] for p in bias_points]
    ys = [p[1] for p in points] + [max(0.0, p[1]) for p in bias_points]
    if q and _finite(q.get("vgs")) and _finite(q.get("id_ma")):
        xs.append(float(q["vgs"]))
        ys.append(float(q["id_ma"]))
    xmin, xmax = min(xs), max(xs)
    ymin = min(0.0, min(ys))
    ymax = max(ys) if ys else 1.0
    if xmax - xmin < 1e-9:
        xmax = xmin + 1.0
    if ymax - ymin < 1e-9:
        ymax = ymin + 1.0
    # pad
    xpad = (xmax - xmin) * 0.06
    ypad = (ymax - ymin) * 0.12
    xmin -= xpad; xmax += xpad; ymin -= ypad * 0.2; ymax += ypad
    if ymin > 0: ymin = 0.0

    def sx(x): return LEFT + (x - xmin) / (xmax - xmin) * PLOT_W
    def sy(y): return TOP + (ymax - y) / (ymax - ymin) * PLOT_H

    parts = _svg_open("transfer", "Transfer characteristic and bias line with Q-point")
    parts += _frame()
    parts += _ticks(xmin, xmax, ymin, ymax, "VGS (V)", "ID (mA)")
    parts.append(_poly([(sx(x), sy(_clamp(y, ymin, ymax))) for x, y in points], "#087d87"))
    if len(bias_points) >= 2:
        parts.append(_poly([(sx(x), sy(_clamp(y, ymin, ymax))) for x, y in bias_points], "#bd7332"))
    # axis at VGS=0 / ID=0
    if xmin <= 0 <= xmax:
        parts.append(f'<line x1="{sx(0):.2f}" y1="{TOP}" x2="{sx(0):.2f}" y2="{TOP+PLOT_H}" stroke="#9aa9b5" stroke-dasharray="4 4"/>')
    if ymin <= 0 <= ymax:
        parts.append(f'<line x1="{LEFT}" y1="{sy(0):.2f}" x2="{LEFT+PLOT_W}" y2="{sy(0):.2f}" stroke="#9aa9b5" stroke-dasharray="4 4"/>')
    if q and _finite(q.get("vgs")) and _finite(q.get("id_ma")):
        qx, qy = float(q["vgs"]), float(q["id_ma"])
        parts.append(f'<line x1="{sx(qx):.2f}" y1="{sy(qy):.2f}" x2="{sx(qx):.2f}" y2="{sy(0):.2f}" stroke="#8095a2" stroke-dasharray="5 5"/>')
        parts.append(f'<line x1="{LEFT}" y1="{sy(qy):.2f}" x2="{sx(qx):.2f}" y2="{sy(qy):.2f}" stroke="#8095a2" stroke-dasharray="5 5"/>')
        parts.append(f'<circle cx="{sx(qx):.2f}" cy="{sy(qy):.2f}" r="5.5" fill="#103658" stroke="#fff" stroke-width="2"/>')
        label = f"Q ({qx:.3g} V, {qy:.3g} mA)"
        px, py = sx(qx), sy(qy)
        if px > LEFT + PLOT_W - 155:
            lx, anchor = px - 10, "end"
        else:
            lx, anchor = px + 10, "start"
        ly = py + 18 if py < TOP + 34 else py - 12
        parts.append(
            f'<text x="{lx:.2f}" y="{ly:.2f}" text-anchor="{anchor}" font-size="12" '
            f'fill="#103658" font-weight="700" paint-order="stroke" stroke="#fff" '
            f'stroke-width="4" stroke-linejoin="round">{label}</text>'
        )
    parts.append(f'<text x="{LEFT+8}" y="{TOP+16}" font-size="12" fill="#087d87">Transfer curve</text>')
    parts.append(f'<text x="{LEFT+120}" y="{TOP+16}" font-size="12" fill="#bd7332">Bias line</text>')
    parts.append('</svg>')
    return "".join(parts)


def loadline_svg(result: Mapping) -> str:
    if result.get("status") in (None, "invalid"):
        return ""
    ld = result.get("load_line_data")
    if not isinstance(ld, Mapping):
        return ""
    vds = ld.get("vds") or []
    ids = ld.get("id_ma") or []
    q = ld.get("q")
    if len(vds) < 2 or len(vds) != len(ids):
        return ""
    points = [(float(x), float(y)) for x, y in zip(vds, ids) if _finite(x) and _finite(y)]
    if len(points) < 2:
        return ""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    if q and _finite(q.get("vds")) and _finite(q.get("id_ma")):
        xs.append(float(q["vds"])); ys.append(float(q["id_ma"]))
    xmin, xmax = 0.0, max(xs)
    ymin, ymax = 0.0, max(ys)
    if xmax < 1e-9: xmax = 1.0
    if ymax < 1e-9: ymax = 1.0
    xmax *= 1.08
    ymax *= 1.18

    def sx(x): return LEFT + (x - xmin) / (xmax - xmin) * PLOT_W
    def sy(y): return TOP + (ymax - y) / (ymax - ymin) * PLOT_H

    parts = _svg_open("loadline", "DC drain load line with Q-point")
    parts += _frame()
    parts += _ticks(xmin, xmax, ymin, ymax, "VDS (V)", "ID (mA)")
    parts.append(_poly([(sx(x), sy(y)) for x, y in points], "#4a6c9f"))
    if q and _finite(q.get("vds")) and _finite(q.get("id_ma")):
        qx, qy = float(q["vds"]), float(q["id_ma"])
        parts.append(f'<line x1="{sx(qx):.2f}" y1="{sy(qy):.2f}" x2="{sx(qx):.2f}" y2="{sy(0):.2f}" stroke="#8095a2" stroke-dasharray="5 5"/>')
        parts.append(f'<line x1="{LEFT}" y1="{sy(qy):.2f}" x2="{sx(qx):.2f}" y2="{sy(qy):.2f}" stroke="#8095a2" stroke-dasharray="5 5"/>')
        parts.append(f'<circle cx="{sx(qx):.2f}" cy="{sy(qy):.2f}" r="5.5" fill="#103658" stroke="#fff" stroke-width="2"/>')
        label = f"Q ({qx:.3g} V, {qy:.3g} mA)"
        px, py = sx(qx), sy(qy)
        if px > LEFT + PLOT_W - 155:
            lx, anchor = px - 10, "end"
        else:
            lx, anchor = px + 10, "start"
        ly = py + 18 if py < TOP + 34 else py - 12
        parts.append(
            f'<text x="{lx:.2f}" y="{ly:.2f}" text-anchor="{anchor}" font-size="12" '
            f'fill="#103658" font-weight="700" paint-order="stroke" stroke="#fff" '
            f'stroke-width="4" stroke-linejoin="round">{label}</text>'
        )
    parts.append(f'<text x="{LEFT+8}" y="{TOP+16}" font-size="12" fill="#4a6c9f">DC load line</text>')
    parts.append('</svg>')
    return "".join(parts)
