# Magnetic particle toolkit

Image pipeline for **3D rotation of a macroscopic magnetic particle** in viscous fluid under a rotating field. Companion to the MMML papers.

- [arXiv 2508.03701](https://arxiv.org/abs/2508.03701)
- J. Magn. Magn. Mater. **648**, 174079 (2026) · [doi:10.1016/j.jmmm.2026.174079](https://doi.org/10.1016/j.jmmm.2026.174079)
- Magnetohydrodynamics **61**(4), 447–458 (2025)

Site: [robertstreize.com](https://robertstreize.com/project.html?repo=MHD_Macroscopic_ball_analysis)

---

## What it does

From a video of a painted hemisphere, recover a **moment direction per frame**, then the **lag angle** against the Helmholtz field you actually applied.

```
frames ──► moment vectors (x,y,z) ──► α(t) vs coil B
```

| Script | Role |
|---|---|
| [`scr/process_ball_images.py`](scr/process_ball_images.py) | Contour / hemisphere centre from TIFF frames |
| [`scr/align_coil_vector_with_ball.py`](scr/align_coil_vector_with_ball.py) | Align moment CSV to coil B CSV |
| [`lag_angle.py`](lag_angle.py) | New: lag angle + inclination from two vector time series (no OpenCV) |

---

## Lag angle without the camera

```bash
python3 lag_angle.py --moment moment.csv --field field.csv
```

Both CSVs: `timestamp,x,y,z` (or `t,Bx,By,Bz`). Prints mean α and writes `lag.csv`.

This is the number the papers care about — how far the moment trails the driving field.

---

## Install

```bash
pip install -r requirements.txt
```

Frames: grayscale, clear black/white split, `frame_0000.png`… Field CSV must be time-aligned with the video.

MIT · Roberts Treize · MMML Lab, University of Latvia
