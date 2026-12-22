import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2

from detection.calibration_manager import load_calibration
from detection.streetlight_detection import draw_light_positions

VIDEO_PATH = "input_videos/Complete_light_failure.mp4"

CALIBRATION_FILE = "data/streetlight_calibrations/auto_complete_failure.json"

calibration = load_calibration(CALIBRATION_FILE)

cap = cv2.VideoCapture(VIDEO_PATH)

ret, frame = cap.read()
cap.release()

if not ret:
    print("Unable to read video.")
    raise SystemExit(1)

output = draw_light_positions(frame, calibration)

cv2.imwrite(
    "output/previews/automatic_calibration_result.jpg",
    output
)

print("Automatic calibration visual saved successfully.")
