"""FET DC bias solver for Lab 06 (JFET / d-MOSFET / e-MOSFET).

All public results use locked schema keys and units:
voltages in V, resistances entered as kOhm, currents in mA, K in mA/V^2.
"""

from __future__ import annotations

import math
from typing import Mapping

CASES = {
    "EE01": {"case": "EE01", "device": "jfet", "bias": "fixed", "label": "JFET Fixed Bias"},
    "EE02": {"case": "EE02", "device": "jfet", "bias": "self", "label": "JFET Self-Bias"},
    "EE03": {"case": "EE03", "device": "jfet", "bias": "voltage_divider", "label": "JFET Voltage-Divider Bias"},
    "EE04": {"case": "EE04", "device": "dmosfet", "bias": "fixed", "label": "d-MOSFET Fixed Bias"},
    "EE05": {"case": "EE05", "device": "dmosfet", "bias": "self", "label": "d-MOSFET Self-Bias"},
    "EE06": {"case": "EE06", "device": "dmosfet", "bias": "voltage_divider", "label": "d-MOSFET Voltage-Divider Bias"},
    "EE07": {"case": "EE07", "device": "emosfet", "bias": "fixed", "label": "e-MOSFET Fixed Bias"},
    "EE08": {"case": "EE08", "device": "emosfet", "bias": "voltage_divider", "label": "e-MOSFET Voltage-Divider Bias"},
    "EE09": {"case": "EE09", "device": "emosfet", "bias": "drain_feedback", "label": "e-MOSFET Drain Feedback Bias"},
}

RESULT_KEYS = (
    "case", "device", "bias", "idq_ma", "vgsq_v", "vdsq_v", "vg_v", "vs_v", "vd_v",
    "status", "warnings", "curve_data", "load_line_data", "equations", "inputs_echo",
)

# Required raw fields per case. RG is optional (display only / I_G ~ 0).
REQUIRED_FIELDS = {
    "EE01": ("vdd", "rd", "rs", "idss", "vp", "vg"),
    "EE02": ("vdd", "rd", "rs", "idss", "vp"),
    "EE03": ("vdd", "rd", "rs", "r1", "r2", "idss", "vp"),
    "EE04": ("vdd", "rd", "rs", "idss", "vp", "vg"),
    "EE05": ("vdd", "rd", "rs", "idss", "vp"),
    "EE06": ("vdd", "rd", "rs", "r1", "r2", "idss", "vp"),
    "EE07": ("vdd", "rd", "rs", "vt", "k", "vg"),
    "EE08": ("vdd", "rd", "rs", "r1", "r2", "vt", "k"),
    "EE09": ("vdd", "rd", "rs", "vt", "k"),
}

POSITIVE_FIELDS = {"vdd", "rd", "r1", "r2", "idss", "vt", "k"}
NONNEGATIVE_FIELDS = {"rs", "rg"}
NEGATIVE_FIELDS = {"vp"}


def _read_number(raw: Mapping[str, str], name: str, errors: dict[str, str]) -> float | None:
    text = (raw.get(name) or "").strip()
    if not text:
        errors[name] = "required"
        return None
    try:
        value = float(text)
    except ValueError:
        errors[name] = "must be a number"
        return None
    if not math.isfinite(value):
        errors[name] = "must be a finite number"
        return None
    return value


def parse_case_inputs(case: str, raw: Mapping[str, str]) -> tuple[dict[str, float] | None, dict[str, str]]:
    """Validate and normalize inputs for a case.

    Returns (values, errors). values uses normalized keys like vdd_v, rd_kohm, k_mav2.
    """
    if case not in CASES:
        return None, {"case": "unknown case"}

    errors: dict[str, str] = {}
    values: dict[str, float] = {}
    for name in REQUIRED_FIELDS[case]:
        value = _read_number(raw, name, errors)
        if value is None:
            continue
        if name in POSITIVE_FIELDS and value <= 0:
            errors[name] = "must be greater than 0"
        elif name in NONNEGATIVE_FIELDS and value < 0:
            errors[name] = "must be at least 0"
        elif name in NEGATIVE_FIELDS and value >= 0:
            errors[name] = "must be negative (V_GS(off) for N-channel)"
        # vg can be any finite value (including positive for d-MOSFET)
        values[name] = value

    # Optional RG
    if (raw.get("rg") or "").strip():
        rg = _read_number(raw, "rg", errors)
        if rg is not None:
            if rg < 0:
                errors["rg"] = "must be at least 0"
            else:
                values["rg"] = rg

    if errors:
        return None, errors

    normalized = {
        "vdd_v": values["vdd"],
        "rd_kohm": values["rd"],
        "rs_kohm": values.get("rs", 0.0),
        "r1_kohm": values.get("r1"),
        "r2_kohm": values.get("r2"),
        "rg_kohm": values.get("rg"),
        "vg_v": values.get("vg"),
        "idss_ma": values.get("idss"),
        "vp_v": values.get("vp"),
        "vt_v": values.get("vt"),
        "k_mav2": values.get("k"),
    }
    return normalized, {}


