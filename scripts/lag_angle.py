"""Compute how far the magnetic moment trails the field.

    python scripts/lag_angle.py results/aligned.csv
    python scripts/lag_angle.py moment.csv field.csv

The first form reads both vectors from one table. The second pairs two tables by time.
Columns are timestamp, mx, my, mz for the moment and timestamp, Bx, By, Bz for the field.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from ball_analysis.angles import azimuth, inclination, lag_angle, vectors


def read(path: Path, prefix: str) -> pd.DataFrame:
    """Read the times and one vector per row from a table."""
    table = pd.read_csv(path)
    name = next((name for name in ("timestamp", "time", "t") if name in table), None)
    if name is None:
        raise SystemExit(f"{path} has no timestamp column")
    times = table[name]
    if not pd.api.types.is_numeric_dtype(times):
        times = pd.to_datetime(times).astype("datetime64[ns]")
    columns = [f"{prefix}{axis}" for axis in "xyz"]
    result = pd.DataFrame(vectors(table, prefix), columns=columns).assign(timestamp=times)
    return result.sort_values("timestamp", ignore_index=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("moment", type=Path, help="table with the moment, and the field if there is no second table")
    parser.add_argument("field", type=Path, nargs="?", help="table with the field")
    parser.add_argument("--out", type=Path, default=Path("results/lag.csv"))
    args = parser.parse_args()

    moments, fields = read(args.moment, "m"), read(args.field or args.moment, "B")
    recorded = moments["timestamp"].between(fields["timestamp"].min(), fields["timestamp"].max())
    table = pd.merge_asof(moments[recorded], fields, on="timestamp", direction="nearest")
    if table.empty:
        parser.exit(1, "The two tables do not overlap in time\n")
    moment = table[["mx", "my", "mz"]].to_numpy()

    result = pd.DataFrame(
        {
            "timestamp": table["timestamp"],
            "lag_angle": lag_angle(moment, table[["Bx", "By", "Bz"]].to_numpy()).round(3),
            "inclination": inclination(moment).round(3),
            "azimuth": azimuth(moment).round(3),
        }
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(args.out, index=False)
    lag = result["lag_angle"]
    print(f"Lag angle {lag.mean():.1f} degrees on average, {lag.min():.1f} to {lag.max():.1f}, in {len(lag)} frames")
    print(f"Saved {args.out}")


if __name__ == "__main__":
    main()
