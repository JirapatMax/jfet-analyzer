# jfet-analyzer (Lab 05 + Lab 06)

โปรเจกต์วิเคราะห์วงจร DC Bias ของ FET ที่ต่อยอดจาก **Lab 05 (N-channel JFET CLI)** มาเป็น **Lab 06 (Interactive FET Bias & Q-Point Web Analyzer)**

## Lab 06 — FET DC Bias & Q-Point Analyzer (Web App)

เว็บแอป Flask แบบ standalone (ไม่ต้องใช้ ngspice หรือโค้ด BJT) ครอบคลุม N-channel FET ทั้ง 3 ตระกูล (**JFET, d-MOSFET, e-MOSFET**) และวงจรไบอัสทั้ง 4 รูปแบบ รวม **EE01–EE09**:

- คำนวณ `IDQ, VGSQ, VDSQ, VG, VS, VD` พร้อมหน่วยชัดเจน (`V, kΩ, mA, K ใน mA/V²`)
- กราฟ SVG จากผลคำนวณจริง: **Transfer Characteristic + Bias Line** (JFET จำกัดช่วง `VGS ≤ 0`, d-MOSFET วาด `VGS > 0` ได้) และ **DC Drain Load Line**
- Schematic SVG แยกสัญลักษณ์ JFET / d-MOSFET / e-MOSFET รวมถึงสาย **Drain-to-Gate Feedback (`EE09`)**
- ตรวจข้อจำกัดโมเดลและแจ้งเตือน `cutoff`, `region_not_satisfied`, `no_physical_root`, `invalid`
- หลักฐานการตรวจเทียบสมการ, sensitivity, คำตอบคำถาม 5 ข้อ และภาพหน้าจอจริง: [`docs/lab06-validation.md`](docs/lab06-validation.md)

### ติดตั้งและรัน Lab 06 Web App (Windows PowerShell)

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m flask --app app run
# เปิด http://127.0.0.1:5000/ หรือ http://127.0.0.1:5000/fet
```

### รัน Automated Tests

```powershell
.venv\Scripts\python.exe -m pytest -q
```

### ไฟล์หลักของ Lab 06
```text
app.py                      Flask standalone routes: / และ /fet
fet_bias.py                 Solver EE01–EE09 + validation + region/cutoff checks
fet_charts.py               SVG transfer/bias curve และ DC drain load line
fet_schematic.py            SVG schematics แยก JFET / d-MOSFET / e-MOSFET
templates/base.html         Layout หลักของ Lab 06
templates/fet.html          UI เลือก Case, Input, Schematic, ผลลัพธ์, กราฟ
static/style.css            Stylesheet
tests/                      24 pytest tests (EE01–EE09, charts, schematics, routes)
docs/lab06-validation.md    ตารางอ้างอิง, ตรวจสมการ 3 ตระกูล, sensitivity, Q&A 5 ข้อ
docs/evidence/lab06-*.png   ภาพหน้าจอจริงจากเบราว์เซอร์
```

---

## Lab 05 — N-channel JFET CLI (Original)

โปรเจกต์ Python สำหรับวิเคราะห์ **N-channel JFET (DC)** ตาม Lab 05:  
- Transfer Characteristic (Shockley model): $I_D = I_{DSS}(1 - V_{GS}/V_P)^2$
- Self-Bias Q-point: $V_{GS} = -I_D R_S$ พร้อมตรวจเงื่อนไข saturation

> ขอบเขต: N-channel JFET, DC model, CLI + กราฟ matplotlib (ไม่ใช่เว็บ/GUI/SPICE)

## Requirements
- Python 3.10+ (แนะนำ)
- `matplotlib` (สำหรับพล็อตกราฟ)

ตรวจสอบ:
```bash
python --version
python -c "import matplotlib; print(matplotlib.__version__)"
```

ติดตั้ง matplotlib (ถ้ายังไม่มี):
```bash
python -m pip install matplotlib
```

## โครงสร้างโปรเจกต์
```text
jfet-analyzer/
├── README.md
├── src/
│   ├── __init__.py
│   ├── main.py          # CLI entry point
│   ├── jfet_model.py    # Shockley transfer model + curve data
│   └── self_bias.py     # Self-bias Q-point solver + saturation check
├── docs/
│   ├── ideas.md         # Before AI + AI Review
│   ├── design.md        # Requirements, contract, architecture
│   └── validation.md    # Test cases and observed results
└── outputs/
    └── transfer_curve.png
```

## กราฟ Transfer Curve (ผลลัพธ์)
กราฟถูกสร้างจากโมเดล Shockley (`IDSS=8 mA, VP=-4 V`) และบันทึกที่ `outputs/transfer_curve.png`

![JFET Transfer Curve](outputs/transfer_curve.png)

## วิธีรัน

### 1) รันค่าเริ่มต้น (ตามตัวอย่างในใบงาน)
```bash
python -m src.main
```
คำสั่งนี้จะ:
- คำนวณ Transfer Curve สำหรับ `IDSS=8 mA, VP=-4 V` (ช่วง `VP..0 V`)
- แสดงตารางตัวอย่างบน terminal
- บันทึกกราฟที่ `outputs/transfer_curve.png`
- คำนวณ Self-Bias Q-point สำหรับ `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V`

### 2) รันกรณี Warning (J5: VDD ต่ำ)
```bash
python -m src.main --idss 8 --vp -4 --vdd 6 --rd 2 --rs 1
```

### 3) กำหนดพารามิเตอร์เอง
```bash
python -m src.main --idss 10 --vp -3 --vdd 16 --rd 1.5 --rs 0.8 --out outputs/transfer_curve_custom.png
```

## ตัวอย่าง Input/Output (ค่าเริ่มต้น)

### Input
- `IDSS = 8 mA`
- `VP = -4 V`
- `VDD = 15 V`
- `RD = 2 kOhm`
- `RS = 1 kOhm`

### Output (สรุป)
- Transfer curve: ได้จุดข้อมูลจาก `VGS=-4 V` ถึง `0 V` และกราฟ `ID (mA) vs VGS (V)`
- Q-point (J4): `IDQ = 2.59394 mA`, `VGSQ = -2.59394 V`, `VDSQ = 7.21818 V`, `Status = Valid` (saturation)

> หมายเหตุ: ผลลัพธ์จริงขึ้นกับ input และการตรวจเงื่อนไขโมเดล โปรแกรมจะแสดง Warning เมื่อไม่ผ่านเงื่อนไข saturation หรือ root ไม่อยู่ในช่วงทางฟิสิกส์

## หน่วยและขอบเขตโมเดล
- ใช้หน่วย `mA`, `kOhm`, `V` ตลอด (`mA * kOhm = V`)
- Shockley model ใช้ช่วง `VP <= VGS <= 0`
- `VGS <= VP` ถือเป็น cutoff (`ID ~ 0`)
- `VGS > 0` อยู่นอกขอบเขตของ Lab นี้ (โปรแกรมปฏิเสธ)
- Self-bias จะรายงาน Valid เมื่อรากอยู่ในช่วงฟิสิกส์และผ่าน `VDS >= VGS - VP`

## เอกสารประกอบ
- `docs/ideas.md` — แนวคิดก่อนใช้ AI + AI review
- `docs/design.md` — requirements, contract, architecture
- `docs/validation.md` — การตรวจสอบกรณี J1-J6
