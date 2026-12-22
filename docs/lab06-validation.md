# Lab 06 FET Q-Point Analyzer — Validation Notes

Date: 2026-12-22 (local)  
Branch: `lab06-fet-qpoint`  
Assignment: `ENG29 2121 · Lab 06 — FET Bias & Q-Point Analyzer`

## 1. Automated tests

Command:

```powershell
.venv\Scripts\python.exe -m pytest -q
```

Result: `125 passed` (includes existing BJT/Lab 03/Lab 04 tests and 23 Lab 06 tests; no regressions observed).

## 2. Reference case coverage (EE01–EE09)

Values computed via `fet_bias.solve_case(...)` using `app.FET_DEFAULTS` (units: V, kΩ, mA, `K` in mA/V²).

| Case | Device / Bias | Key Inputs | Status | IDQ (mA) | VGSQ (V) | VDSQ (V) | VG (V) | VS (V) | VD (V) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| EE01 | JFET Fixed | VDD=15, RD=2, RS=0, IDSS=8, VP=-4, VG=-2 | ok | 2.0000 | -2.0000 | 11.0000 | -2.0000 | 0.0000 | 11.0000 |
| EE02 | JFET Self | VDD=15, RD=2, RS=1, IDSS=8, VP=-4 | ok | 2.0000 | -2.0000 | 9.0000 | 0.0000 | 2.0000 | 11.0000 |
| EE03 | JFET Divider | VDD=15, RD=1, RS=1, R1=400, R2=100, IDSS=8, VP=-4 | ok | 4.1270 | -1.1270 | 6.7460 | 3.0000 | 4.1270 | 10.8730 |
| EE04 | d-MOSFET Fixed | VDD=15, RD=0.5, RS=0, IDSS=8, VP=-4, VG=+1 | ok | 12.5000 | 1.0000 | 8.7500 | 1.0000 | 0.0000 | 8.7500 |
| EE05 | d-MOSFET Self | VDD=15, RD=2, RS=1, IDSS=8, VP=-4 | ok | 2.0000 | -2.0000 | 9.0000 | 0.0000 | 2.0000 | 11.0000 |
| EE06 | d-MOSFET Divider | VDD=15, RD=0.5, RS=0.2, R1=400, R2=100, IDSS=8, VP=-4 | ok | 11.2660 | 0.7468 | 7.1138 | 3.0000 | 2.2532 | 9.3670 |
| EE07 | e-MOSFET Fixed | VDD=15, RD=2, RS=0, VT=2, K=1, VG=+4 | ok | 4.0000 | 4.0000 | 7.0000 | 4.0000 | 0.0000 | 7.0000 |
| EE08 | e-MOSFET Divider | VDD=15, RD=2, RS=0.5, R1=200, R2=100, VT=2, K=0.5 | ok | 2.0000 | 4.0000 | 10.0000 | 5.0000 | 1.0000 | 11.0000 |
| EE09 | e-MOSFET Drain Feedback | VDD=12, RD=2, RS=0, VT=2, K=1, RG=10000 | ok | 4.0000 | 4.0000 | 4.0000 | 4.0000 | 0.0000 | 4.0000 |

Notes:
- EE01 and EE05 have no single fixed numeric example in the assignment table; defaults were chosen from EE02/EE04 parameters so they satisfy the device equations and are covered by automated tests.
- EE09 is drain-to-gate feedback (`IG ≈ 0`), so `VGSQ = VG = VD = VDD - ID*RD` when `RS = 0`.

## 3. Equation consistency (hand derivation vs solver)

Three representative cases covering all three FET families (JFET, d-MOSFET, e-MOSFET):

### A. JFET — EE02 Self-Bias
- Inputs: `VDD = 15 V`, `RD = 2 kΩ`, `RS = 1 kΩ`, `IDSS = 8 mA`, `VP = -4 V`
- Equations: `VGS = -ID * RS = -ID`, `ID = IDSS * (1 - VGS / VP)^2 = 8 * (1 - ID / 4)^2`
- Expand: `0.5*ID^2 - 5*ID + 8 = 0` → `ID^2 - 10*ID + 16 = 0` → roots `ID = 2 mA` and `ID = 8 mA`
- Physical root: `ID = 8 mA` gives `VGS = -8 V < VP = -4 V` (invalid/cutoff), so select **`IDQ = 2 mA`**
- Node voltages: `VG = 0 V`, `VS = 2(1) = 2 V`, `VGSQ = -2 V`, `VD = 15 - 2(2) = 11 V`, `VDSQ = 11 - 2 = 9 V`
- Saturation check: `VDSQ = 9 V >= VGSQ - VP = (-2) - (-4) = 2 V` → **Valid (`ok`)**
- Comparison with solver: **Exact match** (`IDQ=2.0`, `VGSQ=-2.0`, `VDSQ=9.0`, `VG=0.0`, `VS=2.0`, `VD=11.0`)

