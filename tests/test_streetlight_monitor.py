import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cv2

from detection.calibration_manager import load_calibration
from detection.streetlight_monitor import StreetlightMonitor

VIDEO_PATH = "input_videos/Complete_light_failure.mp4"
CALIBRATION_FILE = "data/streetlight_calibrations/complete_light_failure.json"

calibration = load_calibration(CALIBRATION_FILE)
monitor = StreetlightMonitor(calibration)

cap = cv2.VideoCapture(VIDEO_PATH)

if not cap.isOpened():
    print("Unable to open video.")
    raise SystemExit(1)

fps = cap.get(cv2.CAP_PROP_FPS)
if fps <= 0:
    fps = 25

frame_interval = int(fps)

frame_number = 0
test_count = 0

while True:

    ret, frame = cap.read()

    if not ret:
        break

    if frame_number % frame_interval == 0:

        readings = monitor.measure_brightness(frame)

        monitor.update_brightness_history(readings)

        test_count += 1

        print(f"\nFRAME {frame_number}")

        for light_id, brightness in readings.items():
            print(f"{light_id}: {brightness}")

    frame_number += 1

cap.release()

print("\nBRIGHTNESS HISTORY SUMMARY")

for light_id, values in monitor.brightness_history.items():

    print(
        light_id,
        "Readings:", len(values),
        "Minimum:", round(min(values), 2) if values else 0,
        "Maximum:", round(max(values), 2) if values else 0
    )

print("\nTOTAL FRAMES SAMPLED:", test_count)
print("CONTINUOUS MONITORING TEST COMPLETED")
