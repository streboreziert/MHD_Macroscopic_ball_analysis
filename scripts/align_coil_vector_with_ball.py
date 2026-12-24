"""Give every tracked frame the coil field at the same moment.

    python scripts/align_coil_vector_with_ball.py results/moments.csv data/coils/20250312_152857.txt

Writes results/aligned.csv. Frames from before or after the coil log are left out.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from ball_analysis.timing import match_times, read_coil_log


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("moments", type=Path, help="table from process_ball_images.py")
    parser.add_argument("coil_log", type=Path, help="log with Nr, date, time, Ux, Uy, Uz and U3")
    parser.add_argument(
        "--field-per-volt",
        type=float,
        nargs=3,
        default=(1, 1, 1),
        metavar=("X", "Y", "Z"),
        help="field of each coil pair for one volt in the log, 1 1 1 if not given",
    )
    parser.add_argument("--tolerance", type=float, default=5, metavar="MS", help="largest time difference, 5 ms")
    parser.add_argument("--out", type=Path, default=Path("results/aligned.csv"))
    args = parser.parse_args()

    moments = pd.read_csv(args.moments, parse_dates=["timestamp"])
    aligned = match_times(moments, read_coil_log(args.coil_log), args.tolerance)
    for axis, factor in zip("xyz", args.field_per_volt, strict=True):
        aligned[f"B{axis}"] = aligned[f"U{axis}"] * factor

    args.out.parent.mkdir(parents=True, exist_ok=True)
    aligned.to_csv(args.out, index=False, date_format="%Y-%m-%d %H:%M:%S.%f")
    print(f"Saved {len(aligned)} frames in {args.out}")
    if len(aligned) < len(moments):
        print(f"Left out {len(moments) - len(aligned)} without a coil reading within {args.tolerance:g} ms")


if __name__ == "__main__":
    main()
