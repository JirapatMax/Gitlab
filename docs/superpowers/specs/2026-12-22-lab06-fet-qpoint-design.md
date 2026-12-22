# Lab 06 — FET Bias & Q-Point Analyzer (Design Doc)

## Intent / Why
ต่อยอดจากโปรเจกต์ใน repo นี้ (ปัจจุบันเป็น Flask app Lab 3/4 BJT) เพื่อทำ Lab 06 ตามสเปก `ENG29 2121 Lab 06 FET Bias & Q-Point Analyzer`: เครื่องมือเว็บสำหรับวิเคราะห์ DC bias ของ N-channel FET (JFET, d-MOSFET, e-MOSFET) ครบ 9 กรณี EE01–EE09 ให้ผู้เรียนเลือกวงจร/พารามิเตอร์ แล้วเห็น `IDQ, VGSQ, VDSQ` จุด Q บนกราฟ และสถานะ operating region ได้จริง โดยอ้างอิงสมการจากวิชา Engineering Electronics.

## Goals
- ครอบคลุม EE01–EE09 ตามตารางสเปก (Fixed/Self/Voltage-Divider/Drain-Feedback ตามความเหมาะสมของแต่ละอุปกรณ์).
- คำนวณและแสดง `IDQ, VGSQ, VDSQ, VG, VS, VD` พร้อมหน่วยชัดเจน (V, kΩ, mA; `K` ใน mA/V²).
- แสดงกราฟ 2 แบบจากผลคำนวณจริง: (A) Transfer characteristic + Bias line/intersection = Q, (B) DC Drain load line + Q.
- แสดง schematic SVG ของวงจรที่เลือก แยกสัญลักษณ์ JFET / MOSFET และต่อขา G/D/S, Rg/Rd/Rs/R1/R2 ให้ตรงสมการจริง (รวม Drain Feedback EE09).
- ตรวจ model validity/region: cutoff, ไม่มี physical root, หรือไม่ผ่านเงื่อนไข saturation ของโมเดลที่ใช้ แล้วเตือนชัด ไม่ยืนยันผิด.
- ปรับพารามิเตอร์แล้วคำนวณใหม่/กราฟเปลี่ยนตาม input จริง (ไม่ใช้ค่าค้าง).
- ไม่ทำให้โค้ด BJT เดิม (Lab 3/4) พัง.

## Non-goals / Anti-goals
- ไม่ใช้ SPICE/ngspice สำหรับ FET (สเปกกำหนดสมการ DC analytic/กราฟจากโมเดล).
- ไม่ทำ P-channel, AC small-signal, transient, หรือ circuit editor อิสระนอกเหนือ EE01–EE09.
- ไม่ claim ว่า region valid โดยไม่ตรวจเงื่อนไข.
- ไม่ refactor/เปลี่ยนพฤติกรรม route BJT เดิม (`/`, `/simulator`).

## Constraints / Assumptions
- ทำงานบน branch ใหม่สำหรับ Lab 06 (ไม่ commit ลง main โดยตรงในการทำงานนี้); ไม่แก้ logic BJT เดิม.
- หน่วย input/output ที่ล็อก: แรงดัน V, ความต้านทาน kΩ (แปลงเป็น Ω ภายใน), กระแสแสดง mA (คำนวณภายในเป็น A/mA ตามสูตรที่สอดคล้อง), `K` หน่วย mA/V².
- สัญลักษณ์/นิยาม: `V_P = V_GS(off) < 0` สำหรับ N-channel JFET/d-MOSFET (Shockley); e-MOSFET ใช้ `V_T`, `K` กับ `I_D = K (V_GS - V_T)^2` เมื่อ `V_GS > V_T` มิฉะนั้น cutoff.
- Self-bias = gate อ้างกราวด์ + `R_S` (ไม่ใช่ drain feedback). Drain feedback = drain-to-gate feedback (EE09, source grounded, `V_GS ≈ V_D = V_DD - I_D R_D`, `I_G≈0`).

