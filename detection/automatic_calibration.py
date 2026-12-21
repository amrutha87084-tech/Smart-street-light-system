import cv2
import json
import os

from detection.streetlight_detection import detect_candidates


LIGHT_IDS = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]


def group_streetlights(candidates):

    if len(candidates) < 6:
        return None

    # Sort detections from left to right
    candidates = sorted(
        candidates,
        key=lambda item: item["x"]
    )

    # Divide detections into two groups
    middle = len(candidates) // 2

    left = candidates[:middle]
    right = candidates[middle:]

    # Sort each side by vertical position
    left.sort(key=lambda item: item["y"])
    right.sort(key=lambda item: item["y"])

    if len(left) < 3 or len(right) < 3:
        return None

    selected = {}

    for i in range(3):
        selected[f"SL{i + 1}"] = left[i]
        selected[f"SR{i + 1}"] = right[i]

    return selected


def automatic_calibration(video_path, output_name):

    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        raise ValueError("Unable to open video.")

    ret, frame = cap.read()
    cap.release()

    if not ret:
        raise ValueError("Unable to read video frame.")

    candidates = detect_candidates(
        frame,
        conf=0.20
    )

    selected = group_streetlights(candidates)

    if selected is None:

        return {
            "success": False,
            "message": "Automatic selection failed. Manual calibration required."
        }

    calibration = {}

    for light_id, position in selected.items():

        calibration[light_id] = {
            "x": position["x"],
            "y": position["y"]
        }

    os.makedirs(
        "data/streetlight_calibrations",
        exist_ok=True
    )

    output_path = os.path.join(
        "data/streetlight_calibrations",
        output_name + ".json"
    )

    with open(output_path, "w") as file:
        json.dump(calibration, file, indent=4)

    return {
        "success": True,
        "message": "Automatic calibration completed.",
        "lights": calibration,
        "file": output_path,
        "candidate_count": len(candidates)
    }