def _base_result(case: str, inputs_echo: dict | None = None) -> dict:
    meta = CASES[case]
    return {
        "case": case,
        "device": meta["device"],
        "bias": meta["bias"],
        "idq_ma": 0.0,
        "vgsq_v": 0.0,
        "vdsq_v": 0.0,
        "vg_v": 0.0,
        "vs_v": 0.0,
        "vd_v": 0.0,
        "status": "invalid",
        "warnings": [],
        "curve_data": {"vgs": [], "id_ma": [], "bias_vgs": [], "bias_id_ma": [], "q": None},
        "load_line_data": {"vds": [], "id_ma": [], "q": None},
        "equations": [],
        "inputs_echo": inputs_echo or {},
    }


def _shockley_id(idss_ma: float, vgs_v: float, vp_v: float) -> float:
    return idss_ma * (1.0 - vgs_v / vp_v) ** 2


def _solve_quadratic(a: float, b: float, c: float) -> list[float]:
    if abs(a) < 1e-15:
        if abs(b) < 1e-15:
            return []
        return [-c / b]
    disc = b * b - 4 * a * c
    if disc < -1e-9:
        return []
    if disc < 0:
        disc = 0.0
    s = math.sqrt(disc)
    return [(-b - s) / (2 * a), (-b + s) / (2 * a)]


def _node_voltages(vdd_v: float, id_ma: float, rd_kohm: float, rs_kohm: float, vg_v: float) -> tuple[float, float, float, float]:
    vs_v = id_ma * rs_kohm
    vd_v = vdd_v - id_ma * rd_kohm
    vds_v = vdd_v - id_ma * (rd_kohm + rs_kohm)
    vgs_v = vg_v - vs_v
    return vg_v, vs_v, vd_v, vds_v


def _pick_shockley_root(roots: list[float], *, device: str, vp_v: float, vg_v: float, rs_kohm: float,
                        vdd_v: float, rd_kohm: float) -> tuple[float | None, str | None]:
    candidates = []
    for id_ma in roots:
        if not math.isfinite(id_ma) or id_ma < -1e-9:
            continue
        id_ma = max(0.0, id_ma)
        vgs_v = vg_v - id_ma * rs_kohm
        vs_v = id_ma * rs_kohm
        vd_v = vdd_v - id_ma * rd_kohm
        vds_v = vdd_v - id_ma * (rd_kohm + rs_kohm)
        if device == "jfet":
            # N-channel JFET: gate-source must not be forward biased in normal operation; VGS between VP and 0.
            if vgs_v < vp_v - 1e-9 or vgs_v > 1e-9:
                continue
        else:
            # d-MOSFET: VGS can be positive or negative but must stay above pinch-off for conduction model use.
            if vgs_v < vp_v - 1e-9:
                # below pinch-off is cutoff-ish for this model; allow as candidate but will be handled
                pass
        if vds_v < -1e-9 or vd_v < -1e-9:
            continue
        candidates.append((id_ma, vgs_v, vds_v))
    if not candidates:
        return None, "No physical root found for the selected model/inputs."
    # Prefer root that satisfies saturation condition and, for JFET, is in [VP,0].
    def score(item):
        id_ma, vgs_v, vds_v = item
        sat_ok = vds_v >= (vgs_v - vp_v) - 1e-9
        in_range = (vp_v - 1e-9 <= vgs_v <= 1e-9) if device == "jfet" else (vgs_v >= vp_v - 1e-9)
        return (0 if sat_ok else 1, 0 if in_range else 1, abs(id_ma))
    candidates.sort(key=score)
    return candidates[0][0], None