## Approaches Considered
1. **แยกโมดูล FET ใหม่ใน Flask app เดิม (เลือก)** — เพิ่ม `fet_bias.py`, `fet_charts.py`, template/route ใหม่ (`/fet`), tests ใหม่. ใช้รูปแบบเดิมของ repo (pure-Python solver + server-rendered SVG + Flask form POST). *Trade-off:* อยู่ใน repo เดิมที่ผู้ใช้ระบุ แต่แยกไฟล์ชัด ไม่แตะ BJT; เหมาะกับสเปก “ต่อยอดโปรเจกต์”.
2. **เขียนหน้าเว็บ standalone HTML/JS แยก** — ง่ายต่อการเดโม แต่ไม่สอดคล้องสถาปัตยกรรม repo, ทดสอบ/ดูแลสูตรยากกว่า, และไม่ reuse pattern เดิม.
3. **ฝัง FET เข้า dc_bias.py เดิม** — ทำให้ไฟล์ BJT ปน FET เสี่ยงพังของเดิมและอ่านยาก.

เลือกแนวทาง 1 เพราะคุมความเสี่ยงต่อโค้ดเดิมต่ำสุดและตรงกับโครงโปรเจกต์/การทดสอบที่มีอยู่.

## Design (What will be built)

### 1) Branch / safety
- สร้าง branch `lab06-fet-qpoint` จาก HEAD ปัจจุบันก่อนแก้โค้ด.
- ไม่แก้ `bjt_bias.py`, `dc_bias.py`, `spice_engine.py`, พฤติกรรม `/` และ `/simulator` เดิม. เพิ่มไฟล์ใหม่ + ลิงก์นำทางเท่านั้น.

### 2) `fet_bias.py` (core solver, pure Python, no Flask)
ล็อก public result schema (dict/dataclass-as-dict) ทุกกรณี:
- `case` (เช่น `"EE01"`), `device` (`"jfet"|"dmosfet"|"emosfet"`), `bias` (`"fixed"|"self"|"voltage_divider"|"drain_feedback"`)
- `idq_ma`, `vgsq_v`, `vdsq_v`, `vg_v`, `vs_v`, `vd_v` (float)
- `status` (เช่น `"ok"|"cutoff"|"invalid"|"region_not_satisfied"|"no_physical_root"`)
- `warnings` (tuple/list[str]) — เหตุผลเชิงวิศวกรรม
- `curve_data` — จุดกราฟ transfer: `{ "vgs": [...], "id_ma": [...], "bias_vgs": [...], "bias_id_ma": [...], "q": {"vgs":..., "id_ma":...} }`
- `load_line_data` — จุดกราฟ drain load line: `{ "vds": [...], "id_ma": [...], "q": {"vds":..., "id_ma":...} }`
- `equations`/`inputs_echo` (สำหรับแสดงบน UI)

Input schema (normalized): `vdd_v`, `rd_kohm`, `rs_kohm`, `rg_kohm` (ถ้ามี), `r1_kohm`, `r2_kohm`, `vg_v` (fixed gate bias), `idss_ma`, `vp_v` (JFET/dMOSFET), `vt_v`, `k_mav2` (eMOSFET). Parser/validator ต่อ case จะบังคับเฉพาะ field ที่เกี่ยวข้องและ reject ค่าผิด/หน่วยผิดบริบท.

Model equations:
- JFET/d-MOSFET: `I_D = I_DSS * (1 - V_GS/V_P)^2` (Shockley) + bias relation; เลือก physical root (JFET: `V_P <= V_GS <= 0` โดยทั่วไป; d-MOSFET: ช่วงที่โมเดลใช้ได้รวม `V_GS` บวกได้ตามสเปก). ตรวจ `V_DS >= V_GS - V_P` สำหรับ saturation-region assumption.
- e-MOSFET: `I_D = K (V_GS - V_T)^2` เมื่อ `V_GS > V_T` else cutoff; ตรวจ `V_DS >= V_GS - V_T`.
- Bias relations: Fixed `V_GS = V_G - I_D*R_S` (หรือ `V_G` เมื่อ `R_S=0`), Self `V_G≈0, V_GS=-I_D*R_S`, Divider `V_G=V_DD*R2/(R1+R2), V_GS=V_G-I_D*R_S`, Drain feedback (source grounded) `V_GS=V_D=V_DD-I_D*R_D`.
- Node voltages: `V_S = I_D*R_S`, `V_D = V_DD - I_D*R_D`, `V_DS = V_DD - I_D*(R_D+R_S)`. (ใช้ `I_D` หน่วยสอดคล้องกับ kΩ/mA).

