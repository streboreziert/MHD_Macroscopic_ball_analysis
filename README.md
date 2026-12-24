# MHD_Macroscopic_ball_analysis

Measures how a magnetic ball turns in a rotating field. The ball is painted half black and half
white, so every video frame shows which way its magnetic moment points and how far it trails the field.

<p align="center">
  <img src="docs/tracking.jpg" alt="Three frames of the ball with its outline, the border of the halves and the moment" width="900">
</p>

## How it works

1. U2-Net separates the ball from the background, and a circle is fitted to its outline.
2. The border between the halves is a great circle. Its distance from the centre of the ball,
   divided by the radius, is the part of the moment that points towards the camera.
3. Each frame gets the coil reading taken at the same moment, and the angle between the moment and
   the field is the lag.

## Quick start

Needs Python 3.10 or newer. The first run downloads the U2-Net model, 168 MB.

```sh
git clone https://github.com/streboreziert/MHD_Macroscopic_ball_analysis
cd MHD_Macroscopic_ball_analysis
pip install -e .
python scripts/process_ball_images.py data/frames
python scripts/align_coil_vector_with_ball.py results/moments.csv data/coils/20250312_152857.txt
python scripts/lag_angle.py results/aligned.csv
```

| Script | Reads | Writes to `results/` |
|---|---|---|
| `process_ball_images.py` | a folder of frames | `moments.csv` and a marked picture of every frame |
| `align_coil_vector_with_ball.py` | `moments.csv` and the coil log | `aligned.csv` with moment and field |
| `lag_angle.py` | `aligned.csv`, or one table for the moment and one for the field | `lag.csv` with lag angle, inclination and azimuth in degrees |

`--help` shows the options of each one.

## Your own recordings

| What | Expected |
|---|---|
| Frames | grey images that end with the frame number, like `20250312_152853986_0235.tiff`. Date and time are the start of the recording. Add `--start` if the names do not have it |
| Frame rate | 30 ms between frames, change it with `--interval` |
| Moment | points to the white half, `--pole black` turns it around |
| Coil log | columns `Nr date time Ux Uy Uz U3`, in volts |
| Coil pairs of different strength | `--field-per-volt X Y Z` turns volts into field |

Vectors use x to the right in the picture, y up and z towards the camera. A frame is skipped when
only one half of the ball can be seen.

[data/README.md](data/README.md) describes the sample recording.

## Tests

```sh
pip install -e ".[test]"
pytest
```

## Papers

- The toolkit, [arXiv 2508.03701](https://arxiv.org/abs/2508.03701). The version in the paper is
  [v1.0.0](https://doi.org/10.5281/zenodo.15530413) on Zenodo
- Macroscopic experiments on magnetic particle dynamics, Magnetohydrodynamics **61**(4), 447–458 (2025)
- J. Magn. Magn. Mater. **648**, 174079 (2026), [doi:10.1016/j.jmmm.2026.174079](https://doi.org/10.1016/j.jmmm.2026.174079)

Made at the Laboratory of Magnetic Soft Materials, University of Latvia. MIT license.
