from fet_bias import CASES, RESULT_KEYS, parse_case_inputs, solve_case


def test_cases_cover_ee01_to_ee09():
    assert [f"EE0{i}" if i < 10 else f"EE{i}" for i in range(1, 10)] == list(CASES.keys())[:9]
    assert set(CASES.keys()) == {f"EE{i:02d}" for i in range(1, 10)}


def test_result_schema_keys_locked():
    required = {
        "case", "device", "bias", "idq_ma", "vgsq_v", "vdsq_v", "vg_v", "vs_v", "vd_v",
        "status", "warnings", "curve_data", "load_line_data",
    }
    assert required.issubset(set(RESULT_KEYS))


def test_parse_ee02_requires_jfet_fields():
    values, errors = parse_case_inputs("EE02", {"vdd": "15", "rd": "2", "rs": "1", "idss": "8", "vp": "-4"})
    assert errors == {}
    assert values["vdd_v"] == 15.0 and values["rs_kohm"] == 1.0


def test_parse_rejects_missing_and_bad_values():
    _, errors = parse_case_inputs("EE07", {"vdd": "15", "rd": "2", "rs": "0", "vt": "2", "k": "1", "vg": "bad"})
    assert "vg" in errors
    _, errors2 = parse_case_inputs("EE08", {"vdd": "15", "rd": "2", "rs": "0.5", "vt": "2", "k": "0.5", "r1": "200"})
    assert "r2" in errors2


def test_parse_rejects_wrong_sign_vp_and_nonpositive_vdd():
    _, errors = parse_case_inputs("EE01", {"vdd": "0", "rd": "2", "rs": "0", "idss": "8", "vp": "4", "vg": "-2"})
    assert "vdd" in errors and "vp" in errors