### 3) `fet_charts.py` (server-rendered SVG)
- `transfer_svg(result)` — แกน `VGS (V)` vs `ID (mA)`: วาด transfer curve จาก `curve_data`, วาด bias line, mark Q, เส้นประ/label ค่า Q. รองรับ fixed (เส้นตั้ง), self/divider/feedback (เส้นตามความสัมพันธ์), e-MOSFET square-law.
- `loadline_svg(result)` — แกน `VDS (V)` vs `ID (mA)`: วาด DC load line (`VDS=VDD-I_D*(RD+RS)`) และ mark Q.
- ไม่วาดถ้า result invalid/ไม่มีข้อมูลพอ; คืน ""/placeholder ตาม pattern เดิม.

### 4) Web UI (`/fet`, template ใหม่)
- หน้าใหม่ `templates/fet.html` + route ใน `app.py` (GET แสดง default, POST คำนวณ). เพิ่มลิงก์จากหน้าเดิม/เมนูแบบไม่รบกวน.
- UI อิสระแต่ต้องมี: เลือก device + bias case (EE01–EE09), ฟอร์มพารามิเตอร์เฉพาะเคส (แสดง/ซ่อนหรือ disable ตาม case), ปุ่มคำนวณ, ตารางผล Q/node/status/warnings, สมการที่ใช้, กราฟ 2 อัน, schematic SVG.
- Schematic SVG แยกตาม device/bias: JFET symbol (channel + gate junction style) vs MOSFET symbol (enhancement/depletion body/gap style ให้แยกชัดพอและไม่สับสน), แสดง R1/R2/RD/RS/RG/VDD/VG ตามจริง, กรณี EE09 ต่อ gate ไป drain ผ่าน RG ชัดเจน, source grounded cases แสดงกราวด์ถูกต้อง. ค่า parameter แสดงบน schematic (เหมือน pattern เดิม).

### 5) Tests (pytest)
เพิ่ม `tests/test_fet_bias.py` (และถ้าจำเป็น `test_fet_routes.py`):
- ครอบคลุม EE01–EE09 ว่าคำนวณได้และคืน schema ครบ/ค่ามีเหตุผล.
- เคสอ้างอิงจากสเปก: EE02, EE03, EE04, EE06, EE07, EE08, EE09 ตรวจค่า Q/สมการสำคัญ (เทียบค่าคำนวณคาดหมายจากสูตรเดียวกันอย่างโปร่งใส).
- กรณี cutoff (เช่น e-MOSFET `V_GS <= V_T`) ได้ `status=cutoff` + warning.
- กรณี region warning/ไม่ผ่าน (เช่น EE02 ปรับ VDD ต่ำจนไม่ผ่านเงื่อนไข) ได้สถานะเตือน ไม่ใช่ `ok` หลอก.
- กรณี invalid input (ค่าลบ/ขาด field จำเป็น/unknown case).
- route `/fet` GET/POST smoke + ผลมี Q และกราฟ SVG เมื่อ valid.

## Verification (after implementation)
- `pytest -q` ผ่านทั้งหมด (รวม BJT tests เดิม ไม่แตก).
- ตรวจมือด้วยค่าอ้างอิง EE02/03/04/06/07/08/09 ในสเปก และกรณี warning/cutoff.
- ยืนยันกราฟ Q ตรงกับค่าคำนวณ, และ schematic ตรงชนิดวงจร.

## Out of scope / follow-ups
- README/docs update สำหรับ Lab 06 และ evidence screenshots (ทำหลัง implement หากผู้ใช้ต้องการ).
- ค่าอ้างอิง EE01/EE05 จะเลือกค่าที่สมเหตุสมผลและบันทึกในเทสต์/เอกสารประกอบ (สเปกอนุญาต).