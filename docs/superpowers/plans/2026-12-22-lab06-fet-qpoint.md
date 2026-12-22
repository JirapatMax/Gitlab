# Lab 06 FET Q-Point Analyzer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a Flask-based FET Bias & Q-Point Analyzer (EE01–EE09) that computes DC Q-point, validates operating region, and renders transfer/load-line graphs and circuit schematics from real inputs.

**Architecture:** Pure-Python solver module (`fet_bias.py`) owns parsing, equations, root selection, region checks, and chart data; `fet_charts.py` renders server-side SVG from solver output; Flask route/template (`/fet`) collects inputs and displays results. Existing BJT routes/modules remain untouched.

**Tech Stack:** Python 3, Flask, Jinja2 templates, server-rendered SVG (string), pytest.

**Spec:** `docs/superpowers/specs/2026-12-22-lab06-fet-qpoint-design.md`

## Global Constraints

- Work on branch `lab06-fet-qpoint` (created from current HEAD); do not break or change behavior of existing BJT pages (`/`, `/simulator`) or `bjt_bias.py`/`dc_bias.py`/`spice_engine.py`.
- Locked solver result schema keys: `case`, `device`, `bias`, `idq_ma`, `vgsq_v`, `vdsq_v`, `vg_v`, `vs_v`, `vd_v`, `status`, `warnings`, `curve_data`, `load_line_data` (plus `equations`, `inputs_echo`).
- Units locked: voltages V, resistances kΩ in UI/input (convert internally as needed), currents mA, e-MOSFET `K` in mA/V². `V_P = V_GS(off) < 0` for N-channel JFET/d-MOSFET.
- EE mapping locked: EE01 JFET fixed, EE02 JFET self, EE03 JFET divider, EE04 d-MOSFET fixed, EE05 d-MOSFET self, EE06 d-MOSFET divider, EE07 e-MOSFET fixed, EE08 e-MOSFET divider, EE09 e-MOSFET drain feedback.
- No SPICE for FET; no hard-coded Q-point results. Graph Q markers and tables must come from computed result.

## Review Focus

- Invalid/non-physical roots: when quadratic gives two roots, only the physically valid root for the selected device/bias is reported; otherwise `status="no_physical_root"` with warning (not a fake Q-point).
- Region misuse: Shockley/square-law result that fails saturation condition (`V_DS >= V_GS - V_P` or `V_DS >= V_GS - V_T`) or cutoff (`V_GS <= V_T` for e-MOSFET) must surface as warning/status, never as silent "ok".
- Unit mismatch: `R` entered as kΩ must be handled consistently (mA*kΩ = V) so node voltages/Q-point are numerically correct.
- Drain-feedback wiring meaning: EE09 uses `V_GS ≈ V_D = V_DD - I_D*R_D` (source grounded, gate via RG to drain), not self-bias.
- Stale-result risk: UI/route must compute from submitted inputs each request; changing one parameter (e.g. RS or VDD) changes displayed Q/graphs.

---

### Task 1: Branch baseline and solver skeleton

**Files:**
- Create: `fet_bias.py`
- Create: `tests/test_fet_bias.py`
- Modify: none

**Interfaces:**
- Produces: `CASES` metadata dict keyed by `EE01`..`EE09` with `device`, `bias`, `label`; `solve_case(case: str, raw: Mapping[str, str]) -> tuple[dict | None, dict[str,str]]`; `RESULT_KEYS` containing the locked schema keys.

- [ ] **Step 1: Write the failing test**

```python
from fet_bias import CASES, RESULT_KEYS, solve_case

def test_cases_cover_ee01_to_ee09():
    assert [f"EE0{i}" if i < 10 else f"EE{i}" for i in range(1, 10)] == list(CASES.keys())[:9]
    assert set(CASES.keys()) == {f"EE{i:02d}" for i in range(1, 10)}

def test_result_schema_keys_locked():
    required = {"case","device","bias","idq_ma","vgsq_v","vdsq_v","vg_v","vs_v","vd_v","status","warnings","curve_data","load_line_data"}
    assert required.issubset(set(RESULT_KEYS))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_fet_bias.py -v`
Expected: FAIL with import/module attribute error.

- [ ] **Step 3: Implement minimal skeleton in `fet_bias.py`**

