from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import pytest

from ball_analysis.angles import azimuth, inclination, lag_angle, vectors
from ball_analysis.timing import frame_number_and_start, match_times, read_coil_log
from ball_analysis.tracking import find_ball, find_pose

DATA = Path(__file__).resolve().parent.parent / "data"
START = pd.Timestamp("2025-03-12 15:28:53.986")


def picture(white: np.ndarray, radius: float = 150, x: float = 310, y: float = 250) -> tuple[np.ndarray, np.ndarray]:
    """Draw a ball whose white half points to the given unit vector. Returns the frame and its mask."""
    rows, columns = np.mgrid[:480, :640]
    right, up = (columns - x) / radius, (y - rows) / radius
    inside = right**2 + up**2 < 1
    towards_camera = np.sqrt(np.clip(1 - right**2 - up**2, 0, None))
    is_white = right * white[0] + up * white[1] + towards_camera * white[2] > 0
    frame = np.where(inside, np.where(is_white, 235, 15), 120).astype(np.uint8)
    return cv2.GaussianBlur(frame, (0, 0), 1.5), inside.astype(np.uint8) * 255


def test_pose_of_drawn_balls():
    random = np.random.default_rng(1)
    for _ in range(60):
        z, angle = random.uniform(-0.8, 0.8), random.uniform(0, 2 * np.pi)
        flat = np.sqrt(1 - z**2)
        white = np.array([flat * np.cos(angle), flat * np.sin(angle), z])
        pose = find_pose(*picture(white))
        assert abs(pose.radius - 150) < 1
        assert lag_angle(pose.white, white) < 1.5


def test_ball_that_shows_one_half_is_refused():
    with pytest.raises(ValueError, match="one half"):
        find_pose(*picture(np.array([0, 0, 1.0])))


def test_frame_times_keep_the_milliseconds():
    assert frame_number_and_start("20250312_152853986_0235.tiff") == (235, START)
    assert frame_number_and_start("Basler a2A2590-60umBAS (40435188)_20250312_152853986_0235.tiff") == (235, START)
    assert frame_number_and_start("frame_0012.png") == (12, None)


def test_frames_outside_the_coil_log_are_dropped():
    log = pd.DataFrame({"timestamp": START + pd.to_timedelta([0, 2, 4, 6], unit="ms"), "Ux": [0.0, 1.0, 2.0, 3.0]})
    frames = pd.DataFrame({"timestamp": START + pd.to_timedelta([-50, 3.9, 60], unit="ms"), "frame": [1, 2, 3]})
    matched = match_times(frames, log, tolerance_ms=5)
    assert matched[["frame", "Ux"]].to_numpy().tolist() == [[2, 2.0]]


def test_angles():
    moment = np.array([[1.0, 0, 0], [0, 2, 0], [0, 1, 1]])
    field = np.array([[0.0, 3, 0], [0, 1, 0], [0, -1, -1]])
    np.testing.assert_allclose(lag_angle(moment, field), [90, 0, 180], atol=1e-6)
    np.testing.assert_allclose(inclination(moment), [0, 0, 45])
    np.testing.assert_allclose(azimuth(moment), [0, 90, 90])


def test_vector_columns():
    table = pd.DataFrame({"timestamp": [0], "Bx": [1], "By": [2], "Bz": [3]})
    assert vectors(table, "B").tolist() == [[1, 2, 3]]
    with pytest.raises(ValueError, match="mx"):
        vectors(table, "m")


def test_ball_in_the_sample_recording_trails_the_field():
    """Runs U2-Net on the sample frames, so the first run downloads its model."""
    poses, times = [], []
    for path in sorted((DATA / "frames").glob("*.tiff")):
        frame = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        number, start = frame_number_and_start(path.name)
        poses.append(find_pose(frame, find_ball(frame)))
        times.append(start + pd.Timedelta(milliseconds=30 * number))
    radii = [pose.radius for pose in poses]
    assert max(radii) - min(radii) < 0.01 * np.mean(radii)

    moments = pd.DataFrame([pose.white for pose in poses], columns=["mx", "my", "mz"]).assign(timestamp=times)
    matched = match_times(moments, read_coil_log(DATA / "coils" / "20250312_152857.txt"), tolerance_ms=5)
    lag = lag_angle(vectors(matched, "m"), vectors(matched, "U"))
    assert len(lag) == 6
    assert 20 < lag.mean() < 35 and lag.max() < 45
