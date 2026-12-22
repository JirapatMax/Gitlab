# Lab 06 FET Q-Point Analyzer — Validation Notes

Date: 2026-12-22 (local)
Branch: `lab06-fet-qpoint`

## Automated tests

Command:

```powershell
.venv\Scripts\python.exe -m pytest -q
```

Result: `124 passed` (includes existing BJT/Lab 03/Lab 04 tests; no regressions observed).

## Reference case results (solver output)

Values computed via `fet_bias.solve_case(...)` using the default/reference inputs used by the Lab 06 UI.

| Case | Status | IDQ (mA) | VGSQ (V) | VDSQ (V) | VG (V) | VS (V) | VD (V) |
|---|---:|---:|---:|---:|---:|---:|---:|
| EE01 | ok | 2.0 | -2.0 | 11.0 | -2.0 | 0.0 | 11.0 |
| EE02 | ok | 2.0 | -2.0 | 9.0 | 0.0 | 2.0 | 11.0 |
| EE03 | ok | 4.127017 | -1.127017 | 6.745967 | 3.0 | 4.127017 | 10.872983 |
| EE04 | ok | 12.5 | 1.0 | 8.75 | 1.0 | 0.0 | 8.75 |
| EE05 | ok | 2.0 | -2.0 | 9.0 | 0.0 | 2.0 | 11.0 |
| EE06 | ok | 11.266028 | 0.746794 | 7.11378 | 3.0 | 2.253206 | 9.366986 |
| EE07 | ok | 4.0 | 4.0 | 7.0 | 4.0 | 0.0 | 7.0 |
| EE08 | ok | 2.0 | 4.0 | 10.0 | 5.0 | 1.0 | 11.0 |
| EE09 | ok | 4.0 | 4.0 | 4.0 | 4.0 | 0.0 | 4.0 |

Notes:
- EE01/EE05 have no single fixed numeric example in the assignment table; defaults were chosen to satisfy the selected model equations and are covered by tests.
- EE09 is drain-feedback (gate tied to drain through RG, `IG≈0`), so `VGSQ = VDQ` in the reference case.

## Warning / edge-case checks

- **Region not satisfied (saturation condition fails):** EE02 with `VDD=7 V` (other EE02 defaults) => `status=region_not_satisfied`, warning indicates `VDS < VGS-VP` (Shockley saturation model may not apply).
- **Cutoff:** EE07 with `VG=1 V` (below `VT=2 V`) => `status=cutoff`, `IDQ=0 mA`.

## Route/UI smoke

- Flask test client smoke: `POST /fet` EE02 returned 200 with Q-point values and SVG; EE02 low-VDD returned `region_not_satisfied`; EE09 returned expected values.
- Browser smoke (local dev server on port 5006): opened `/fet?case=EE02`, clicked **Calculate Q-Point**, page displayed `Status: ok`, Q-point table/equations, and both graphs (transfer/bias and DC load line) rendered as SVG.

## Scope confirmation

- BJT routes/logic (`/`, `/simulator`) were not modified by the Lab 06 solver implementation; existing BJT tests still pass.