Define `CASES` for EE01–EE09 (device/bias/label), `RESULT_KEYS`, `solve_case` returning `(None, {"case": "unknown case"})` for unknown case and a placeholder not-implemented path for known cases. No Flask imports.

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv\Scripts\python.exe -m pytest tests/test_fet_bias.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add fet_bias.py tests/test_fet_bias.py
git commit -m "feat: scaffold FET bias solver schema"
```

### Task 2: Input parsing and validation

**Files:**
- Modify: `fet_bias.py`
- Modify: `tests/test_fet_bias.py`

**Interfaces:**
- Consumes: `CASES` metadata.
- Produces: `parse_case_inputs(case, raw) -> (values_dict|None, errors_dict)` validating only fields required by the case; numeric + finite + physical-range checks; returns normalized floats (`vdd_v`, `rd_kohm`, `rs_kohm`, `r1_kohm`, `r2_kohm`, `vg_v`, `idss_ma`, `vp_v`, `vt_v`, `k_mav2`, `rg_kohm`).

- [ ] **Step 1: Write failing tests**

```python
def test_parse_ee02_requires_jfet_fields():
    values, errors = parse_case_inputs("EE02", {"vdd":"15","rd":"2","rs":"1","idss":"8","vp":"-4"})
    assert errors == {}
    assert values["vdd_v"] == 15.0 and values["rs_kohm"] == 1.0

def test_parse_rejects_missing_and_bad_values():
    _, errors = parse_case_inputs("EE07", {"vdd":"15","rd":"2","rs":"0","vt":"2","k":"1","vg":"bad"})
    assert "vg" in errors
    _, errors2 = parse_case_inputs("EE08", {"vdd":"15","rd":"2","rs":"0.5","vt":"2","k":"0.5","r1":"200"}) # missing r2
    assert "r2" in errors2

def test_parse_rejects_wrong_sign_vp_and_nonpositive_vdd():
    _, errors = parse_case_inputs("EE01", {"vdd":"0","rd":"2","rs":"0","idss":"8","vp":"4","vg":"-2"})
    assert "vdd" in errors and "vp" in errors
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_fet_bias.py -k parse -v`
Expected: FAIL.

- [ ] **Step 3: Implement parser/validation**

Add per-case required-field map (EE01 needs vg/idss/vp; EE02 needs idss/vp/rs; EE03 needs r1/r2/rs/idss/vp; EE04 vg/idss/vp; EE05 rs/idss/vp; EE06 r1/r2/rs/idss/vp; EE07 vg/vt/k; EE08 r1/r2/rs/vt/k; EE09 vt/k/rd). Enforce `vdd>0, rd>=0, rs>=0, r1>0,r2>0, idss>0, vp<0, vt>0, k>0`. Return clean float dict.

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv\Scripts\python.exe -m pytest tests/test_fet_bias.py -k parse -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add fet_bias.py tests/test_fet_bias.py
git commit -m "feat: add FET case input parsing and validation"
```

### Task 3: JFET/d-MOSFET Shockley solvers (EE01-EE06)

**Files:**
- Modify: `fet_bias.py`
- Modify: `tests/test_fet_bias.py`

**Interfaces:**
- Consumes: normalized input dict.
- Produces: solved result dict with locked schema; Shockley transfer `id = idss*(1-vgs/vp)**2`; bias relations per case; physical-root selection; region check `vds >= vgs-vp` for saturation-model validity.

- [ ] **Step 1: Write failing tests with reference values**

```python
def _approx(result, **expected):
    for k, v in expected.items():
        assert abs(result[k] - v) < 1e-3, (k, result[k], v)

def test_ee02_self_bias_reference():
    r, err = solve_case("EE02", {"vdd":"15","rd":"2","rs":"1","idss":"8","vp":"-4"})
    assert err == {}
    _approx(r, idq_ma=2.0, vgsq_v=-2.0, vdsq_v=9.0, vg_v=0.0, vs_v=2.0, vd_v=11.0)
    assert r["status"] == "ok"

def test_ee03_voltage_divider_reference():
    r, _ = solve_case("EE03", {"vdd":"15","rd":"1","rs":"1","idss":"8","vp":"-4","r1":"400","r2":"100"})
    _approx(r, idq_ma=4.127017, vgsq_v=-1.127017, vdsq_v=6.745967, vg_v=3.0, vs_v=4.127017, vd_v=10.872983)

def test_ee04_dmos_fixed_positive_vgs():
    r, _ = solve_case("EE04", {"vdd":"15","rd":"0.5","rs":"0","idss":"8","vp":"-4","vg":"1"})
    _approx(r, idq_ma=12.5, vgsq_v=1.0, vdsq_v=8.75, vg_v=1.0, vs_v=0.0, vd_v=8.75)

def test_ee06_dmos_voltage_divider_reference():
    r, _ = solve_case("EE06", {"vdd":"15","rd":"0.5","rs":"0.2","idss":"8","vp":"-4","r1":"400","r2":"100"})
    _approx(r, idq_ma=11.266028, vgsq_v=0.746794, vdsq_v=7.11378, vg_v=3.0, vs_v=2.253206, vd_v=9.366986)

def test_ee01_and_ee05_supported():
    r1, e1 = solve_case("EE01", {"vdd":"15","rd":"2","rs":"0","idss":"8","vp":"-4","vg":"-2"})
    r5, e5 = solve_case("EE05", {"vdd":"15","rd":"2","rs":"1","idss":"8","vp":"-4"})
    assert e1 == {} and e5 == {}
    _approx(r1, idq_ma=2.0, vgsq_v=-2.0, vg_v=-2.0)
    _approx(r5, idq_ma=2.0, vgsq_v=-2.0, vg_v=0.0)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_fet_bias.py -k "ee01 or ee02 or ee03 or ee04 or ee05 or ee06" -v`
