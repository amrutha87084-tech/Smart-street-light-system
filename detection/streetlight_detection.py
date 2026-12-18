
import cv2
import numpy as np


LIGHT_IDS = [
    "SL1", "SL2", "SL3", "SL4",
    "SR1", "SR2", "SR3", "SR4"
]


def detect_candidates(frame):
    """
    Find possible stationary streetlight lamp heads
    in one frame. These are candidates, not confirmed lights.
    """

    height, width = frame.shape[:2]

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # Find bright regions
    _, mask = cv2.threshold(
        gray, 220, 255, cv2.THRESH_BINARY
    )

    # Remove small image noise
    kernel = np.ones((3, 3), np.uint8)

    mask = cv2.morphologyEx(
        mask,
        cv2.MORPH_OPEN,
        kernel
    )

    count, labels, stats, centroids = (
        cv2.connectedComponentsWithStats(mask, 8)
    )

    candidates = []

    for i in range(1, count):

        x, y, w, h, area = stats[i]

        # Filter unsuitable regions
        if area < 3 or area > 500:
            continue

        if w > width * 0.04 or h > height * 0.04:
            continue

        if w < 2 or h < 2:
            continue

        cx, cy = centroids[i]

        candidates.append({
            "x": float(cx),
            "y": float(cy),
            "area": int(area)
        })

    return candidates


def collect_persistent_candidates(
    video_path,
    sample_interval=0.5
):
    """
    Find bright candidates that remain in approximately
    the same position across multiple sampled frames.
    """

    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        raise ValueError("Unable to open video.")

    fps = cap.get(cv2.CAP_PROP_FPS)

    if fps <= 0:
        fps = 25

    frame_step = max(
        1, int(fps * sample_interval)
    )

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    observations = []

    frame_number = 0

    try:

        while True:

            ret, frame = cap.read()

            if not ret:
                break

            if frame_number % frame_step == 0:

                candidates = detect_candidates(frame)

                for candidate in candidates:

                    observations.append({
                        "x": candidate["x"] / width,
                        "y": candidate["y"] / height
                    })

            frame_number += 1

    finally:
        cap.release()

    # Cluster observations by normalized position
    clusters = []

    tolerance = 0.018

    for point in observations:

        matched = False

        for cluster in clusters:

            distance = np.sqrt(
                (point["x"] - cluster["x"]) ** 2
                +
                (point["y"] - cluster["y"]) ** 2
            )

            if distance < tolerance:

                cluster["points"].append(point)

                values = cluster["points"]

                cluster["x"] = np.mean(
                    [p["x"] for p in values]
                )

                cluster["y"] = np.mean(
                    [p["y"] for p in values]
                )

                matched = True
                break

        if not matched:

            clusters.append({
                "x": point["x"],
                "y": point["y"],
                "points": [point]
            })

    # Retain candidates seen in multiple samples
    persistent = []

    for cluster in clusters:

        if len(cluster["points"]) >= 3:

            persistent.append({
                "x": round(cluster["x"], 4),
                "y": round(cluster["y"], 4),
                "observations": len(cluster["points"])
            })

    return persistent


def identify_eight_lights(video_path):
    """
    Select four candidate lamps on each side.
    IDs are ordered from nearest to farthest.
    """

    candidates = collect_persistent_candidates(
        video_path
    )

    if not candidates:
        return {
            "success": False,
            "message": "No persistent lamp candidates found.",
            "lights": {},
            "candidates": []
        }

    # Split candidates by image midpoint
    left_candidates = [
        item for item in candidates
        if item["x"] < 0.5
    ]

    right_candidates = [
        item for item in candidates
        if item["x"] >= 0.5
    ]

    # Nearest lights are generally lower in the image
    left_candidates.sort(
        key=lambda item: item["y"],
        reverse=True
    )

    right_candidates.sort(
        key=lambda item: item["y"],
        reverse=True
    )

    # Do not silently assign IDs if fewer than four
    # candidates are found on either side.
    if (
        len(left_candidates) < 4
        or len(right_candidates) < 4
    ):
        return {
            "success": False,
            "message": (
                "Could not confidently find four "
                "persistent candidates on each side."
            ),
            "lights": {},
            "candidates": candidates
        }

    selected = {}

    for i in range(4):

        selected[f"SL{i + 1}"] = left_candidates[i]
        selected[f"SR{i + 1}"] = right_candidates[i]

    return {
        "success": True,
        "message": "Eight candidate positions identified.",
        "lights": selected,
        "candidates": candidates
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
            12,
            (0, 255, 255),
            2
        )

        cv2.putText(
            output,
            light_id,
            (x + 12, y - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 255),
            2
        )

    return output
