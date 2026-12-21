import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from detection.automatic_calibration import automatic_calibration

VIDEO_PATH = "input_videos/Complete_light_failure.mp4"

result = automatic_calibration(
    VIDEO_PATH,
    "auto_complete_failure"
)

print("\nAUTOMATIC CALIBRATION TEST")
print("-" * 40)

print("Success:", result["success"])
print("Message:", result["message"])

if result["success"]:

    print("Detected candidates:", result["candidate_count"])

    for light_id, position in result["lights"].items():
        print(
            light_id,
            "X:", round(position["x"], 3),
            "Y:", round(position["y"], 3)
        )

    print("\nSaved file:", result["file"])
    