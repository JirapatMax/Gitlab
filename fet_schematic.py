"""Server-rendered SVG schematics for Lab 06 FET bias cases."""

from __future__ import annotations

from collections.abc import Mapping

from fet_bias import CASES


def _fmt(value, unit=""):
    if value is None:
        return ""
    try:
        v = float(value)
    except Exception:
        return str(value)
    if abs(v - round(v)) < 1e-9:
        s = str(int(round(v)))
    else:
        s = f"{v:.4g}"
    return f"{s}{unit}" if unit else s


def _label(x, y, text, anchor="middle", size=12, color="#17344b", weight="400"):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{color}" font-weight="{weight}">{text}</text>'


def _resistor_v(x, y, h=50, label="", value=""):
    # vertical resistor box centered at x, top y
    parts = [f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y+10}" stroke="#17344b" stroke-width="2"/>']
    parts.append(f'<rect x="{x-8}" y="{y+10}" width="16" height="{h-20}" fill="#fff" stroke="#17344b" stroke-width="2"/>')
    parts.append(f'<line x1="{x}" y1="{y+h-10}" x2="{x}" y2="{y+h}" stroke="#17344b" stroke-width="2"/>')
    if label:
        parts.append(_label(x+14, y+h/2 - 2, label, anchor="start", size=12, color="#103658", weight="700"))
    if value:
        parts.append(_label(x+14, y+h/2 + 12, value, anchor="start", size=11, color="#486275"))
    return "".join(parts)


def _resistor_h(x, y, w=50, label="", value=""):
    parts = [f'<line x1="{x}" y1="{y}" x2="{x+10}" y2="{y}" stroke="#17344b" stroke-width="2"/>']
    parts.append(f'<rect x="{x+10}" y="{y-8}" width="{w-20}" height="16" fill="#fff" stroke="#17344b" stroke-width="2"/>')
    parts.append(f'<line x1="{x+w-10}" y1="{y}" x2="{x+w}" y2="{y}" stroke="#17344b" stroke-width="2"/>')
    if label:
        parts.append(_label(x+w/2, y-14, label, anchor="middle", size=12, color="#103658", weight="700"))
    if value:
        parts.append(_label(x+w/2, y+24, value, anchor="middle", size=11, color="#486275"))
    return "".join(parts)


def _ground(x, y):
    return (
        f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y+8}" stroke="#17344b" stroke-width="2"/>'
        f'<line x1="{x-14}" y1="{y+8}" x2="{x+14}" y2="{y+8}" stroke="#17344b" stroke-width="2"/>'
        f'<line x1="{x-9}" y1="{y+14}" x2="{x+9}" y2="{y+14}" stroke="#17344b" stroke-width="2"/>'
        f'<line x1="{x-4}" y1="{y+20}" x2="{x+4}" y2="{y+20}" stroke="#17344b" stroke-width="2"/>'
    )


def _vdd(x, y, label="VDD"):
    return (
        f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y+12}" stroke="#17344b" stroke-width="2"/>'
        f'<line x1="{x-14}" y1="{y}" x2="{x+14}" y2="{y}" stroke="#17344b" stroke-width="2"/>'
        + _label(x, y-6, label, size=12, color="#103658", weight="700")
    )


