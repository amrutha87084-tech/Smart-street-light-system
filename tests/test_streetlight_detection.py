import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import os
import cv2

from detection.streetlight_detection import (
    identify_eight_lights,
    draw_light_positions
)

VIDEO_FOLDER = "input_videos"
OUTPUT_FOLDER = "output/streetlight_tests"

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

videos = [
    "empty_road.mp4",
    "high_to_medium_traffic.mp4",
    "low_traffic.mp4",
    "cctv_road.mp4"
]

for video_name in videos:

    video_path = os.path.join(VIDEO_FOLDER, video_name)

    print("\nTesting:", video_name)

    result = identify_eight_lights(video_path)

    print("Success:", result["success"])
    print("Message:", result["message"])
    print("Candidate count:", len(result["candidates"]))

    if not result["success"]:
        print("Detection needs improvement.")
        continue

    cap = cv2.VideoCapture(video_path)
    ret, frame = cap.read()
    cap.release()

    if ret:
        output = draw_light_positions(
            frame,
            result["lights"]
        )

        output_path = os.path.join(
            OUTPUT_FOLDER,
            video_name.replace(".mp4", "_detected.jpg")
        )

        cv2.imwrite(output_path, output)

        print("Saved preview:", output_path)

    for light_id, position in result["lights"].items():
        print(light_id, position)
