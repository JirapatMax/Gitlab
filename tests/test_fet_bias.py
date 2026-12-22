from fet_bias import CASES, RESULT_KEYS, solve_case


def test_cases_cover_ee01_to_ee09():
    assert [f"EE0{i}" if i < 10 else f"EE{i}" for i in range(1, 10)] == list(CASES.keys())[:9]
    assert set(CASES.keys()) == {f"EE{i:02d}" for i in range(1, 10)}


def test_result_schema_keys_locked():
    required = {
        "case", "device", "bias", "idq_ma", "vgsq_v", "vdsq_v", "vg_v", "vs_v", "vd_v",
        "status", "warnings", "curve_data", "load_line_data",
    }
    assert required.issubset(set(RESULT_KEYS))
