import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import os
import math
import cv2

from detection.streetlight_detection import (
    identify_eight_lights,
    draw_light_positions
)
from tests.calibration_fixtures import LIGHT_IDS, LOW_TRAFFIC_VIDEO, load_low_traffic_lights

VIDEO_FOLDER = "input_videos"
OUTPUT_FOLDER = "output/streetlight_tests"

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

videos = [
    "empty_road.mp4",
    "high_to_medium_traffic.mp4",
    "low_traffic.mp4",
    "cctv_road.mp4"
]

failed = False
for video_name in videos:

    video_path = os.path.join(VIDEO_FOLDER, video_name)

    print("\nTesting:", video_name)

    result = identify_eight_lights(video_path)

    print("Success:", result["success"])
    print("Message:", result["message"])
    print("Candidate count:", len(result["candidates"]))

    if not result["success"] or result["lights"].keys() != LIGHT_IDS:
        print("Detection needs improvement.")
        failed = True
        continue

    cap = cv2.VideoCapture(video_path)
    ret, frame = cap.read()
    cap.release()

    if not ret:
        print(f"Could not read the first frame of {video_path}.")
        failed = True
        continue

    if video_name == LOW_TRAFFIC_VIDEO.name:
        expected_lights = load_low_traffic_lights()
        height, width = frame.shape[:2]
        for light_id, expected in expected_lights.items():
            actual = result["lights"][light_id]
            error = math.hypot(width * (actual["x"] - expected["x"]),
                               height * (actual["y"] - expected["y"]))
            print(f"{light_id} low-traffic profile offset: {error:.3f} pixels")
            if error > 4:
                failed = True

    output = draw_light_positions(frame, result["lights"])
    output_path = os.path.join(OUTPUT_FOLDER, video_name.replace(".mp4", "_detected.jpg"))
    if cv2.imwrite(output_path, output):
        print("Saved preview:", output_path)
    else:
        print("Unable to save preview:", output_path)
        failed = True

    for light_id, position in result["lights"].items():
        print(light_id, position)

if failed:
    raise SystemExit(1)