Expected: FAIL.

- [ ] **Step 3: Implement Shockley solver**

Implement helper to solve quadratic for ID with `VGS = VG - ID*RS` (kΩ,mA gives V). For fixed (RS may be 0) compute directly. Select root that is physical: `id>=0`, JFET `vp <= vgs <= 0` (and not below pinch-off unless cutoff), d-MOSFET allow `vgs > vp` including positive `vgs` but reject non-physical roots; require resulting node voltages consistent. Compute `VG,VS,VD,VDS`; set `status="ok"` only when saturation condition `vds >= vgs - vp` holds, else `status="region_not_satisfied"` with warning. Populate result schema fully.

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv\Scripts\python.exe -m pytest tests/test_fet_bias.py -k "ee01 or ee02 or ee03 or ee04 or ee05 or ee06" -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add fet_bias.py tests/test_fet_bias.py
git commit -m "feat: solve JFET and d-MOSFET bias cases"
```

### Task 4: e-MOSFET solvers (EE07-EE09) and model-limit warnings

**Files:**
- Modify: `fet_bias.py`
- Modify: `tests/test_fet_bias.py`

**Interfaces:**
- Produces: e-MOSFET results using `id = k*(vgs-vt)**2` for `vgs>vt` else cutoff; EE09 drain-feedback relation `vgs = vdd - id*rd` (RS=0).

- [ ] **Step 1: Write failing tests**

```python
def test_ee07_fixed_reference_and_cutoff():
    r, _ = solve_case("EE07", {"vdd":"15","rd":"2","rs":"0","vt":"2","k":"1","vg":"4"})
    _approx(r, idq_ma=4.0, vgsq_v=4.0, vdsq_v=7.0, vg_v=4.0, vs_v=0.0, vd_v=7.0)
    cut, _ = solve_case("EE07", {"vdd":"15","rd":"2","rs":"0","vt":"2","k":"1","vg":"1"})
    assert cut["status"] == "cutoff"
    assert cut["idq_ma"] == 0.0

def test_ee08_divider_reference():
    r, _ = solve_case("EE08", {"vdd":"15","rd":"2","rs":"0.5","vt":"2","k":"0.5","r1":"200","r2":"100"})
    _approx(r, idq_ma=2.0, vgsq_v=4.0, vdsq_v=10.0, vg_v=5.0, vs_v=1.0, vd_v=11.0)

def test_ee09_drain_feedback_reference():
    r, _ = solve_case("EE09", {"vdd":"12","rd":"2","rs":"0","vt":"2","k":"1"})
    _approx(r, idq_ma=4.0, vgsq_v=4.0, vdsq_v=4.0, vg_v=4.0, vs_v=0.0, vd_v=4.0)
    assert r["status"] == "ok"

def test_region_warning_when_saturation_condition_fails():
    # EE02 with low VDD: IDQ still 2mA by equation but VDS = 1V < VGS-VP = 2V
    r, _ = solve_case("EE02", {"vdd":"7","rd":"2","rs":"1","idss":"8","vp":"-4"})
    assert r["status"] == "region_not_satisfied"
    assert any("VDS" in w or "region" in w.lower() for w in r["warnings"])
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_fet_bias.py -k "ee07 or ee08 or ee09 or region_warning" -v`
Expected: FAIL.

- [ ] **Step 3: Implement e-MOSFET solvers and region checks**

Add square-law solver with quadratic root selection (`vgs>vt`, physical). EE09: use `vgs = vdd - id*rd`; ignore RG for DC (`ig≈0`). For cutoff return zero-current result with clear warning. Ensure all solvers set `region_not_satisfied` when `vds < vgs-vp` (JFET/dMOS) or `vds < vgs-vt` (eMOS conducting case).

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv\Scripts\python.exe -m pytest tests/test_fet_bias.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add fet_bias.py tests/test_fet_bias.py
git commit -m "feat: solve e-MOSFET bias cases and region warnings"
```

