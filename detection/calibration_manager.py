
import json
import os


def save_calibration(selected_lights, file_path):

    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    with open(file_path, "w") as file:
        json.dump(selected_lights, file, indent=4)

    print("Calibration saved:", file_path)


def load_calibration(file_path):

    if not os.path.exists(file_path):
        raise FileNotFoundError(
            f"Calibration file not found: {file_path}"
        )

    with open(file_path, "r") as file:
        selected_lights = json.load(file)

    required_ids = [
        "SL1", "SL2", "SL3",
        "SR1", "SR2", "SR3"
    ]

    for light_id in required_ids:
        if light_id not in selected_lights:
            raise ValueError(
                f"Missing streetlight ID: {light_id}"
            )

    return selected_lights
