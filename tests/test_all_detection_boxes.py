import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2
from detection.streetlight_detection import detect_candidates

VIDEO_PATH = "input_videos/Complete_light_failure.mp4"

cap = cv2.VideoCapture(VIDEO_PATH)
ret, frame = cap.read()
cap.release()

if not ret:
    print("Unable to read video.")
    raise SystemExit(1)

candidates = detect_candidates(frame, conf=0.20)

for i, item in enumerate(candidates):

    x1, y1, x2, y2 = map(int, item["box"])

    cv2.rectangle(
        frame,
        (x1, y1),
        (x2, y2),
        (0, 255, 0),
        2
    )

    label = f"C{i+1}: {item['confidence']:.2f}"

    cv2.putText(
        frame,
        label,
        (x1, max(20, y1 - 8)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (0, 0, 255),
        2
    )

cv2.imwrite("output/previews/all_detection_candidates.jpg", frame)

print("Total detections:", len(candidates))
print("Saved: all_detection_candidates.jpg")