### Task 5: Curve/load-line data and SVG charts

**Files:**
- Create: `fet_charts.py`
- Create: `tests/test_fet_charts.py`
- Modify: `fet_bias.py` (only if needed to expose curve_data/load_line_data helpers)

**Interfaces:**
- Consumes: solved result dict from `fet_bias.solve_case`.
- Produces: `transfer_svg(result: Mapping) -> str`, `loadline_svg(result: Mapping) -> str`; returns non-empty SVG when result has valid plotted data, else `""`.

- [ ] **Step 1: Write failing tests**

```python
from fet_bias import solve_case
from fet_charts import transfer_svg, loadline_svg

def test_transfer_svg_contains_q_and_axes():
    r, _ = solve_case("EE02", {"vdd":"15","rd":"2","rs":"1","idss":"8","vp":"-4"})
    svg = transfer_svg(r)
    assert "<svg" in svg and "VGS" in svg and "ID" in svg
    assert "Q" in svg

def test_loadline_svg_contains_q():
    r, _ = solve_case("EE02", {"vdd":"15","rd":"2","rs":"1","idss":"8","vp":"-4"})
    svg = loadline_svg(r)
    assert "<svg" in svg and "VDS" in svg and "Q" in svg

def test_invalid_result_returns_empty_svg():
    assert transfer_svg({"status":"invalid"}) == ""
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_fet_charts.py -v`
Expected: FAIL (module missing).

- [ ] **Step 3: Implement chart generation**

In `fet_bias.py` (or chart module), generate `curve_data`: transfer curve points over sensible VGS range for device (JFET/dMOS around VP..0/+; eMOS around <=VT..above), bias-line points in same VGS/ID space from bias relation, and `q`. Generate `load_line_data` from drain equation endpoints (`id=0 -> vds=vdd`, `vds=0 -> id=vdd/(rd+rs)`) plus `q`. In `fet_charts.py` render SVGs similar style to `charts.py` (axes, grid, polyline, Q marker/labels). No fake data.

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv\Scripts\python.exe -m pytest tests/test_fet_charts.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add fet_bias.py fet_charts.py tests/test_fet_charts.py
git commit -m "feat: add FET transfer and load-line SVG charts"
```

### Task 6: Schematic SVG (JFET/MOSFET symbols, correct wiring)

**Files:**
- Create: `fet_schematic.py` (or include in `fet_charts.py` only if small; prefer separate for clarity)
- Create: `tests/test_fet_schematic.py`

**Interfaces:**
- Produces: `schematic_svg(case: str, result_or_values: Mapping) -> str` rendering the selected case.

- [ ] **Step 1: Write failing tests**

```python
from fet_schematic import schematic_svg

def test_jfet_symbol_distinct_from_mosfet():
    j = schematic_svg("EE02", {"vdd_v":15,"rd_kohm":2,"rs_kohm":1})
    m = schematic_svg("EE07", {"vdd_v":15,"rd_kohm":2,"rs_kohm":0})
    assert "<svg" in j and "<svg" in m
    assert j != m
    # MOSFET should include gate gap/body cue; JFET should not use same MOSFET marker string
    assert "mos-" in m
    assert "jfet-" in j

def test_ee09_shows_drain_feedback_connection():
    s = schematic_svg("EE09", {"vdd_v":12,"rd_kohm":2,"rs_kohm":0,"rg_kohm":1000})
    assert "RG" in s and "feedback" in s.lower() or "Drain" in s or "D" in s
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_fet_schematic.py -v`
Expected: FAIL.

- [ ] **Step 3: Implement schematics**

Draw per-case SVG with clear JFET vs MOSFET symbol (different class/marker names). Include VDD, RD, RS (when present), R1/R2 divider (when present), RG/feedback path (EE09 drain-to-gate), ground/source reference, and labels. Keep wiring consistent with equations (EE09 gate tied to drain through RG, source grounded; self-bias gate to ground).

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv\Scripts\python.exe -m pytest tests/test_fet_schematic.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add fet_schematic.py tests/test_fet_schematic.py
git commit -m "feat: add FET bias schematics for JFET and MOSFET cases"
```

### Task 7: Flask route and Web UI

**Files:**
- Modify: `app.py`
- Create: `templates/fet.html`
- Modify: `templates/index.html` (add nav link only)
- Modify: `static/style.css` (small additive styles for FET page)
- Create: `tests/test_fet_routes.py`

