"""Times of the camera frames and of the coil log."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

FRAME_NAME = re.compile(r"(?:(\d{8}_\d{9})_|\D|^)(\d+)$")


def frame_number_and_start(name: str) -> tuple[int, pd.Timestamp | None]:
    """Read the frame number, and the start of the recording if the file name has it.

    "20250312_152853986_0235.tiff" is frame 235 of a recording that started at 15:28:53.986.
    """
    match = FRAME_NAME.search(Path(name).stem)
    if not match:
        raise ValueError(f"{name} does not end with a frame number")
    start, number = match.groups()
    return int(number), pd.to_datetime(start, format="%Y%m%d_%H%M%S%f") if start else None


def read_coil_log(path: str | Path) -> pd.DataFrame:
    """Read a coil log with the columns Nr, date, time, Ux, Uy, Uz and U3."""
    log = pd.read_csv(path, sep=r"\s+")
    log["timestamp"] = pd.to_datetime(log["date"] + " " + log["time"], format="%Y.%m.%d %H:%M:%S.%f", errors="coerce")
    log = log.dropna(subset=["timestamp"]).sort_values("timestamp", ignore_index=True)
    return log[["timestamp", "Ux", "Uy", "Uz", "U3"]]


def match_times(left: pd.DataFrame, right: pd.DataFrame, tolerance_ms: float) -> pd.DataFrame:
    """Give every row of left the row of right that is nearest in time.

    Rows with nothing within the tolerance are dropped.
    """
    left, right = (table.astype({"timestamp": "datetime64[ns]"}).sort_values("timestamp") for table in (left, right))
    tolerance = pd.Timedelta(milliseconds=tolerance_ms)
    return (
        pd.merge_asof(left, right.assign(matched=True), on="timestamp", direction="nearest", tolerance=tolerance)
        .dropna(subset=["matched"])
        .drop(columns="matched")
    )