### B. d-MOSFET — EE06 Voltage-Divider Bias
- Inputs: `VDD = 15 V`, `RD = 0.5 kΩ`, `RS = 0.2 kΩ`, `R1 = 400 kΩ`, `R2 = 100 kΩ`, `IDSS = 8 mA`, `VP = -4 V`
- Gate voltage: `VG = 15 * 100 / (400 + 100) = 3.0 V`
- Bias line: `VGS = 3 - 0.2*ID`
- Shockley: `ID = 8 * (1 - (3 - 0.2*ID)/(-4))^2 = 8 * (1.75 - 0.05*ID)^2`
- Expand: `0.02*ID^2 - 2.4*ID + 24.5 = 0` → `ID^2 - 120*ID + 1225 = 0`
- Roots: `ID = 11.266028 mA` (`VGS = +0.746794 V`, valid enhancement mode for d-MOSFET) and `ID = 108.733972 mA` (`VGS = -18.746794 V < VP`, invalid)
- Node voltages: `VS = 11.266028 * 0.2 = 2.253206 V`, `VD = 15 - 11.266028 * 0.5 = 9.366986 V`, `VDSQ = 9.366986 - 2.253206 = 7.113780 V`
- Saturation check: `VDSQ = 7.113780 V >= VGSQ - VP = 0.746794 + 4 = 4.746794 V` → **Valid (`ok`)**
- Comparison with solver: **Exact match** (`IDQ=11.266028`, `VGSQ=0.746794`, `VDSQ=7.113780`, `VG=3.0`, `VS=2.253206`, `VD=9.366986`)

### C. e-MOSFET — EE09 Drain Feedback Bias
- Inputs: `VDD = 12 V`, `RD = 2 kΩ`, `RS = 0 kΩ`, `VT = 2 V`, `K = 1 mA/V²`, `RG = 10000 kΩ` (`IG ≈ 0`)
- Feedback relation: `VGS = VG = VD = 12 - 2*ID`
- Square-law: `ID = 1 * (12 - 2*ID - 2)^2 = (10 - 2*ID)^2 = 4*ID^2 - 40*ID + 100`
- Rearrange: `4*ID^2 - 41*ID + 100 = 0`
- Roots: `ID = 4.000000 mA` (`VGS = 4.0 V > VT`) and `ID = 6.250000 mA` (`VGS = -0.5 V < VT`, cutoff/invalid)
- Node voltages: `VS = 0 V`, `VD = VG = VGSQ = VDSQ = 12 - 4(2) = 4.0 V`
- Saturation check: `VDSQ = 4.0 V >= VGSQ - VT = 4.0 - 2.0 = 2.0 V` → **Valid (`ok`)**
- Comparison with solver: **Exact match** (`IDQ=4.0`, `VGSQ=4.0`, `VDSQ=4.0`, `VG=4.0`, `VS=0.0`, `VD=4.0`)

## 4. Sensitivity study & model limits

All rows below were computed directly via `fet_bias.solve_case(...)`.

### A. Varying `RS` in EE02 (JFET Self-Bias, other defaults fixed)
| `RS` (kΩ) | Status | IDQ (mA) | VGSQ (V) | VDSQ (V) | VS (V) | VD (V) |
|---:|---:|---:|---:|---:|---:|---:|
| 0.5 | ok | 3.0557 | -1.5279 | 7.3607 | 1.5279 | 8.8885 |
| 1.0 | ok | 2.0000 | -2.0000 | 9.0000 | 2.0000 | 11.0000 |
| 2.0 | ok | 1.2192 | -2.4384 | 10.1231 | 2.4384 | 12.5616 |

**การตีความ:** เมื่อเพิ่ม `RS` ความชันของเส้น Self-Bias `ID = -VGS / RS` จะลดลง (เส้นแบนลง) ทำให้จุดตัดกับเส้น Shockley เลื่อนไปทางซ้าย (`VGSQ` เป็นลบมากขึ้น) และ `IDQ` ลดลง ขณะที่ `VD` และ `VDSQ` เพิ่มขึ้นเนื่องจากแรงดันตกคร่อม `RD` ลดลง

### B. Varying `VDD` in EE02 (testing saturation condition)
| `VDD` (V) | Status | IDQ (mA) | VGSQ (V) | VDSQ (V) | Warning |
|---:|---:|---:|---:|---:|---|
| 15.0 | ok | 2.0000 | -2.0000 | 9.0000 | — |
| 10.0 | ok | 2.0000 | -2.0000 | 4.0000 | — |
| 7.0 | region_not_satisfied | 2.0000 | -2.0000 | 1.0000 | `VDS=1 V < VGS-VP=2 V` |

