"""Finding the ball in a camera frame and reading its orientation.

The ball is painted half black and half white. The border between the halves is a great
circle, so its distance from the centre of the ball in the picture is radius * z, where z
is how far the axis of the halves points towards the camera.

Vectors use x to the right in the picture, y up and z towards the camera.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image

INSIDE = 0.95  # share of the radius that is used, to stay clear of the outline
MIN_CONTRAST = 40  # grey levels between the halves, less means that only one is visible


@dataclass(frozen=True)
class Pose:
    """Position of the ball in pixels and the unit vector to the middle of its white half.

    border is the distance from the centre to the border of the halves, positive when the
    border lies on the black side.
    """

    x: float
    y: float
    radius: float
    border: float
    white: np.ndarray


@lru_cache(maxsize=1)
def _u2net():
    from rembg import new_session

    return new_session("u2net")


def find_ball(frame: np.ndarray) -> np.ndarray:
    """Return a mask of the ball, made with U2-Net. The first call downloads the model, 168 MB."""
    from rembg import remove

    return np.array(remove(Image.fromarray(frame), session=_u2net(), only_mask=True))


def fit_circle(mask: np.ndarray) -> tuple[float, float, float]:
    """Fit a circle to the outline of the largest area in a mask. Returns x, y and radius."""
    outlines, _ = cv2.findContours((mask > 127).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not outlines:
        raise ValueError("no ball found")
    points = max(outlines, key=cv2.contourArea).reshape(-1, 2).astype(float)
    if len(points) < 10:
        raise ValueError("no ball found")

    def fit(points: np.ndarray) -> tuple[float, float, float]:
        terms = np.column_stack([2 * points, np.ones(len(points))])
        (x, y, c), *_ = np.linalg.lstsq(terms, (points**2).sum(axis=1), rcond=None)
        return x, y, float(np.sqrt(c + x**2 + y**2))

    x, y, radius = fit(points)
    error = np.abs(np.hypot(points[:, 0] - x, points[:, 1] - y) - radius)
    return fit(points[error < 0.05 * radius])


def find_pose(frame: np.ndarray, mask: np.ndarray) -> Pose:
    """Read the pose of the ball from a grey frame and the mask of the ball."""
    x, y, radius = fit_circle(mask)
    smooth = cv2.GaussianBlur(frame, (0, 0), radius / 200)
    rows, columns = np.ogrid[: frame.shape[0], : frame.shape[1]]
    inside = (columns - x) ** 2 + (rows - y) ** 2 < (INSIDE * radius) ** 2

    ball = smooth[inside]
    level, _ = cv2.threshold(ball, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    is_white = ball > level
    if is_white.all() or ball[is_white].mean() - ball[~is_white].mean() < MIN_CONTRAST:
        raise ValueError("only one half of the ball is visible")

    # The axis runs through the centre of the ball and the middle of the smaller visible part.
    white_is_smaller = is_white.mean() < 0.5
    part = is_white if white_is_smaller else ~is_white
    row, column = (index[part].mean() for index in np.nonzero(inside))
    axis = np.array([column - x, row - y]) * (1 if white_is_smaller else -1)
    axis /= np.hypot(*axis)

    # Walk along the axis from black to white. The border is the split with the fewest exceptions.
    steps = np.arange(-INSIDE * radius, INSIDE * radius, 0.5)
    line = (np.array([[x], [y]]) + axis[:, None] * steps).astype(np.float32)
    white = cv2.remap(smooth, line[0][None], line[1][None], cv2.INTER_LINEAR)[0] > level
    exceptions = np.cumsum(white) + np.cumsum(~white[::-1])[::-1]
    border = -steps[exceptions.argmin()]

    z = border / radius
    flat = np.sqrt(1 - z**2)
    return Pose(x, y, radius, border, np.array([flat * axis[0], -flat * axis[1], z]))


def draw_pose(frame: np.ndarray, pose: Pose) -> np.ndarray:
    """Draw the outline, the border point and the direction of the white half onto a frame."""
    image = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
    centre = np.array([pose.x, pose.y])
    axis = pose.white[:2] * [1, -1]
    direction = axis / np.hypot(*axis)
    width = max(2, round(pose.radius / 100))

    def pixel(point: np.ndarray) -> tuple[int, int]:
        return round(float(point[0])), round(float(point[1]))

    cv2.circle(image, pixel(centre), round(pose.radius), (230, 130, 20), width, cv2.LINE_AA)
    cv2.arrowedLine(image, pixel(centre), pixel(centre + axis * pose.radius), (30, 30, 220), width, cv2.LINE_AA)
    cv2.circle(image, pixel(centre - direction * pose.border), 3 * width, (0, 165, 255), -1, cv2.LINE_AA)
    return image
