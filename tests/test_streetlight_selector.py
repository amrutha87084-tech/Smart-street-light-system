import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import os

from detection.streetlight_selector import select_streetlights

VIDEO_PATH = "input_videos/Complete_light_failure.mp4"

selected_lights = select_streetlights(VIDEO_PATH)

if selected_lights:

    os.makedirs("data/streetlight_calibrations", exist_ok=True)

    calibration_file = "data/streetlight_calibrations/low_traffic.json"

    with open(calibration_file, "w") as file:
        json.dump(selected_lights, file, indent=4)

    print("\nSTREETLIGHT POSITIONS SAVED SUCCESSFULLY")

    print("File:", calibration_file)

    for light_id, position in selected_lights.items():
        print(
            light_id,
            "X:", round(position["x"], 3),
            "Y:", round(position["y"], 3)
        )

else:
    print("Selection was not completed.")
