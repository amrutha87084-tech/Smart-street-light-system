import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2
from detection.streetlight_detection import detect_candidates

VIDEO_PATH = "input_videos/Complete_light_failure.mp4"

cap = cv2.VideoCapture(VIDEO_PATH)

if not cap.isOpened():
    print("Unable to open video.")
    raise SystemExit(1)

frame_numbers = [0, 24, 48, 72, 96, 120, 144, 168, 192, 216]

for frame_number in frame_numbers:

    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)

    ret, frame = cap.read()

    if not ret:
        continue

    candidates = detect_candidates(frame, conf=0.20)

    print(f"\nFRAME {frame_number}")
    print("Detected:", len(candidates))

    for i, item in enumerate(candidates):
        print(
            f"Candidate {i + 1}: "
            f"X={item['x']:.3f}, "
            f"Y={item['y']:.3f}, "
            f"Confidence={item['confidence']:.3f}"
        )

cap.release()
