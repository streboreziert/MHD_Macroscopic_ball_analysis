"""Track the ball in a folder of camera frames.

    python scripts/process_ball_images.py data/frames

Writes results/moments.csv with the direction of the magnetic moment in every frame, and
pictures that show what was found.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import pandas as pd

from ball_analysis.timing import frame_number_and_start
from ball_analysis.tracking import draw_pose, find_ball, find_pose

IMAGE_TYPES = {".tiff", ".tif", ".png", ".jpg", ".jpeg"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("frames", type=Path, help="folder with the frames of one recording")
    parser.add_argument("--interval", type=float, default=30, metavar="MS", help="time between frames, 30 ms")
    parser.add_argument("--start", type=pd.Timestamp, help="time of frame 0, if the file names do not have it")
    parser.add_argument("--pole", choices=("white", "black"), default="white", help="half the moment points to")
    parser.add_argument("--no-pictures", action="store_true", help="write only the table")
    parser.add_argument("--out", type=Path, default=Path("results"), help="folder for the results")
    args = parser.parse_args()

    paths = sorted(path for path in args.frames.iterdir() if path.suffix.lower() in IMAGE_TYPES)
    if not paths:
        parser.error(f"no images in {args.frames}")
    pictures = args.out / "pictures"
    (args.out if args.no_pictures else pictures).mkdir(parents=True, exist_ok=True)

    rows = []
    for path in paths:
        number, start = frame_number_and_start(path.name)
        start = args.start or start
        if start is None:
            parser.error(f"{path.name} has no start time, add it with --start")
        frame = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        try:
            pose = find_pose(frame, find_ball(frame))
        except ValueError as problem:
            print(f"{path.name}: skipped, {problem}")
            continue
        moment = pose.white if args.pole == "white" else -pose.white
        rows.append(
            {
                "frame": number,
                "timestamp": start + pd.Timedelta(milliseconds=number * args.interval),
                **dict(zip(("mx", "my", "mz"), moment.round(5), strict=True)),
                "x_px": round(pose.x, 1),
                "y_px": round(pose.y, 1),
                "radius_px": round(pose.radius, 1),
                "border_px": round(pose.border, 1),
            }
        )
        print(f"{path.name}: moment {moment[0]:+.3f} {moment[1]:+.3f} {moment[2]:+.3f}")
        if not args.no_pictures:
            cv2.imwrite(str(pictures / f"{path.stem}.jpg"), draw_pose(frame, pose))

    if not rows:
        parser.exit(1, "The ball was not found in any frame\n")
    table = args.out / "moments.csv"
    pd.DataFrame(rows).sort_values("frame").to_csv(table, index=False, date_format="%Y-%m-%d %H:%M:%S.%f")
    print(f"Saved {len(rows)} of {len(paths)} frames in {table}")


if __name__ == "__main__":
    main()
