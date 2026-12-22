"""Interactively create a calibration profile for a fixed camera view."""

import argparse
import json
import sys
from pathlib import Path

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from detection.streetlight_selector import select_streetlights


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path, help="Video whose first frame is used for calibration.")
    args = parser.parse_args()

    output = Path("output/streetlight_tests/manual_calibration") / f"{args.video.stem}.json"
    if output.exists():
        parser.exit(1, f"Calibration already exists at {output}. Back it up before creating another.\n")

    selected = select_streetlights(str(args.video))
    if not selected:
        parser.exit(1, "Calibration selection was cancelled or incomplete.\n")

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as profile:
        json.dump(selected, profile, indent=4)
    print(f"Saved calibration for {args.video}: {output}")


if __name__ == "__main__":
    main()
