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

FLOAT_FIELDS = ("vdd", "rd", "rs", "r1", "r2", "rg", "vg", "idss", "vp", "vt", "k")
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


def _base_result(case: str) -> dict:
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
        "inputs_echo": {},
    }


def solve_case(case: str, raw: Mapping[str, str]) -> tuple[dict | None, dict[str, str]]:
    """Parse and solve one EE case. Returns (result, errors)."""
    meta = CASES.get(case)
    if meta is None:
        return None, {"case": "unknown case"}
    values, errors = parse_case_inputs(case, raw)
    if values is None:
        return None, errors
    return None, {"case": "not implemented"}