**Interfaces:**
- Consumes: `fet_bias.CASES/solve_case`, `fet_charts.transfer_svg/loadline_svg`, `fet_schematic.schematic_svg`.
- Produces: `GET /fet` and `POST /fet` rendering case selector, parameter form, results table (`IDQ,VGSQ,VDSQ,VG,VS,VD,status`), warnings, equations, schematic, transfer chart, load-line chart.

- [ ] **Step 1: Write failing route tests**

```python
from app import app

def test_fet_get_ok():
    client = app.test_client()
    r = client.get('/fet')
    assert r.status_code == 200
    assert b'FET' in r.data

def test_fet_post_ee02_shows_qpoint_and_graphs():
    client = app.test_client()
    r = client.post('/fet', data={"case":"EE02","vdd":"15","rd":"2","rs":"1","idss":"8","vp":"-4"})
    assert r.status_code == 200
    body = r.data.decode()
    assert "2.00 mA" in body or "2 mA" in body
    assert "VGSQ" in body and "VDSQ" in body
    assert "<svg" in body

def test_fet_post_invalid_shows_error_not_old_result():
    client = app.test_client()
    r = client.post('/fet', data={"case":"EE07","vdd":"15","rd":"2","rs":"0","vt":"2","k":"1","vg":"bad"})
    assert r.status_code == 400
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/test_fet_routes.py -v`
Expected: FAIL (404/no route).

- [ ] **Step 3: Implement route/template**

Add `/fet` handlers in `app.py` following existing pattern (`_render` style helper). On POST parse+solve selected case; on validation error render 400 with field errors and no stale result. On success pass `result`, `transfer_svg`, `loadline_svg`, `schematic_svg`. Template: case/device/bias selector, inputs grouped by case fields, results card, warnings/status, equation block, schematic and two graphs. Add small nav link to `/fet` in index/simulator header area without altering BJT behavior.

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv\Scripts\python.exe -m pytest tests/test_fet_routes.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add app.py templates/fet.html templates/index.html static/style.css tests/test_fet_routes.py
git commit -m "feat: add FET analyzer web UI and route"
```

### Task 8: Full verification and handoff notes

**Files:**
- Modify: `docs/validation.md` (optional short Lab 06 note) or create `docs/lab06-validation.md` (only if needed)
- Modify: `README.md` (add Lab 06 run/use note, minimal)

**Interfaces:**
- Consumes: all implemented modules.

- [ ] **Step 1: Run full automated tests**

Run: `.venv\Scripts\python.exe -m pytest -q`
Expected: all pass, including existing BJT tests.

- [ ] **Step 2: Run focused reference sanity script/check**

Run: `.venv\Scripts\python.exe -m pytest tests/test_fet_bias.py -v`
Expected: EE01–EE09 reference/cutoff/region tests pass.

- [ ] **Step 3: Manual smoke (if browser available)**

Run app: `.venv\Scripts\python.exe -m flask --app app run` and verify `/fet` loads, EE02 shows Q `IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V`, graphs update when RS/VDD changed, cutoff/warning visible.

- [ ] **Step 4: Update docs minimally**

Add Lab 06 section to README: how to open `/fet`, supported cases, and command to run tests. Do not claim browser evidence that was not captured.

- [ ] **Step 5: Commit**

```bash
git add README.md docs/lab06-validation.md
git commit -m "docs: add Lab 06 analyzer usage and validation notes"
```

## Self-Review Notes

- Spec coverage: EE01–EE09 solver+UI (Tasks 3,4,7), equations/region (3,4), graphs (5), schematic symbols/wiring (6), param change updates (7), tests (3-7), branch/safety (Task 1/global constraints), schema lock (Task 1/2/global). 
- Review focus mapped: invalid roots (Task 3 tests), region/cutoff misuse (Task 4), units (Tasks 2/3 reference values), drain-feedback wiring (Tasks 4/6), stale results (Task 7).
- Type/schema consistency: all tasks use locked result keys from Task 1; charts/schematic consume that dict.
- No code bodies beyond necessary signatures/assertions/reference values. 

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-12-22-lab06-fet-qpoint.md`. Please review the plan. Which execution approach would you prefer?

- **Subagent-driven** - Fresh subagent per task + review gates; slower but safest for this multi-module change.
- **Native** - I implement tasks sequentially in this session and run tests after each task; faster and fits this repo's small, clear module boundaries.

For this plan I recommend **Native**, because the tasks are linear with stable interfaces (schema locked up front) and the main risk is numeric correctness which pytest reference cases catch quickly. Does the plan capture what you want, and should I start native execution now?