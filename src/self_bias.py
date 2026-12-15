"""Self-bias DC operating-point solver for N-channel JFET.

Circuit assumptions (per lab sheet):
- N-channel JFET, self-bias
- VG ~ 0 V (gate current IG ~ 0, through RG to ground)
- VS = ID * RS
- VGS = VG - VS = -ID * RS
- VD = VDD - ID * RD
- VDS = VD - VS = VDD - ID * (RD + RS)

Units convention:
- Current: mA
- Voltage: V
- Resistance: kOhm
(mA * kOhm = V)
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List

from .jfet_model import validate_jfet_params


@dataclass
class QPointResult:
    valid: bool
    status: str  # Valid | Warning
    idq_ma: float | None
    vgsq_v: float | None
    vdsq_v: float | None
    vs_v: float | None
    vd_v: float | None
    region: str
    warnings: List[str] = field(default_factory=list)
    details: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {
            "valid": self.valid,
            "status": self.status,
            "IDQ_mA": self.idq_ma,
            "VGSQ_V": self.vgsq_v,
            "VDSQ_V": self.vdsq_v,
            "VS_V": self.vs_v,
            "VD_V": self.vd_v,
            "region": self.region,
            "warnings": self.warnings,
            "details": self.details,
        }


def validate_bias_params(vdd_v: float, rd_kohm: float, rs_kohm: float, idss_ma: float, vp_v: float) -> List[str]:
    errors: List[str] = []
    if vdd_v <= 0:
        errors.append("VDD must be > 0 V.")
    if rd_kohm < 0:
        errors.append("RD must be >= 0 kOhm.")
    if rs_kohm <= 0:
        errors.append("RS must be > 0 kOhm for self-bias (VGS = -ID*RS).")
    try:
        validate_jfet_params(idss_ma, vp_v)
    except ValueError as e:
        errors.append(str(e))
    return errors


def _solve_quadratic_id(idss_ma: float, vp_v: float, rs_kohm: float) -> List[float]:
    """Solve ID = IDSS*(1 - VGS/VP)^2 with VGS = -ID*RS.

    Derivation:
      VGS = -ID*RS
      ID = IDSS*(1 - (-ID*RS)/VP)^2 = IDSS*(1 + ID*RS/VP)^2
      let alpha = RS/VP  (negative)
      ID = IDSS*(1 + 2*alpha*ID + alpha^2*ID^2)
      IDSS*alpha^2 * ID^2 + (2*IDSS*alpha - 1) * ID + IDSS = 0
    Returns real roots (may be empty).
    """
    alpha = rs_kohm / vp_v  # negative because VP < 0
    a = idss_ma * (alpha ** 2)
    b = 2 * idss_ma * alpha - 1
    c = idss_ma

    if abs(a) < 1e-15:
        # Degenerate (should not happen for valid inputs)
        if abs(b) < 1e-15:
            return []
        return [-c / b]

    disc = b * b - 4 * a * c
    if disc < -1e-9:
        return []
    if disc < 0:
        disc = 0.0
    sqrt_disc = math.sqrt(disc)
    r1 = (-b + sqrt_disc) / (2 * a)
    r2 = (-b - sqrt_disc) / (2 * a)
    return [r1, r2]


def solve_self_bias_qpoint(
    vdd_v: float,
    rd_kohm: float,
    rs_kohm: float,
    idss_ma: float,
    vp_v: float,
) -> QPointResult:
    """Solve N-channel JFET self-bias Q-point.

    Returns QPointResult with status/warnings. A result is Valid only when:
    - a physical root exists (VP <= VGSQ <= 0, IDQ >= 0)
    - saturation-model check passes: VDSQ >= VGSQ - VP
    """
    errors = validate_bias_params(vdd_v, rd_kohm, rs_kohm, idss_ma, vp_v)
    if errors:
        return QPointResult(
            valid=False,
            status="Invalid input",
            idq_ma=None,
            vgsq_v=None,
            vdsq_v=None,
            vs_v=None,
            vd_v=None,
            region="invalid",
            warnings=errors,
            details={},
        )

    roots = _solve_quadratic_id(idss_ma, vp_v, rs_kohm)
    details = {
        "quadratic_roots_ID_mA": roots,
        "equations": {
            "transfer": "ID = IDSS*(1 - VGS/VP)^2, VP <= VGS <= 0",
            "self_bias": "VGS = -ID*RS, VG~0",
            "load_line_dc": "VDS = VDD - ID*(RD + RS)",
            "saturation_check": "VDS >= VGS - VP",
        },
        "units": "IDSS/ID in mA, VDD/VP/VGS/VDS in V, RD/RS in kOhm",
    }

    # Evaluate all roots and select the physically valid one
    candidates = []
    for id_ma in roots:
        vgs_v = -id_ma * rs_kohm
        vs_v = id_ma * rs_kohm
        vd_v = vdd_v - id_ma * rd_kohm
        vds_v = vdd_v - id_ma * (rd_kohm + rs_kohm)
        candidates.append(
            {
                "ID_mA": id_ma,
                "VGS_V": vgs_v,
                "VS_V": vs_v,
                "VD_V": vd_v,
                "VDS_V": vds_v,
            }
        )
    details["candidates"] = candidates

    physical = []
    for c in candidates:
        id_ma = c["ID_mA"]
        vgs_v = c["VGS_V"]
        vds_v = c["VDS_V"]
        # Physical range for this model: VP <= VGS <= 0 and ID between 0 and IDSS
        if id_ma < -1e-9 or id_ma > idss_ma + 1e-6:
            continue
        if vgs_v < vp_v - 1e-9 or vgs_v > 1e-9:
            continue
        physical.append(c)

    if not physical:
        return QPointResult(
            valid=False,
            status="Warning",
            idq_ma=None,
            vgsq_v=None,
            vdsq_v=None,
            vs_v=None,
            vd_v=None,
            region="no-physical-root",
            warnings=[
                "No physical root found in range VP <= VGS <= 0. "
                "Check parameters or model assumptions."
            ],
            details=details,
        )

    # If more than one (unlikely), pick the one closest to middle of valid range / smallest |VGS|
    # but also prefer the one satisfying saturation.
    def score(c):
        vgs_v = c["VGS_V"]
        vds_v = c["VDS_V"]
        sat_margin = vds_v - (vgs_v - vp_v)
        in_sat = sat_margin >= -1e-9
        return (0 if in_sat else 1, abs(c["VGS_V"]))  # prefer saturation, then smaller magnitude

    physical.sort(key=score)
    chosen = physical[0]

    idq = float(chosen["ID_mA"])
    vgsq = float(chosen["VGS_V"])
    vs = float(chosen["VS_V"])
    vd = float(chosen["VD_V"])
    vdsq = float(chosen["VDS_V"])

    warnings: List[str] = []
    saturation_limit = vgsq - vp_v  # VDS must be >= VGS - VP
    saturation_ok = vdsq >= saturation_limit - 1e-9

    if not saturation_ok:
        warnings.append(
            "Saturation condition not satisfied: "
            f"VDS={vdsq:.4g} V < VGS-VP={saturation_limit:.4g} V. "
            "Shockley saturation model is not applicable; result is not a reliable Q-point."
        )

    if vdsq < -1e-9:
        warnings.append("VDS is negative; circuit bias is not physically valid for this configuration.")

    region = "saturation" if saturation_ok else "not-saturation (model not applicable)"
    valid = saturation_ok and vdsq >= -1e-9
    status = "Valid" if valid else "Warning"

    details["selected_root"] = chosen
    details["saturation_limit_V"] = saturation_limit
    details["saturation_margin_V"] = vdsq - saturation_limit

    return QPointResult(
        valid=valid,
        status=status,
        idq_ma=idq,
        vgsq_v=vgsq,
        vdsq_v=vdsq,
        vs_v=vs,
        vd_v=vd,
        region=region,
        warnings=warnings,
        details=details,
    )


def format_qpoint(result: QPointResult) -> str:
    """Human-readable summary for CLI output."""
    lines = []
    lines.append(f"Status: {result.status}")
    lines.append(f"Region: {result.region}")
    if result.idq_ma is None:
        lines.append("Q-point: not available")
    else:
        lines.append(f"IDQ  = {result.idq_ma:.6g} mA")
        lines.append(f"VGSQ = {result.vgsq_v:.6g} V")
        lines.append(f"VS   = {result.vs_v:.6g} V")
        lines.append(f"VD   = {result.vd_v:.6g} V")
        lines.append(f"VDSQ = {result.vdsq_v:.6g} V")
        lines.append(f"Check VGS = -ID*RS: {-result.idq_ma * (result.vs_v / result.idq_ma) if result.idq_ma else 0:.6g} V")
    if result.warnings:
        lines.append("Warnings:")
        for w in result.warnings:
            lines.append(f"  - {w}")
    return "\n".join(lines)
