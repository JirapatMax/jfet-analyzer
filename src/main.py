"""CLI entry point for JFET Analyzer (Lab 05).

Examples:
  python -m src.main
  python -m src.main --idss 8 --vp -4
  python -m src.main --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1
  python -m src.main --idss 8 --vp -4 --vdd 6 --rd 2 --rs 1

Units: IDSS in mA, VP/VDD/VGS/VDS in V, RD/RS in kOhm.
"""

from __future__ import annotations

import argparse
from pathlib import Path

try:
    from .jfet_model import transfer_curve, format_transfer_table, validate_jfet_params
    from .self_bias import solve_self_bias_qpoint
except ImportError:  # allow: python src/main.py
    from jfet_model import transfer_curve, format_transfer_table, validate_jfet_params
    from self_bias import solve_self_bias_qpoint


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="N-channel JFET transfer curve + self-bias Q-point analyzer")
    p.add_argument("--idss", type=float, default=8.0, help="IDSS in mA (default: 8)")
    p.add_argument("--vp", type=float, default=-4.0, help="VP=VGS(off) in V, negative for N-channel (default: -4)")
    p.add_argument("--vdd", type=float, default=15.0, help="VDD in V (default: 15)")
    p.add_argument("--rd", type=float, default=2.0, help="RD in kOhm (default: 2)")
    p.add_argument("--rs", type=float, default=1.0, help="RS in kOhm (default: 1)")
    p.add_argument("--points", type=int, default=101, help="Number of points for transfer curve (default: 101)")
    p.add_argument("--no-plot", action="store_true", help="Skip matplotlib plot generation")
    p.add_argument("--out", type=str, default="outputs/transfer_curve.png", help="Output plot path")
    return p


def plot_curve(points, idss_ma, vp_v, out_path: Path) -> Path | None:
    try:
        import matplotlib.pyplot as plt
    except Exception as e:
        print(f"[WARN] matplotlib not available, skipping plot: {e}")
        return None

    xs = [p.vgs_v for p in points]
    ys = [p.id_ma for p in points]

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(xs, ys, color="#07766e", linewidth=2, label="Shockley model")
    ax.axvline(vp_v, color="#a65a2c", linestyle="--", linewidth=1, label=f"VP = {vp_v:g} V")
    ax.axhline(idss_ma, color="#547087", linestyle=":", linewidth=1, label=f"IDSS = {idss_ma:g} mA")
    ax.scatter([0], [idss_ma], color="#a65a2c", zorder=3, label="(VGS=0, ID=IDSS)")
    ax.set_title("N-channel JFET Transfer Characteristic")
    ax.set_xlabel("VGS (V)")
    ax.set_ylabel("ID (mA)")
    ax.set_xlim(min(xs) - 0.2, max(xs) + 0.2)
    ax.set_ylim(bottom=0)
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def main() -> int:
    args = build_parser().parse_args()

    print("=== JFET Analyzer (N-channel, DC model) ===")
    print("Units: IDSS/ID in mA, VGS/VDS/VDD/VP in V, RD/RS in kOhm (mA*kOhm = V)")
    print()

    # Transfer curve
    print("[1] Transfer Characteristic")
    print(f"Input: IDSS={args.idss:g} mA, VP={args.vp:g} V, VGS range: {args.vp:g} V to 0 V")
    validate_jfet_params(args.idss, args.vp)
    points = transfer_curve(args.idss, args.vp, vgs_min_v=args.vp, vgs_max_v=0.0, points=args.points)
    print(format_transfer_table(points, step=max(1, args.points // 10)))
    print()

    if not args.no_plot:
        out = plot_curve(points, args.idss, args.vp, Path(args.out))
        if out:
            print(f"Plot saved: {out.as_posix()}")
            print()

    # Self-bias Q-point
    print("[2] Self-Bias Q-Point")
    print(
        f"Input: VDD={args.vdd:g} V, RD={args.rd:g} kOhm, RS={args.rs:g} kOhm, "
        f"IDSS={args.idss:g} mA, VP={args.vp:g} V"
    )
    result = solve_self_bias_qpoint(args.vdd, args.rd, args.rs, args.idss, args.vp)
    print(f"Status: {result.status}")
    print(f"Region: {result.region}")
    if result.idq_ma is not None:
        print(f"IDQ  = {result.idq_ma:.6g} mA")
        print(f"VGSQ = {result.vgsq_v:.6g} V")
        print(f"VS   = {result.vs_v:.6g} V")
        print(f"VD   = {result.vd_v:.6g} V")
        print(f"VDSQ = {result.vdsq_v:.6g} V")
        sat_limit = result.vgsq_v - args.vp
        print(f"Saturation check: VDSQ ({result.vdsq_v:.6g} V) >= VGSQ-VP ({sat_limit:.6g} V) ? {result.vdsq_v >= sat_limit - 1e-9}")
    else:
        print("Q-point: not available")
    if result.warnings:
        print("Warnings:")
        for w in result.warnings:
            print(f"  - {w}")

    return 0 if result.valid or result.idq_ma is not None else 1


if __name__ == "__main__":
    raise SystemExit(main())
