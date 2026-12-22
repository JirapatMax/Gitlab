from fet_schematic import schematic_svg


def test_jfet_symbol_distinct_from_mosfet():
    j = schematic_svg("EE02", {"vdd_v": 15, "rd_kohm": 2, "rs_kohm": 1})
    m = schematic_svg("EE07", {"vdd_v": 15, "rd_kohm": 2, "rs_kohm": 0})
    assert "<svg" in j and "<svg" in m
    assert j != m
    assert "mosfet-" in m
    assert "jfet-" in j


def test_ee09_shows_drain_feedback_connection():
    s = schematic_svg("EE09", {"vdd_v": 12, "rd_kohm": 2, "rs_kohm": 0, "rg_kohm": 1000})
    assert "RG" in s
    assert "feedback" in s.lower()
