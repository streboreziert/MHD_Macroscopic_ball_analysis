#!/usr/bin/env python3
"""Lag angle α between moment and coil field. No camera required."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import math


def load(path: Path) -> list[tuple[float, float, float, float]]:
    rows = []
    with path.open() as f:
        r = csv.DictReader(f)
        keys = [k.lower() for k in (r.fieldnames or [])]
        def pick(row, *names):
            lower = {k.lower(): v for k, v in row.items()}
            for n in names:
                if n in lower and lower[n] not in (None, ""):
                    return float(lower[n])
            raise KeyError(names)
        for row in r:
            t = pick(row, "timestamp", "t", "time")
            x = pick(row, "x", "bx", "mx")
            y = pick(row, "y", "by", "my")
            z = pick(row, "z", "bz", "mz")
            rows.append((t, x, y, z))
    return rows


def unit(x, y, z):
    n = math.sqrt(x * x + y * y + z * z) or 1.0
    return x / n, y / n, z / n


def angle(a, b) -> float:
    dot = max(-1.0, min(1.0, a[0] * b[0] + a[1] * b[1] + a[2] * b[2]))
    return math.degrees(math.acos(dot))


def main() -> None:
    p = argparse.ArgumentParser(description="Moment vs field lag angle")
    p.add_argument("--moment", required=True, type=Path)
    p.add_argument("--field", required=True, type=Path)
    p.add_argument("--out", type=Path, default=Path("lag.csv"))
    a = p.parse_args()
    m, f = load(a.moment), load(a.field)
    n = min(len(m), len(f))
    alphas = []
    with a.out.open("w", newline="") as out:
        w = csv.writer(out)
        w.writerow(["timestamp", "alpha_deg"])
        for i in range(n):
            um = unit(*m[i][1:])
            uf = unit(*f[i][1:])
            al = angle(um, uf)
            alphas.append(al)
            w.writerow([m[i][0], f"{al:.4f}"])
    mean = sum(alphas) / len(alphas) if alphas else 0
    print(f"n={n}  mean_alpha_deg={mean:.3f}  wrote {a.out}")


if __name__ == "__main__":
    main()
