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


def _approx(result, **expected):
    for k, v in expected.items():
        assert abs(result[k] - v) < 1e-3, (k, result[k], v)


def test_ee02_self_bias_reference():
    r, err = solve_case("EE02", {"vdd": "15", "rd": "2", "rs": "1", "idss": "8", "vp": "-4"})
    assert err == {}
    _approx(r, idq_ma=2.0, vgsq_v=-2.0, vdsq_v=9.0, vg_v=0.0, vs_v=2.0, vd_v=11.0)
    assert r["status"] == "ok"


def test_ee03_voltage_divider_reference():
    r, _ = solve_case("EE03", {"vdd": "15", "rd": "1", "rs": "1", "idss": "8", "vp": "-4", "r1": "400", "r2": "100"})
    _approx(r, idq_ma=4.127017, vgsq_v=-1.127017, vdsq_v=6.745967, vg_v=3.0, vs_v=4.127017, vd_v=10.872983)


def test_ee04_dmos_fixed_positive_vgs():
    r, _ = solve_case("EE04", {"vdd": "15", "rd": "0.5", "rs": "0", "idss": "8", "vp": "-4", "vg": "1"})
    _approx(r, idq_ma=12.5, vgsq_v=1.0, vdsq_v=8.75, vg_v=1.0, vs_v=0.0, vd_v=8.75)


def test_ee06_dmos_voltage_divider_reference():
    r, _ = solve_case("EE06", {"vdd": "15", "rd": "0.5", "rs": "0.2", "idss": "8", "vp": "-4", "r1": "400", "r2": "100"})
    _approx(r, idq_ma=11.266028, vgsq_v=0.746794, vdsq_v=7.11378, vg_v=3.0, vs_v=2.253206, vd_v=9.366986)


def test_ee01_and_ee05_supported():
    r1, e1 = solve_case("EE01", {"vdd": "15", "rd": "2", "rs": "0", "idss": "8", "vp": "-4", "vg": "-2"})
    r5, e5 = solve_case("EE05", {"vdd": "15", "rd": "2", "rs": "1", "idss": "8", "vp": "-4"})
    assert e1 == {} and e5 == {}
    _approx(r1, idq_ma=2.0, vgsq_v=-2.0, vg_v=-2.0)
    _approx(r5, idq_ma=2.0, vgsq_v=-2.0, vg_v=0.0)


def test_ee07_fixed_reference_and_cutoff():
    r, _ = solve_case("EE07", {"vdd": "15", "rd": "2", "rs": "0", "vt": "2", "k": "1", "vg": "4"})
    _approx(r, idq_ma=4.0, vgsq_v=4.0, vdsq_v=7.0, vg_v=4.0, vs_v=0.0, vd_v=7.0)
    cut, _ = solve_case("EE07", {"vdd": "15", "rd": "2", "rs": "0", "vt": "2", "k": "1", "vg": "1"})
    assert cut["status"] == "cutoff"
    assert cut["idq_ma"] == 0.0


def test_ee08_divider_reference():
    r, _ = solve_case("EE08", {"vdd": "15", "rd": "2", "rs": "0.5", "vt": "2", "k": "0.5", "r1": "200", "r2": "100"})
    _approx(r, idq_ma=2.0, vgsq_v=4.0, vdsq_v=10.0, vg_v=5.0, vs_v=1.0, vd_v=11.0)


def test_ee09_drain_feedback_reference():
    r, _ = solve_case("EE09", {"vdd": "12", "rd": "2", "rs": "0", "vt": "2", "k": "1"})
    _approx(r, idq_ma=4.0, vgsq_v=4.0, vdsq_v=4.0, vg_v=4.0, vs_v=0.0, vd_v=4.0)
    assert r["status"] == "ok"


def test_region_warning_when_saturation_condition_fails():
    # EE02 with low VDD: IDQ still 2mA by equation but VDS = 1V < VGS-VP = 2V
    r, _ = solve_case("EE02", {"vdd": "7", "rd": "2", "rs": "1", "idss": "8", "vp": "-4"})
    assert r["status"] == "region_not_satisfied"
    assert any("VDS" in w or "region" in w.lower() for w in r["warnings"])


def test_jfet_transfer_curve_clamped_at_zero_while_dmos_allows_positive():
    jfet_r, _ = solve_case("EE02", {"vdd": "15", "rd": "2", "rs": "1", "idss": "8", "vp": "-4"})
    assert max(jfet_r["curve_data"]["vgs"]) <= 0.0 + 1e-9
    dmos_r, _ = solve_case("EE06", {"vdd": "15", "rd": "0.5", "rs": "0.2", "idss": "8", "vp": "-4", "r1": "400", "r2": "100"})
    assert max(dmos_r["curve_data"]["vgs"]) > 0.5
