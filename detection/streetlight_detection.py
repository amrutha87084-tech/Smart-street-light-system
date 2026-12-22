
import cv2
from ultralytics import YOLO

# Six monitored streetlights
LIGHT_IDS = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]

MODEL_PATH = "models/streetlight_best.pt"

# Load custom-trained model
model = YOLO(MODEL_PATH)


def detect_candidates(frame, conf=0.40):
    """
    Detect all streetlight lamp heads using custom YOLO.
    """

    height, width = frame.shape[:2]

    results = model.predict(
        source=frame,
        imgsz=640,
        conf=conf,
        iou=0.50,
        verbose=False
    )

    candidates = []

    for result in results:

        if result.boxes is None:
            continue

        for box in result.boxes:

            x1, y1, x2, y2 = map(
                float, box.xyxy[0].tolist()
            )

            candidates.append({
                "x": ((x1 + x2) / 2) / width,
                "y": ((y1 + y2) / 2) / height,
                "confidence": float(box.conf[0]),
                "box": (x1, y1, x2, y2)
            })

    return candidates


def identify_eight_lights_from_frame(frame):
    """
    Select three nearest streetlights on each side.
    """

    candidates = detect_candidates(frame)

    left = [
        item for item in candidates
        if item["x"] < 0.5
    ]

    right = [
        item for item in candidates
        if item["x"] >= 0.5
    ]

    # Bottom-most detections first
    left.sort(key=lambda item: item["y"])
    right.sort(key=lambda item: item["y"])

    if len(left) < 3 or len(right) < 3:

        return {
            "success": False,
            "message": "Fewer than three detections on one side.",
            "lights": {},
            "candidates": candidates
        }

    selected = {}

    for i in range(3):

        selected[f"SL{i + 1}"] = left[i]
        selected[f"SR{i + 1}"] = right[i]

    return {
        "success": True,
        "message": "Six streetlights selected successfully.",
        "lights": selected,
        "candidates": candidates
    }


# Keep the existing function name for compatibility
def identify_eight_lights(video_path, sample_interval=1.0):

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        cap.release()
        raise ValueError("Unable to open video.")

    fps = cap.get(cv2.CAP_PROP_FPS)

    if fps <= 0:
        fps = 25

    frame_step = max(
        1, int(fps * sample_interval)
    )

    observations = {
        light_id: [] for light_id in LIGHT_IDS
    }

    frame_number = 0

    try:

        while True:

            ret, frame = cap.read()

            if not ret:
                break

            if frame_number % frame_step == 0:

                result = identify_eight_lights_from_frame(
                    frame
                )

                if result["success"]:

                    for light_id, position in result["lights"].items():

                        observations[light_id].append(position)

            frame_number += 1

    finally:
        cap.release()

    selected = {}

    for light_id, positions in observations.items():

        if not positions:
            continue

        selected[light_id] = {
            "x": sum(p["x"] for p in positions) / len(positions),
            "y": sum(p["y"] for p in positions) / len(positions),
            "observations": len(positions)
        }

    if len(selected) != 6:

        # Import here because scene calibration uses this module for candidate detection.
        from detection.scene_calibration import calibrate_video_scenes

        calibration = calibrate_video_scenes(str(video_path))
        if calibration["total_scenes"] == calibration["successful_scenes"] == 1:
            lights = calibration["scenes"][0]["lights"]
            return {
                "success": True,
                "message": "Six streetlights identified by scene calibration.",
                "lights": {
                    light_id: {key: light[key] for key in ("x", "y", "observations")}
                    for light_id, light in lights.items()
                },
                "candidates": []
            }

        return {
            "success": False,
            "message": "Unable to identify all six lights.",
            "lights": selected,
            "candidates": []
        }

    return {
        "success": True,
        "message": "Six streetlights identified.",
        "lights": selected,
        "candidates": []
    }


def draw_light_positions(frame, light_positions):

    height, width = frame.shape[:2]

    output = frame.copy()

    for light_id, position in light_positions.items():

        x = int(position["x"] * width)
        y = int(position["y"] * height)

        cv2.circle(
            output,
            (x, y),
            8,
            (0, 255, 255),
            2
        )

        cv2.putText(
            output,
            light_id,
            (x + 10, y - 8),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 255, 255),
            2
        )

    return output