def _shockley_solution(case: str, values: dict[str, float]) -> dict:
    result = _base_result(case, inputs_echo=values.copy())
    vdd = values["vdd_v"]
    rd = values["rd_kohm"]
    rs = values["rs_kohm"]
    idss = values["idss_ma"]
    vp = values["vp_v"]
    meta = CASES[case]
    device = meta["device"]
    bias = meta["bias"]

    if bias == "fixed":
        vg = values["vg_v"]
        eq_bias = "VGS = VG - ID*RS"
    elif bias == "self":
        vg = 0.0
        eq_bias = "VG = 0, VGS = -ID*RS"
    elif bias == "voltage_divider":
        r1 = values["r1_kohm"]
        r2 = values["r2_kohm"]
        vg = vdd * r2 / (r1 + r2)
        eq_bias = "VG = VDD*R2/(R1+R2), VGS = VG - ID*RS"
    else:
        result["warnings"] = [f"Unsupported bias for Shockley solver: {bias}"]
        return result

    # ID = IDSS*(1 - (VG - ID*RS)/VP)^2
    # => rs^2*ID^2 + (2*rs*(VP-VG) - VP^2/IDSS)*ID + (VP-VG)^2 = 0
    A = rs * rs
    Bcoef = 2 * rs * (vp - vg) - (vp * vp) / idss
    Ccoef = (vp - vg) * (vp - vg)
    roots = _solve_quadratic(A, Bcoef, Ccoef) if abs(A) > 1e-15 else [idss * (1 - (vg - 0) / vp) ** 2]
    idq, err = _pick_shockley_root(roots, device=device, vp_v=vp, vg_v=vg, rs_kohm=rs, vdd_v=vdd, rd_kohm=rd)
    if idq is None:
        result.update({"vg_v": vg, "status": "no_physical_root", "warnings": [err or "No physical root."], "equations": [eq_bias, "ID = IDSS*(1 - VGS/VP)^2"]})
        result["curve_data"] = _shockley_curve_data(idss, vp, vg, rs, idq_ma=None, vgsq_v=None, device=device)
        result["load_line_data"] = _load_line_data(vdd, rd, rs, idq_ma=None, vdsq_v=None)
        return result

    vgs = vg - idq * rs
    vs = idq * rs
    vd = vdd - idq * rd
    vds = vdd - idq * (rd + rs)

    warnings: list[str] = []
    status = "ok"
    if vds < -1e-9:
        status = "invalid"
        warnings.append("VDS is negative; check supply/resistor values.")
    elif vds < (vgs - vp) - 1e-9:
        status = "region_not_satisfied"
        warnings.append(f"Saturation condition not satisfied: VDS={vds:.4g} V < VGS-VP={vgs-vp:.4g} V. Shockley saturation model may not apply.")
    if device == "jfet" and vgs > 1e-9:
        status = "invalid"
        warnings.append("JFET N-channel requires VGS <= 0 for normal reverse-biased gate operation.")
    if device == "jfet" and vgs < vp - 1e-9:
        status = "cutoff"
        warnings.append("VGS is below VP (cutoff).")
        idq = 0.0
        vgs = vg - idq * rs
        vs = 0.0
        vd = vdd
        vds = vdd
    if device == "dmosfet" and vgs < vp - 1e-9:
        status = "cutoff"
        warnings.append("VGS is below VP (cutoff).")
        idq = 0.0
        vgs = vg - idq * rs
        vs = 0.0
        vd = vdd
        vds = vdd

    result.update({
        "idq_ma": idq,
        "vgsq_v": vgs,
        "vdsq_v": vds,
        "vg_v": vg,
        "vs_v": vs,
        "vd_v": vd,
        "status": status,
        "warnings": warnings,
        "equations": ["ID = IDSS*(1 - VGS/VP)^2", eq_bias, "VDS = VDD - ID*(RD+RS)"],
        "curve_data": _shockley_curve_data(idss, vp, vg, rs, idq_ma=idq, vgsq_v=vgs, device=device),
        "load_line_data": _load_line_data(vdd, rd, rs, idq_ma=idq, vdsq_v=vds),
    })
    return result


