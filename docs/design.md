# Design — jfet-analyzer

> Design reviewed and approved by me (student): ผมตรวจ requirement, หน่วย (mA, kOhm, V), เงื่อนไขช่วง Shockley/Saturation และแผนภาพ data flow แล้ว เห็นว่าขอบเขตพอดีกับเวลาแล็บ 3 ชั่วโมงและตรวจผลด้วยมือได้จริง จึงอนุมัติให้เริ่มเขียนโค้ดตามแบบนี้

## 1) Problem Statement
นักศึกษาวิศวกรรมไฟฟ้าต้องการเครื่องมือ Python สำหรับคำนวณและตรวจสอบ N-channel JFET ในหัวข้อ DC Transfer Characteristic และ Self-Bias โดยรับพารามิเตอร์วงจรแล้วคำนวณกราฟ $I_D$–$V_{GS}$ และจุดทำงาน Q-point ($I_{DQ}, V_{GSQ}, V_{DSQ}$) พร้อมหน่วยชัดเจน เครื่องมือนี้ช่วยลดความผิดพลาดจากการคำนวณมือ/การเลือกรากสมการที่ไม่อยู่ในช่วงทางฟิสิกส์ และแจ้งเตือนเมื่อสภาวะอยู่นอกขอบเขตแบบจำลอง Shockley/Saturation

## 2) Scope
- **In scope:** N-channel JFET 1 ตัว, DC เท่านั้น, Shockley transfer model, Self-bias DC Q-point, CLI + ตารางข้อความ + กราฟ matplotlib
- **Out of scope:** AC small-signal analysis, MOSFET/BJT, เว็บแอป/Flask/GUI, ngspice/SPICE, transient analysis

## 3) Functional Requirements (FR)
- **FR-01 (Transfer Input/Validation):** โปรแกรมรับ `IDSS` (mA), `VP` (V, ต้อง < 0 สำหรับ N-channel) และช่วง `VGS` (V) เพื่อคำนวณ Transfer Curve โดยต้องปฏิเสธค่าที่ผิดขอบเขต เช่น `IDSS <= 0`, `VP >= 0`, `VGS > 0`
- **FR-02 (Transfer Calculation/Output):** โปรแกรมคำนวณ $I_D = I_{DSS}(1 - V_{GS}/V_P)^2$ สำหรับช่วง `VP <= VGS <= 0` และให้ $I_D \approx 0$ เมื่อ `VGS <= VP` (cutoff) แล้วแสดงผลเป็นตาราง/ชุดข้อมูลและกราฟ `ID (mA)` vs `VGS (V)`
- **FR-03 (Self-Bias Q-point):** โปรแกรมรับ `VDD` (V), `RD` (kΩ), `RS` (kΩ), `IDSS` (mA), `VP` (V) แล้วคำนวณจุดทำงานจาก `VGS = -ID*RS` ร่วมกับสมการ Shockley โดยเลือกเฉพาะรากที่อยู่ในช่วง `VP <= VGS <= 0`
- **FR-04 (Operating Region/Warning):** โปรแกรมคำนวณ `VDS = VDD - ID*(RD+RS)` และตรวจเงื่อนไข saturation `VDS >= VGS - VP` หากไม่ผ่านต้องแสดงสถานะ Warning/Model not applicable พร้อมเหตุผล ไม่รายงานเป็น Q-point ที่เชื่อถือได้

## 4) Non-Functional Requirements (NFR)
- **NFR-01 (Unit consistency):** ระบบใช้หน่วยเดียวกันตลอดการคำนวณและการแสดงผล คือ mA, kΩ, V (โดย mA*kΩ = V) และต้องระบุหน่วยในผลลัพธ์/กราฟ
- **NFR-02 (Reproducibility):** ผู้ใช้สามารถรันโปรแกรมซ้ำด้วยคำสั่งที่ระบุใน README และได้ผลลัพธ์รูปแบบเดิมจาก input ชุดเดียวกัน
- **NFR-03 (Clear errors):** เมื่อ input ไม่ถูกต้อง โปรแกรมต้องแสดงข้อความผิดพลาดที่เข้าใจได้และไม่แสดงผลสำเร็จหลอก

## 5) Acceptance Criteria
- **AC-01 (J1):** Input `IDSS=8 mA, VP=-4 V, VGS=0 V` -> Output `ID = 8 mA` (status valid)
- **AC-02 (J2):** Input `IDSS=8 mA, VP=-4 V, VGS=-4 V` (หรือ `VGS <= VP`) -> Output `ID = 0 mA` (cutoff)
- **AC-03 (J3):** Input `IDSS=8 mA, VP=-4 V, VGS=-2 V` -> Output `ID = 2 mA` ตาม Shockley (ต้องคำนวณอ้างอิงได้)
- **AC-04 (J4):** Input `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V` -> ได้ Q-point ทางฟิสิกส์หนึ่งค่า (`VP <= VGSQ <= 0`) พร้อม `VDSQ` และสถานะผ่านเงื่อนไข saturation
- **AC-05 (J5):** Input เดียวกับ J4 แต่ `VDD=6 V` -> โปรแกรมต้องไม่รายงานว่า Valid Q-point หาก `VDS` ไม่ผ่านเงื่อนไข saturation และต้องแสดง Warning
- **AC-06 (J6):** Input ไม่ถูกต้อง เช่น `VP=+4 V` หรือ `VGS=+1 V` -> โปรแกรมแสดง error/warning และไม่คำนวณต่อแบบผิดโมเดล

