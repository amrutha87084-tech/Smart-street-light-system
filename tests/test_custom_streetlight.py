import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2
from detection.streetlight_detection import detect_candidates

VIDEO_PATH = "input_videos/low_traffic.mp4"

cap = cv2.VideoCapture(VIDEO_PATH)

if not cap.isOpened():
    print("Cannot open video")
    raise SystemExit(1)

ret, frame = cap.read()

if not ret:
    print("Cannot read video frame")
    raise SystemExit(1)

candidates = detect_candidates(frame, conf=0.25)

output = frame.copy()

for item in candidates:
    x = int(item["x"] * frame.shape[1])
    y = int(item["y"] * frame.shape[0])

    cv2.circle(output, (x, y), 12, (0, 255, 0), 3)

    cv2.putText(
        output,
        f'{item["confidence"]:.2f}',
        (x + 10, y),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (0, 255, 0),
        2
    )

cv2.imwrite("output/previews/low_traffic_detection.jpg", output)

cap.release()

print("Saved low_traffic_detection.jpg")
print("Total detections:", len(candidates))