def _shockley_curve_data(idss: float, vp: float, vg: float, rs: float, *, idq_ma: float | None, vgsq_v: float | None,
                         device: str = "dmosfet") -> dict:
    vgs_min = min(vp * 1.1, -abs(vp) * 1.1)
    if device == "jfet":
        vgs_max = 0.0
        if vgsq_v is not None and vgsq_v > 0.0:
            vgs_max = vgsq_v + 0.5
    else:
        vgs_max = max(0.5, abs(vp) * 0.5)
    # include Q
    if vgsq_v is not None:
        vgs_min = min(vgs_min, vgsq_v - 0.5)
        if device != "jfet":
            vgs_max = max(vgs_max, vgsq_v + 0.5)
    steps = 120
    vgs_vals = [vgs_min + i * (vgs_max - vgs_min) / steps for i in range(steps + 1)]
    id_vals = []
    for vgs in vgs_vals:
        if vgs < vp:
            id_vals.append(0.0)
        else:
            id_vals.append(_shockley_id(idss, vgs, vp))
    # bias line: VGS = VG - ID*RS => ID = (VG - VGS)/RS (or vertical line when RS==0)
    bias_vgs = []
    bias_id = []
    if abs(rs) < 1e-12:
        # fixed VGS
        x = vg
        for y in [0.0, max(id_vals + [idq_ma or 0.0]) * 1.1 + 0.1]:
            bias_vgs.append(x)
            bias_id.append(y)
    else:
        for vgs in vgs_vals:
            id_line = (vg - vgs) / rs
            bias_vgs.append(vgs)
            bias_id.append(id_line)
    q = {"vgs": vgsq_v, "id_ma": idq_ma} if idq_ma is not None and vgsq_v is not None else None
    return {"vgs": vgs_vals, "id_ma": id_vals, "bias_vgs": bias_vgs, "bias_id_ma": bias_id, "q": q}


def _load_line_data(vdd: float, rd: float, rs: float, *, idq_ma: float | None, vdsq_v: float | None) -> dict:
    rtotal = rd + rs
    id_max = (vdd / rtotal) if rtotal > 1e-12 else 0.0
    vds_vals = [0.0, vdd]
    id_vals = [id_max, 0.0]
    q = {"vds": vdsq_v, "id_ma": idq_ma} if idq_ma is not None and vdsq_v is not None else None
    return {"vds": vds_vals, "id_ma": id_vals, "q": q}


def _emos_curve_data(k: float, vt: float, vg: float, rs: float, *, idq_ma: float | None, vgsq_v: float | None,
                     vgs_override_max: float | None = None) -> dict:
    vgs_min = min(-0.5, vt - 1.0)
    vgs_max = max(vt + 3.0, vg + 1.0, (vgsq_v or vt) + 1.5)
    if vgs_override_max is not None:
        vgs_max = max(vgs_max, vgs_override_max)
    if vgsq_v is not None:
        vgs_min = min(vgs_min, vgsq_v - 0.5)
        vgs_max = max(vgs_max, vgsq_v + 0.5)
    steps = 120
    vgs_vals = [vgs_min + i * (vgs_max - vgs_min) / steps for i in range(steps + 1)]
    id_vals = [k * (vgs - vt) ** 2 if vgs > vt else 0.0 for vgs in vgs_vals]
    bias_vgs: list[float] = []
    bias_id: list[float] = []
    if abs(rs) < 1e-12:
        x = vg
        max_id = max(id_vals + [idq_ma or 0.0]) * 1.1 + 0.1
        bias_vgs = [x, x]
        bias_id = [0.0, max_id]
    else:
        for vgs in vgs_vals:
            bias_vgs.append(vgs)
            bias_id.append((vg - vgs) / rs)
    q = {"vgs": vgsq_v, "id_ma": idq_ma} if idq_ma is not None and vgsq_v is not None else None
    return {"vgs": vgs_vals, "id_ma": id_vals, "bias_vgs": bias_vgs, "bias_id_ma": bias_id, "q": q}


