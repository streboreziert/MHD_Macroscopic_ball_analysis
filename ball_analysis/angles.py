"""Angles between the magnetic moment and the field."""

from __future__ import annotations

import numpy as np
import pandas as pd


def lag_angle(moment: np.ndarray, field: np.ndarray) -> np.ndarray:
    """Angle in degrees between each moment and the field at the same time."""
    cross = np.linalg.norm(np.cross(moment, field), axis=-1)
    return np.degrees(np.arctan2(cross, (moment * field).sum(axis=-1)))


def inclination(moment: np.ndarray) -> np.ndarray:
    """Angle in degrees of each moment out of the picture plane, positive towards the camera."""
    return np.degrees(np.arctan2(moment[:, 2], np.hypot(moment[:, 0], moment[:, 1])))


def azimuth(moment: np.ndarray) -> np.ndarray:
    """Direction in degrees of each moment in the picture plane, counterclockwise from x."""
    return np.degrees(np.arctan2(moment[:, 1], moment[:, 0]))


def vectors(table: pd.DataFrame, prefix: str) -> np.ndarray:
    """Return the columns such as mx, my, mz (prefix m), or x, y, z if those are missing."""
    names = {name.lower(): name for name in table.columns}
    for candidate in (prefix, ""):
        columns = [names.get(f"{candidate}{axis}".lower()) for axis in "xyz"]
        if all(columns):
            return table[columns].to_numpy(float)
    raise ValueError(f"no columns {prefix}x, {prefix}y, {prefix}z")