def _jfet_symbol(x, y):
    # x,y is center reference near gate terminal point
    # Drain up at (x+40,y-35), Source down at (x+40,y+35), Gate left at (x-10,y)
    parts = [f'<g class="jfet-symbol">']
    parts.append(f'<line x1="{x+20}" y1="{y-28}" x2="{x+20}" y2="{y+28}" stroke="#17344b" stroke-width="3"/>')  # channel
    parts.append(f'<line x1="{x-10}" y1="{y}" x2="{x+20}" y2="{y}" stroke="#17344b" stroke-width="2"/>')  # gate lead
    parts.append(f'<polygon points="{x+14},{y} {x+4},{y-5} {x+4},{y+5}" fill="#17344b"/>')  # arrow pointing in (n-channel JFET)
    parts.append(f'<line x1="{x+20}" y1="{y-22}" x2="{x+40}" y2="{y-22}" stroke="#17344b" stroke-width="2"/>')
    parts.append(f'<line x1="{x+40}" y1="{y-22}" x2="{x+40}" y2="{y-45}" stroke="#17344b" stroke-width="2"/>')  # drain up
    parts.append(f'<line x1="{x+20}" y1="{y+22}" x2="{x+40}" y2="{y+22}" stroke="#17344b" stroke-width="2"/>')
    parts.append(f'<line x1="{x+40}" y1="{y+22}" x2="{x+40}" y2="{y+45}" stroke="#17344b" stroke-width="2"/>')  # source down
    parts.append(_label(x-14, y-8, "G", anchor="end", size=11))
    parts.append(_label(x+46, y-30, "D", anchor="start", size=11))
    parts.append(_label(x+46, y+36, "S", anchor="start", size=11))
    parts.append('</g>')
    return "".join(parts), (x-10, y), (x+40, y-45), (x+40, y+45)


def _mosfet_symbol(x, y, enhancement=True):
    parts = [f'<g class="mosfet-symbol">']
    # gate plate separated
    parts.append(f'<line x1="{x-10}" y1="{y}" x2="{x+8}" y2="{y}" stroke="#17344b" stroke-width="2"/>')  # gate lead
    parts.append(f'<line x1="{x+8}" y1="{y-20}" x2="{x+8}" y2="{y+20}" stroke="#17344b" stroke-width="2"/>')  # gate plate
    # channel/body
    channel_dash = "" if not enhancement else ' stroke-dasharray="4 3"'
    # For MOSFET symbol show separated channel segments (enhancement look) / connected for depletion
    if enhancement:
        parts.append(f'<line x1="{x+16}" y1="{y-22}" x2="{x+16}" y2="{y-10}" stroke="#17344b" stroke-width="3"/>')
        parts.append(f'<line x1="{x+16}" y1="{y-6}" x2="{x+16}" y2="{y+6}" stroke="#17344b" stroke-width="3"/>')
        parts.append(f'<line x1="{x+16}" y1="{y+10}" x2="{x+16}" y2="{y+22}" stroke="#17344b" stroke-width="3"/>')
    else:
        parts.append(f'<line x1="{x+16}" y1="{y-22}" x2="{x+16}" y2="{y+22}" stroke="#17344b" stroke-width="3"/>')
    parts.append(f'<line x1="{x+16}" y1="{y-22}" x2="{x+40}" y2="{y-22}" stroke="#17344b" stroke-width="2"/>')
    parts.append(f'<line x1="{x+40}" y1="{y-22}" x2="{x+40}" y2="{y-45}" stroke="#17344b" stroke-width="2"/>')
    parts.append(f'<line x1="{x+16}" y1="{y+22}" x2="{x+40}" y2="{y+22}" stroke="#17344b" stroke-width="2"/>')
    parts.append(f'<line x1="{x+40}" y1="{y+22}" x2="{x+40}" y2="{y+45}" stroke="#17344b" stroke-width="2"/>')
    # body/source link
    parts.append(f'<line x1="{x+16}" y1="{y}" x2="{x+40}" y2="{y}" stroke="#17344b" stroke-width="2"/>')
    parts.append(f'<line x1="{x+40}" y1="{y}" x2="{x+40}" y2="{y+22}" stroke="#17344b" stroke-width="2"/>')
    parts.append(f'<polygon points="{x+28},{y} {x+36},{y-4} {x+36},{y+4}" fill="#17344b"/>')  # body arrow
    parts.append(_label(x-14, y-8, "G", anchor="end", size=11))
    parts.append(_label(x+46, y-30, "D", anchor="start", size=11))
    parts.append(_label(x+46, y+36, "S", anchor="start", size=11))
    parts.append('</g>')
    return "".join(parts), (x-10, y), (x+40, y-45), (x+40, y+45)