**การตีความ:** การลด `VDD` ทำให้เส้น DC Drain Load Line เลื่อนลงทางซ้ายโดยไม่เปลี่ยนจุดตัดบนกราฟ Transfer ตราบใดที่ยังอยู่ใน saturation เมื่อ `VDD = 7 V` ค่า `VDSQ = 1 V` ต่ำกว่า `VGSQ - VP = 2 V` ระบบจึงไม่ยืนยันผลเป็น `ok` แต่เตือน `region_not_satisfied` เพราะอุปกรณ์เข้าสู่ย่าน ohmic/triode ซึ่งสมการ Shockley ในย่าน saturation ไม่ครอบคลุม

### C. Varying `VG` in EE07 (e-MOSFET Fixed Bias, `VT = 2 V, K = 1 mA/V², RD = 2 kΩ, VDD = 15 V`)
| `VG` (V) | Status | IDQ (mA) | VGSQ (V) | VDSQ (V) | Notes |
|---:|---:|---:|---:|---:|---|
| 1.0 | cutoff | 0.0000 | 1.0000 | 15.0000 | `VGS < VT`, MOSFET ปิด |
| 2.0 | cutoff | 0.0000 | 2.0000 | 15.0000 | `VGS = VT`, ยังไม่นำกระแส |
| 3.0 | ok | 1.0000 | 3.0000 | 13.0000 | `VDS = 13 >= VGS - VT = 1` |
| 4.0 | ok | 4.0000 | 4.0000 | 7.0000 | `VDS = 7 >= VGS - VT = 2` |
| 4.5 | ok | 6.2500 | 4.5000 | 2.5000 | พอดีขอบ `VDS = VGS - VT = 2.5 V` |
| 4.6 | region_not_satisfied | 6.7600 | 4.6000 | 1.4800 | `VDS = 1.48 < VGS - VT = 2.6 V` |
| 5.0 | no_physical_root | 0.0000 | 5.0000 | 15.0000 | สมการ saturation ให้ `ID=9 mA` → `VDS=-3 V < 0` (เกินขีดจำกัดโมเดล) |

**การตีความ:** เมื่อ `VG <= VT` e-MOSFET อยู่ใน cutoff (`IDQ = 0`) เมื่อเพิ่ม `VG > VT` เส้นตั้ง Bias เลื่อนไปทางขวา ทำให้ `IDQ` เพิ่มแบบกำลังสองและ `VDSQ` ลดลง จนผ่านขอบ saturation (`VG = 4.5 V`) เข้าสู่ `region_not_satisfied` (`VG = 4.6 V`) และเมื่อ `VG = 5.0 V` สมการอุดมคติทำนาย `VDS < 0` ระบบจึงรายงาน `no_physical_root` แทนการแสดงคำตอบที่ไม่เป็นจริงทางฟิสิกส์

### D. Varying `VT` in EE08 (e-MOSFET Voltage Divider, `VG = 5 V, VDD = 15 V, RD = 2 kΩ, RS = 0.5 kΩ, K = 0.5 mA/V²`)
| `VT` (V) | Status | IDQ (mA) | VGSQ (V) | VDSQ (V) |
|---:|---:|---:|---:|---:|
| 1.5 | ok | 2.5147 | 3.7426 | 8.7132 |
| 2.0 | ok | 2.0000 | 4.0000 | 10.0000 |
| 3.0 | ok | 1.0718 | 4.4641 | 12.3205 |
| 5.0 | cutoff | 0.0000 | 5.0000 | 15.0000 |

**การตีความ:** เมื่อ `VT` สูงขึ้น เส้น Transfer Square-law เลื่อนไปทางขวา ทำให้จุดตัดกับเส้น Divider Bias มี `IDQ` ลดลง (และ `VS = ID*RS` ลดลง ส่งผลให้ `VGSQ = VG - VS` เพิ่มขึ้น) จนเมื่อ `VT >= VG = 5 V` วงจรเข้าสู่ `cutoff`

## 5. Browser evidence screenshots

Captured from the running Flask app (`http://127.0.0.1:5007/fet`) at 1280×1520 desktop viewport:

| Evidence | File | Status & Displayed Q-point |
|---|---|---|
| EE02 JFET Self-Bias | [`evidence/lab06-ee02-jfet-self.png`](evidence/lab06-ee02-jfet-self.png) | `ok` · `IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V, VG=0 V, VS=2 V, VD=11 V` |
| EE06 d-MOSFET Divider | [`evidence/lab06-ee06-dmosfet-divider.png`](evidence/lab06-ee06-dmosfet-divider.png) | `ok` · `IDQ=11.27 mA, VGSQ=0.7468 V, VDSQ=7.114 V, VG=3 V, VS=2.253 V, VD=9.367 V` |
| EE09 e-MOSFET Drain Feedback | [`evidence/lab06-ee09-emosfet-feedback.png`](evidence/lab06-ee09-emosfet-feedback.png) | `ok` · `IDQ=4 mA, VGSQ=4 V, VDSQ=4 V, VG=4 V, VS=0 V, VD=4 V` |
| EE02 Low VDD (`VDD=7 V`) | [`evidence/lab06-ee02-region-warning.png`](evidence/lab06-ee02-region-warning.png) | `region_not_satisfied` · `VDS=1 V < VGS-VP=2 V` |
| EE07 Cutoff (`VG=1 V`) | [`evidence/lab06-ee07-cutoff.png`](evidence/lab06-ee07-cutoff.png) | `cutoff` · `IDQ=0 mA, VGSQ=1 V, VDSQ=15 V` |

## 6. คำถามสรุปการเรียนรู้ (§10)

1. **จุดตัด Transfer Characteristic กับ Bias Line ให้ผลทางวิศวกรรมอะไร?**  
   ให้ค่าจุดทำงาน DC ด้านอินพุต `(VGSQ, IDQ)` ที่สอดคล้องกับทั้งคุณลักษณะของตัวอุปกรณ์ (สมการ Shockley หรือ Square-law) และข้อจำกัดของวงจรไบอัสภายนอกพร้อมกัน จากนั้นจึงนำ `IDQ` ไปหา `VD, VS, VDSQ` บน DC Drain Load Line

2. **เหตุใด e-MOSFET ต้องพิจารณา `VT` และวงจร Gate Bias ต่างจาก JFET?**  
   N-channel e-MOSFET เป็นอุปกรณ์ normally-off ที่ไม่มีช่องนำกระแสเมื่อ `VGS = 0` ต้องป้อนแรงดัน Gate สูงกว่า threshold voltage (`VGS > VT > 0`) จึงจะเปิดนำกระแสได้ ต่างจาก JFET ที่เป็น normally-on และต้องใช้ `VGS` ติดลบหรือศูนย์ (`VP <= VGS <= 0`) ดังนั้นวงจร Self-Bias แบบต่อ Gate ลงกราวด์ของ JFET จึงใช้เปิด e-MOSFET ไม่ได้

3. **การเปลี่ยน `RS` ส่งผลต่อเส้น Bias และ Q อย่างไร?**  
   ใน Self-Bias (`ID = -VGS / RS`) และ Voltage-Divider Bias (`ID = (VG - VGS) / RS`) ความชันของเส้น Bias แปรผกผันกับ `RS` เมื่อเพิ่ม `RS` เส้น Bias จะแบนลง จุดตัด Q จะมี `IDQ` ลดลง และมี `VGSQ` เคลื่อนไปทางลบมากขึ้น (สำหรับ JFET/d-MOSFET) หรือ `VDSQ` สูงขึ้น

4. **Feedback Bias และ Self-Bias ต่างกันอย่างไรในการกำหนด `VGS`?**  
   Self-Bias ใช้ `RS` ยกศักย์ขา Source ขณะที่ `VG ≈ 0` ทำให้ `VGS = -ID * RS` (negative feedback ผ่านขา Source) ส่วน Drain-to-Gate Feedback Bias ต่อขา Gate เข้ากับ Drain ผ่าน `RG` (`IG ≈ 0`) ทำให้ `VGS ≈ VD = VDD - ID * RD` (เมื่อ `RS = 0`) จึงเหมาะกับ e-MOSFET ที่ต้องการ `VGS > VT > 0`

5. **เพราะเหตุใดผล Q จากสมการเดียวอาจไม่ใช่ Q ที่ใช้งานได้จริง?**  
   สมการกำลังสอง (Shockley / Square-law) ให้ราก 2 ค่า ซึ่งรากหนึ่งอาจอยู่นอกช่วงทางฟิสิกส์ของอุปกรณ์ (เช่น `VGS < VP` หรือ `VGS < VT`) และแม้ได้รากที่ดูสมเหตุสมผลบน Transfer curve ก็ยังต้องตรวจเงื่อนไข saturation (`VDS >= VGS - VP` หรือ `VDS >= VGS - VT`) และ `VDS >= 0` บนวงจร Drain ด้วย หากไม่ผ่านจะอยู่ในย่าน ohmic/triode หรือ cutoff ซึ่งสมการ saturation เดิมไม่ถูกต้อง

## 7. Scope confirmation

- Existing BJT routes/logic (`/`, `/simulator`, `bjt_bias.py`, `dc_bias.py`, `spice_engine.py`) were not modified; existing BJT tests still pass.
- Temporary Flask dev server on port `5007` was stopped after capturing screenshots.