def _emos_solution(case: str, values: dict[str, float]) -> dict:
    result = _base_result(case, inputs_echo=values.copy())
    vdd = values["vdd_v"]
    rd = values["rd_kohm"]
    rs = values["rs_kohm"]
    vt = values["vt_v"]
    k = values["k_mav2"]
    bias = CASES[case]["bias"]

    if bias == "fixed":
        vg = values["vg_v"]
        source_a = vg
        source_b = rs
        eq_bias = "VGS = VG - ID*RS"
    elif bias == "voltage_divider":
        r1 = values["r1_kohm"]
        r2 = values["r2_kohm"]
        vg = vdd * r2 / (r1 + r2)
        source_a = vg
        source_b = rs
        eq_bias = "VG = VDD*R2/(R1+R2), VGS = VG - ID*RS"
    elif bias == "drain_feedback":
        # Source grounded, gate tied to drain through RG (IG~0): VGS = VD = VDD - ID*RD
        vg = None  # determined by operating point
        source_a = vdd
        source_b = rd
        eq_bias = "VGS = VD = VDD - ID*RD (drain-to-gate feedback, IG~0)"
    else:
        result["warnings"] = [f"Unsupported bias for e-MOSFET solver: {bias}"]
        return result

    # ID = K*((A - B*ID) - VT)^2
    # B^2*K*ID^2 - (2*B*K*(A-VT) + 1)*ID + K*(A-VT)^2 = 0
    Acoef = source_b * source_b * k
    Bcoef = -(2 * source_b * k * (source_a - vt) + 1)
    Ccoef = k * (source_a - vt) * (source_a - vt)
    roots = _solve_quadratic(Acoef, Bcoef, Ccoef) if abs(Acoef) > 1e-15 else [k * (source_a - vt) ** 2]

    candidates = []
    for id_ma in roots:
        if not math.isfinite(id_ma) or id_ma < -1e-9:
            continue
        id_ma = max(0.0, id_ma)
        if bias == "drain_feedback":
            vgs = vdd - id_ma * rd
            vg_calc = vgs
            vs = 0.0
            vd = vdd - id_ma * rd
            vds = vd - vs
        else:
            vgs = source_a - id_ma * source_b
            vg_calc = source_a
            vs = id_ma * rs
            vd = vdd - id_ma * rd
            vds = vdd - id_ma * (rd + rs)
        if vgs <= vt + 1e-9:
            continue
        if vds < -1e-9 or vd < -1e-9:
            continue
        candidates.append((id_ma, vgs, vg_calc, vs, vd, vds))

    if not candidates:
        # cutoff / no physical root
        if bias == "drain_feedback":
            vgs = vdd
            vg_calc = vdd
            vs = 0.0
            vd = vdd
            vds = vdd
        else:
            vg_calc = source_a
            vgs = source_a  # with ID=0
            vs = 0.0
            vd = vdd
            vds = vdd
        status = "cutoff" if vgs <= vt + 1e-9 else "no_physical_root"
        warnings = ["Cutoff: VGS <= VT, so IDQ = 0 (enhancement MOSFET off)."] if status == "cutoff" else ["No physical root found for the selected model/inputs."]
        result.update({
            "idq_ma": 0.0, "vgsq_v": vgs, "vdsq_v": vds, "vg_v": vg_calc, "vs_v": vs, "vd_v": vd,
            "status": status, "warnings": warnings,
            "equations": ["ID = K*(VGS - VT)^2 (for VGS > VT), else 0", eq_bias, "VDS = VDD - ID*(RD+RS)"],
            "curve_data": _emos_curve_data(k, vt, source_a, source_b, idq_ma=0.0 if status == "cutoff" else None, vgsq_v=vgs if status == "cutoff" else None),
            "load_line_data": _load_line_data(vdd, rd, rs, idq_ma=0.0 if status == "cutoff" else None, vdsq_v=vds if status == "cutoff" else None),
        })
        return result

    # choose root satisfying saturation condition if possible
    def score(item):
        id_ma, vgs, _vg_calc, _vs, _vd, vds = item
        sat_ok = vds >= (vgs - vt) - 1e-9
        return (0 if sat_ok else 1, abs(id_ma))
    candidates.sort(key=score)
    idq, vgs, vg_calc, vs, vd, vds = candidates[0]

    warnings = []
    status = "ok"
    if vds < -1e-9:
        status = "invalid"
        warnings.append("VDS is negative; check supply/resistor values.")
    elif vds < (vgs - vt) - 1e-9:
        status = "region_not_satisfied"
        warnings.append(f"Saturation condition not satisfied: VDS={vds:.4g} V < VGS-VT={vgs-vt:.4g} V. Square-law saturation model may not apply.")

    result.update({
        "idq_ma": idq,
        "vgsq_v": vgs,
        "vdsq_v": vds,
        "vg_v": vg_calc,
        "vs_v": vs,
        "vd_v": vd,
        "status": status,
        "warnings": warnings,
        "equations": ["ID = K*(VGS - VT)^2 (for VGS > VT)", eq_bias, "VDS = VDD - ID*(RD+RS)"],
        "curve_data": _emos_curve_data(k, vt, source_a, source_b, idq_ma=idq, vgsq_v=vgs),
        "load_line_data": _load_line_data(vdd, rd, rs, idq_ma=idq, vdsq_v=vds),
    })
    return result


def solve_case(case: str, raw: Mapping[str, str]) -> tuple[dict | None, dict[str, str]]:
    """Parse and solve one EE case. Returns (result, errors)."""
    meta = CASES.get(case)
    if meta is None:
        return None, {"case": "unknown case"}
    values, errors = parse_case_inputs(case, raw)
    if values is None:
        return None, errors

    if meta["device"] in ("jfet", "dmosfet"):
        return _shockley_solution(case, values), {}
    if meta["device"] == "emosfet":
        return _emos_solution(case, values), {}

    return None, {"case": "not implemented"}