## 6) Input / Output Contract

### Input Contract
| Field | ความหมาย | หน่วย | เงื่อนไข |
|---|---|---:|---|
| `IDSS` | Drain current at VGS=0 | mA | > 0 |
| `VP` | Pinch-off / VGS(off), N-channel | V | < 0 |
| `VGS` | Gate-source voltage (สำหรับ transfer point) | V | `VP <= VGS <= 0` (ถ้า < VP = cutoff, ถ้า > 0 = outside scope) |
| `VDD` | Drain supply | V | > 0 |
| `RD` | Drain resistor | kΩ | >= 0 |
| `RS` | Source resistor (self-bias) | kΩ | > 0 |

### Output Contract
| Output | หน่วย | คำอธิบาย |
|---|---:|---|
| Transfer table/points | V, mA | รายการค่า `VGS`, `ID`, status (`valid`/`cutoff`) |
| Transfer plot | แกน V, mA | กราฟ `ID vs VGS` บันทึกเป็นไฟล์ PNG |
| `IDQ`, `VGSQ`, `VS`, `VD`, `VDSQ` | mA, V | จุดทำงาน self-bias |
| `status/region/warnings` | - | `Valid` เมื่อผ่านเงื่อนไขโมเดล, `Warning` เมื่ออยู่นอกช่วง/ไม่ผ่าน saturation |

### Error / Model-not-applicable behavior
- Input ผิดหน่วย/ผิดช่วง -> raise/แสดง error ชัดเจน
- `VGS <= VP` -> cutoff (`ID=0`) ไม่ใช่ error
- `VGS > 0` -> outside lab scope (error)
- Self-bias root อยู่นอกช่วง `VP <= VGS <= 0` -> Warning (no physical root)
- `VDS < VGS - VP` -> Warning (not saturation / model not applicable)

## 7) Architecture / Data Flow

```mermaid
flowchart LR
    A[User Inputs<br/>IDSS, VP, VGS range<br/>VDD, RD, RS] --> B[Validate Inputs<br/>units/ranges]
    B -->|invalid| E[Error / Warning Message]
    B -->|valid| C[Transfer Model<br/>jfet_model.py<br/>Shockley: ID = IDSS*(1-VGS/VP)^2]
    B -->|valid| D[Self-Bias Solver<br/>self_bias.py<br/>VGS=-ID*RS, quadratic root]
    C --> F[Transfer Table + Plot<br/>outputs/transfer_curve.png]
    D --> G[Q-point Result<br/>IDQ,VGSQ,VDSQ + region]
    G --> H{Saturation check<br/>VDS >= VGS-VP?}
    H -->|yes| I[Status: Valid]
    H -->|no| J[Status: Warning<br/>Model not applicable]
```

### Module Responsibilities
- `src/jfet_model.py`
  - Input: `idss_ma`, `vp_v`, `vgs_v` / ช่วง VGS
  - ทำหน้าที่: validate พารามิเตอร์ JFET, คำนวณ Shockley transfer point, สร้างชุดข้อมูล transfer curve
  - Output: ค่า `ID` (mA) + status (`valid`/`cutoff`) และรายการจุดสำหรับกราฟ/ตาราง
- `src/self_bias.py`
  - Input: `vdd_v`, `rd_kohm`, `rs_kohm`, `idss_ma`, `vp_v`
  - ทำหน้าที่: validate bias input, แก้สมการ Q-point (quadratic), เลือก physical root, คำนวณ `VD/VS/VDS`, ตรวจ saturation
  - Output: `QPointResult` (`IDQ,VGSQ,VDSQ,VS,VD,status,region,warnings`)
- `src/main.py`
  - Input: CLI arguments
  - ทำหน้าที่: เชื่อม input -> validation/model/solver -> แสดงตาราง/ผลลัพธ์ -> บันทึกกราฟ
  - Output: terminal report + `outputs/transfer_curve.png`

## 8) Design Notes (Why this design)
- แยก `transfer` กับ `self-bias` ออกจากกันเพื่อทดสอบ Step 5 และ Step 6 ทีละส่วนตามใบงาน
- ใช้หน่วย mA/kΩ/V ตลอดเพื่อลดความสับสนจากการแปลง SI และทำให้คูณตรงได้ (`mA*kΩ=V`)
- ไม่ใช้ web/GUI เพื่อให้โฟกัสที่ correctness ของโมเดลและหลักฐานการตรวจสอบ
- เลือกรากจากเงื่อนไขทางฟิสิกส์ (`VP <= VGS <= 0`) ก่อน แล้วค่อยตรวจ saturation เพื่อกัน false success