def schematic_svg(case: str, values: Mapping) -> str:
    meta = CASES.get(case)
    if not meta:
        return ""
    device = meta["device"]
    bias = meta["bias"]
    vdd = values.get("vdd_v")
    rd = values.get("rd_kohm")
    rs = values.get("rs_kohm", 0.0)
    r1 = values.get("r1_kohm")
    r2 = values.get("r2_kohm")
    rg = values.get("rg_kohm")
    vg = values.get("vg_v")

    w, h = 520, 360
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{meta["label"]} schematic">']
    parts.append(f'<rect width="{w}" height="{h}" fill="#fbfdff" stroke="#ccdce5" rx="8"/>')
    parts.append(_label(w/2, 24, meta["label"], size=15, color="#103658", weight="700"))

    # transistor position
    tx, ty = 300, 185
    if device == "jfet":
        sym, g, d, s = _jfet_symbol(tx, ty)
    else:
        sym, g, d, s = _mosfet_symbol(tx, ty, enhancement=(device == "emosfet"))
    parts.append(sym)

    gx, gy = g
    dx, dy = d
    sx, sy = s

    # VDD rail and RD
    parts.append(_vdd(dx, 40, f"VDD={_fmt(vdd,'V')}"))
    parts.append(f'<line x1="{dx}" y1="52" x2="{dx}" y2="{dy-55}" stroke="#17344b" stroke-width="2"/>')
    parts.append(_resistor_v(dx, dy-55, 55, "RD", _fmt(rd, "kΩ")))
    # drain node dot
    parts.append(f'<circle cx="{dx}" cy="{dy-55}" r="3" fill="#17344b"/>')

    # source to RS / ground
    if rs and float(rs) > 0:
        parts.append(f'<line x1="{sx}" y1="{sy}" x2="{sx}" y2="{sy+10}" stroke="#17344b" stroke-width="2"/>')
        parts.append(_resistor_v(sx, sy+10, 55, "RS", _fmt(rs, "kΩ")))
        parts.append(f'<line x1="{sx}" y1="{sy+65}" x2="{sx}" y2="{sy+80}" stroke="#17344b" stroke-width="2"/>')
        parts.append(_ground(sx, sy+80))
    else:
        parts.append(f'<line x1="{sx}" y1="{sy}" x2="{sx}" y2="{sy+35}" stroke="#17344b" stroke-width="2"/>')
        parts.append(_ground(sx, sy+35))
        parts.append(_label(sx+10, sy+18, "RS=0" if rs is not None else "", anchor="start", size=10, color="#486275"))

    # gate-side wiring by bias
    if bias == "fixed":
        # show gate voltage source/reference
        parts.append(f'<line x1="{gx}" y1="{gy}" x2="{gx-80}" y2="{gy}" stroke="#17344b" stroke-width="2"/>')
        if rg and float(rg) > 0:
            parts.append(_resistor_h(gx-140, gy, 60, "RG", _fmt(rg, "kΩ")))
            parts.append(f'<line x1="{gx-140}" y1="{gy}" x2="{gx-170}" y2="{gy}" stroke="#17344b" stroke-width="2"/>')
            vx = gx-170
        else:
            vx = gx-80
        parts.append(f'<line x1="{vx}" y1="{gy}" x2="{vx}" y2="{gy+20}" stroke="#17344b" stroke-width="2"/>')
        parts.append(f'<circle cx="{vx}" cy="{gy+20}" r="16" fill="#fff" stroke="#17344b" stroke-width="2"/>')
        parts.append(_label(vx, gy+24, "+ -", size=10, color="#17344b"))
        parts.append(_label(vx-26, gy+24, f"VG={_fmt(vg,'V')}", anchor="end", size=11, color="#103658", weight="700"))
        parts.append(f'<line x1="{vx}" y1="{gy+36}" x2="{vx}" y2="{gy+55}" stroke="#17344b" stroke-width="2"/>')
        parts.append(_ground(vx, gy+55))

    elif bias == "self":
        # gate goes to ground through RG (or directly)
        parts.append(f'<line x1="{gx}" y1="{gy}" x2="{gx-60}" y2="{gy}" stroke="#17344b" stroke-width="2"/>')
        parts.append(f'<line x1="{gx-60}" y1="{gy}" x2="{gx-60}" y2="{gy+40}" stroke="#17344b" stroke-width="2"/>')
        rg_val = rg if rg is not None else 1000
        parts.append(_resistor_v(gx-60, gy+40, 55, "RG", _fmt(rg_val, "kΩ")))
        parts.append(f'<line x1="{gx-60}" y1="{gy+95}" x2="{gx-60}" y2="{gy+110}" stroke="#17344b" stroke-width="2"/>')
        parts.append(_ground(gx-60, gy+110))
        parts.append(_label(gx-95, gy-10, "VG≈0", anchor="end", size=11, color="#486275"))

    elif bias == "voltage_divider":
        # gate node connected to divider
        parts.append(f'<line x1="{gx}" y1="{gy}" x2="{gx-60}" y2="{gy}" stroke="#17344b" stroke-width="2"/>')
        parts.append(f'<circle cx="{gx-60}" cy="{gy}" r="3" fill="#17344b"/>')
        # up to R1 to VDD
        parts.append(f'<line x1="{gx-60}" y1="{gy}" x2="{gx-60}" y2="{gy-75}" stroke="#17344b" stroke-width="2"/>')
        parts.append(_resistor_v(gx-60, gy-145, 70, "R1", _fmt(r1, "kΩ")))
        parts.append(f'<line x1="{gx-60}" y1="{gy-145}" x2="{gx-60}" y2="52" stroke="#17344b" stroke-width="2"/>')
        parts.append(f'<line x1="{gx-60}" y1="52" x2="{dx}" y2="52" stroke="#17344b" stroke-width="2"/>')
        parts.append(f'<circle cx="{gx-60}" cy="52" r="3" fill="#17344b"/>')
        # down to R2 to ground
        parts.append(f'<line x1="{gx-60}" y1="{gy}" x2="{gx-60}" y2="{gy+25}" stroke="#17344b" stroke-width="2"/>')
        parts.append(_resistor_v(gx-60, gy+25, 70, "R2", _fmt(r2, "kΩ")))
        parts.append(f'<line x1="{gx-60}" y1="{gy+95}" x2="{gx-60}" y2="{gy+110}" stroke="#17344b" stroke-width="2"/>')
        parts.append(_ground(gx-60, gy+110))

    elif bias == "drain_feedback":
        # drain feedback: gate connected to drain through RG
        parts.append(f'<line x1="{gx}" y1="{gy}" x2="{gx-90}" y2="{gy}" stroke="#17344b" stroke-width="2"/>')
        parts.append(f'<line x1="{gx-90}" y1="{gy}" x2="{gx-90}" y2="{dy-55}" stroke="#17344b" stroke-width="2"/>')
        parts.append(_resistor_h(gx-90, dy-55, 90, "RG", _fmt(rg, "kΩ") if rg else "(large)"))
        parts.append(f'<line x1="{gx}" y1="{dy-55}" x2="{dx}" y2="{dy-55}" stroke="#17344b" stroke-width="2"/>')
        parts.append(_label(gx-120, gy+20, "drain feedback", anchor="start", size=10, color="#a65a2c"))
        parts.append(_label(gx-120, gy+34, "VG≈VD", anchor="start", size=10, color="#486275"))

    # generic labels
    parts.append(_label(20, h-12, f"Case {case} | {device.upper()} | {bias}", anchor="start", size=11, color="#486275"))
    parts.append('</svg>')
    return "".join(parts)
