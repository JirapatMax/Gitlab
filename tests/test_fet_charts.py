from fet_bias import solve_case
from fet_charts import loadline_svg, transfer_svg


def test_transfer_svg_contains_q_and_axes():
    r, _ = solve_case("EE02", {"vdd": "15", "rd": "2", "rs": "1", "idss": "8", "vp": "-4"})
    svg = transfer_svg(r)
    assert "<svg" in svg and "VGS" in svg and "ID" in svg
    assert "Q" in svg


def test_loadline_svg_contains_q():
    r, _ = solve_case("EE02", {"vdd": "15", "rd": "2", "rs": "1", "idss": "8", "vp": "-4"})
    svg = loadline_svg(r)
    assert "<svg" in svg and "VDS" in svg and "Q" in svg


def test_invalid_result_returns_empty_svg():
    assert transfer_svg({"status": "invalid"}) == ""
    assert loadline_svg({"status": "invalid"}) == ""
