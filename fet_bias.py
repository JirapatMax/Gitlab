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


def solve_case(case: str, raw: Mapping[str, str]) -> tuple[dict | None, dict[str, str]]:
    """Parse and solve one EE case. Returns (result, errors)."""
    meta = CASES.get(case)
    if meta is None:
        return None, {"case": "unknown case"}
    return None, {"case": "not implemented"}
