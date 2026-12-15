"""JFET transfer characteristic model (N-channel, Shockley equation).

Units convention (consistent across the project):
- Current: mA
- Voltage: V
- Resistance: kOhm
Note: mA * kOhm = V
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List


@dataclass
class TransferPoint:
    vgs_v: float
    id_ma: float
    status: str  # valid | cutoff


def validate_jfet_params(idss_ma: float, vp_v: float) -> None:
    """Validate JFET parameters for the N-channel Shockley model used in this lab."""
    if idss_ma <= 0:
        raise ValueError("IDSS must be > 0 mA.")
    if vp_v >= 0:
        raise ValueError("VP (VGS(off)) must be < 0 V for an N-channel JFET in this model.")


def shockley_id_ma(vgs_v: float, idss_ma: float, vp_v: float) -> tuple[float, str]:
    """Compute drain current ID (mA) from Shockley equation.

    Model scope:
    - Valid (saturation model): VP <= VGS <= 0 -> ID = IDSS * (1 - VGS/VP)^2
    - Cutoff: VGS <= VP -> ID ~ 0
    - VGS > 0: outside this lab's model scope -> ValueError
    """
    validate_jfet_params(idss_ma, vp_v)

    if vgs_v > 0:
        raise ValueError(
            f"VGS={vgs_v:.4g} V is outside lab scope (VGS > 0). "
            "This model does not use Shockley equation for forward-biased gate."
        )

    if vgs_v <= vp_v:
        return 0.0, "cutoff"

    # VP < VGS <= 0
    id_ma = idss_ma * (1 - (vgs_v / vp_v)) ** 2
    # Numerical guard
    if id_ma < 0:
        id_ma = 0.0
    if id_ma > idss_ma:
        id_ma = idss_ma
    return id_ma, "valid"


def transfer_curve(
    idss_ma: float,
    vp_v: float,
    vgs_min_v: float | None = None,
    vgs_max_v: float = 0.0,
    points: int = 101,
) -> List[TransferPoint]:
    """Generate transfer-curve data points from vgs_min_v to vgs_max_v.

    Default vgs_min_v is VP (or slightly below VP to show cutoff edge clearly).
    """
    validate_jfet_params(idss_ma, vp_v)
    if points < 2:
        raise ValueError("points must be >= 2")
    if vgs_max_v > 0:
        raise ValueError("vgs_max_v must be <= 0 V for this lab scope.")

    if vgs_min_v is None:
        vgs_min_v = vp_v

    if vgs_min_v > vgs_max_v:
        raise ValueError("vgs_min_v must be <= vgs_max_v")

    step = (vgs_max_v - vgs_min_v) / (points - 1)
    result: List[TransferPoint] = []
    for i in range(points):
        vgs = vgs_min_v + i * step
        # Clamp tiny floating error around 0
        if abs(vgs) < 1e-12:
            vgs = 0.0
        # For plotting range we allow values below VP (cutoff) by returning 0
        if vgs <= vp_v:
            id_ma, status = 0.0, "cutoff"
        elif vgs > 0:
            # should not happen due to checks above
            raise ValueError("VGS > 0 is outside scope")
        else:
            id_ma, status = shockley_id_ma(vgs, idss_ma, vp_v)
        result.append(TransferPoint(vgs_v=vgs, id_ma=id_ma, status=status))

    return result


def format_transfer_table(points: List[TransferPoint], step: int = 10) -> str:
    """Return a small text table (sampled) for terminal display."""
    lines = [f"{'VGS (V)':>10} {'ID (mA)':>12} {'status':>10}", "-" * 36]
    for i, p in enumerate(points):
        if i % step == 0 or i == len(points) - 1:
            lines.append(f"{p.vgs_v:>10.3f} {p.id_ma:>12.4f} {p.status:>10}")
    return "\n".join(lines)
