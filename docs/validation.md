# Validation — jfet-analyzer

## วิธีทดสอบ
รันคำสั่งจากโฟลเดอร์โปรเจกต์:

```bash
python -m src.main --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1 --out outputs/transfer_curve.png
python -m src.main --idss 8 --vp -4 --vdd 6  --rd 2 --rs 1 --no-plot
```

และทดสอบกรณีเฉพาะจุดด้วย Python (เรียกฟังก์ชันโดยตรง) สำหรับ J1/J2/J3/J6:

```bash
python -c "from src.jfet_model import shockley_id_ma; print(shockley_id_ma(0,8,-4)); print(shockley_id_ma(-4,8,-4)); print(shockley_id_ma(-2,8,-4))"
```

หน่วยที่ใช้ตลอด: `IDSS/ID` = mA, `VGS/VP/VDD/VDS` = V, `RD/RS` = kΩ

## ตารางผลการตรวจ (อย่างน้อย 4 cases)

| Case | Input / เงื่อนไข | Expected (จากสมการ/เงื่อนไข) | Observed (จากโปรแกรม) | PASS/FAIL |
|---|---|---|---|---|
| J1 | `IDSS=8 mA, VP=-4 V, VGS=0 V` | ที่ `VGS=0` ต้องได้ `ID=IDSS=8 mA` | `ID=8.0 mA`, status=`valid` | PASS |
| J2 | `IDSS=8 mA, VP=-4 V, VGS=-4 V (=VP)` | ที่ cutoff (`VGS<=VP`) ต้องได้ `ID≈0 mA` | `ID=0.0 mA`, status=`cutoff` | PASS |
| J3 | `IDSS=8 mA, VP=-4 V, VGS=-2 V` | `ID = 8*(1 - (-2)/(-4))^2 = 2 mA` | `ID=2.0 mA`, status=`valid` | PASS |
| J4 | `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V` | ได้ physical root ในช่วง `VP<=VGS<=0` และผ่าน `VDS >= VGS-VP` | `IDQ=2 mA, VGSQ=-2 V, VS=2 V, VD=11 V, VDSQ=9 V`, `Status=Valid`, `Region=saturation` | PASS |
| J5 | เหมือน J4 แต่ `VDD=6 V` | `IDQ,VGSQ` ทางสมการยังได้ค่าเดียวกัน แต่ `VDS=0 V < VGS-VP=2 V` จึงต้อง Warning | `IDQ=2 mA, VGSQ=-2 V, VDSQ=0 V`, `Saturation check=False`, `Status=Warning`, `Region=not-saturation (model not applicable)` | PASS |
| J6 | invalid: `VP=+4 V` หรือ `VGS=+1 V` | ต้องปฏิเสธ input / นอกขอบเขตโมเดล ไม่คำนวณมั่ว | `VP=+4 V` -> error `VP ... must be < 0 ...`; `VGS=+1 V` -> error `VGS=1 V is outside lab scope ...` | PASS |

## Manual Reference Calculation (Transfer) — J3
สมการ Shockley (N-channel, ช่วง `VP <= VGS <= 0`):

$$
I_D = I_{DSS}\left(1-\frac{V_{GS}}{V_P}\right)^2
$$

แทนค่า `IDSS=8 mA, VP=-4 V, VGS=-2 V`:

$$
I_D = 8\left(1-\frac{-2}{-4}\right)^2 = 8\left(1-0.5\right)^2 = 8\left(0.5\right)^2 = 8(0.25)=2\;\text{mA}
$$

ผลคำนวณมือ = `2 mA` ตรงกับผลโปรแกรม (`ID=2.0 mA`, valid)

## Manual Reference Calculation (Self-Bias) — J4
กำหนด: `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V`

สมการวงจร self-bias (DC, `IG≈0`):

$$
V_G \approx 0,\quad V_S = I_D R_S,\quad V_{GS}=V_G-V_S=-I_D R_S
$$

แทน `RS=1 kΩ` (และหน่วย mA*kΩ=V): $V_{GS}=-I_D$

แทนเข้า Shockley:

$$
I_D = 8\left(1-\frac{-I_D}{-4}\right)^2 = 8\left(1-\frac{I_D}{4}\right)^2
$$

ให้ $x = I_D/4$ (ดังนั้น $I_D=4x$):

$$
4x = 8(1-x)^2 \Rightarrow x = 2(1-2x+x^2) \Rightarrow 2x^2 -5x +2 = 0
$$

$$
(2x-1)(x-2)=0 \Rightarrow x=0.5,\;2 \Rightarrow I_D=2\;\text{mA},\;8\;\text{mA}
$$

ตรวจรากทางฟิสิกส์ (`VP <= VGS <= 0` คือ `-4 <= VGS <= 0`):
- ราก `ID=2 mA` -> `VGS=-2 V` (อยู่ในช่วง) ✅ เลือกรากนี้
- ราก `ID=8 mA` -> `VGS=-8 V` (น้อยกว่า `VP=-4 V`, อยู่นอกช่วงทางฟิสิกส์) ❌ ไม่เลือก

คำนวณค่าที่ Q-point ที่เลือก:
- `VGSQ = -IDQ*RS = -(2 mA)(1 kΩ) = -2 V`
- `VS = 2 V`
- `VD = VDD - IDQ*RD = 15 - (2)(2) = 11 V`
- `VDSQ = VDD - IDQ*(RD+RS) = 15 - (2)(3) = 9 V`

ตรวจ saturation (N-channel JFET): `VDS >= VGS - VP`

$$
9 \ge (-2) - (-4) \Rightarrow 9 \ge 2\quad (\text{ผ่าน})
$$

ดังนั้น Q-point ที่เชื่อถือได้คือ `IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V` (Valid, saturation) ตรงกับผลโปรแกรม

## หมายเหตุกรณี J5 (Warning)
เมื่อเปลี่ยน `VDD` เป็น `6 V` โดยพารามิเตอร์ self-bias อื่นเท่าเดิม สมการ `ID` กับ `VGS` ยังให้รากเดียวกัน (`IDQ=2 mA, VGSQ=-2 V`) แต่

$$
V_{DSQ}=6 - 2(2+1)=0\;\text{V},\qquad V_{GS}-V_P = 2\;\text{V}
$$

จึงไม่ผ่านเงื่อนไข `VDS >= VGS-VP` โปรแกรมต้องแสดง Warning (model not applicable) ซึ่งตรงกับผลที่สังเกต
