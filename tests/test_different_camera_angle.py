import cv2
import os

from detection.streetlight_tracking import (
    track_streetlight_candidates
)

from detection.streetlight_selection import (
    filter_streetlight_candidates,
    select_six_streetlights
)


VIDEO_PATH = "input_videos/low_traffic.mp4"

OUTPUT_PATH = (
    "output/streetlight_tests/"
    "low_traffic_automatic_selection.jpg"
)


tracking_result = track_streetlight_candidates(
    video_path=VIDEO_PATH,
    sample_interval=0.5,
    max_duration=5,
    distance_threshold=0.006,
    confidence=0.20
)


filtered_result = filter_streetlight_candidates(
    tracking_result["tracks"]
)


print("\nDIFFERENT CAMERA ANGLE TEST")
print("=" * 65)

print("Total tracks:", tracking_result["total_tracks"])
print("Accepted:", filtered_result["accepted_count"])
print("Rejected:", filtered_result["rejected_count"])


print("\nACCEPTED CANDIDATES")
print("-" * 65)

for i, candidate in enumerate(
    filtered_result["accepted"], start=1
):

    print(
        f"Candidate {i}: "
        f"X={candidate['x']:.3f}, "
        f"Y={candidate['y']:.3f}, "
        f"Confidence={candidate['average_confidence']:.3f}, "
        f"Visibility={candidate['visibility'] * 100:.1f}%"
    )


selection_result = select_six_streetlights(
    filtered_result["accepted"],
    road_center=0.5,
    min_confidence=0.60,
    edge_margin=0.05
)


print("\nAUTOMATIC SELECTION RESULT")
print("-" * 65)

print("Success:", selection_result["success"])
print("Message:", selection_result["message"])


if not selection_result["success"]:
    raise SystemExit(1)


selected_lights = selection_result["lights"]

cap = cv2.VideoCapture(VIDEO_PATH)

ret, frame = cap.read()

cap.release()


if not ret:
    print("Unable to read video.")
    raise SystemExit(1)


height, width = frame.shape[:2]


for light_id, position in selected_lights.items():

    print(
        f"{light_id}: "
        f"X={position['x']:.4f}, "
        f"Y={position['y']:.4f}"
    )

    x = int(position["x"] * width)
    y = int(position["y"] * height)

    cv2.circle(
        frame,
        (x, y),
        10,
        (0, 255, 255),
        2
    )

    cv2.circle(
        frame,
        (x, y),
        2,
        (0, 255, 255),
        -1
    )

    cv2.putText(
        frame,
        light_id,
        (x - 15, max(20, y - 18)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (0, 255, 255),
        2
    )


os.makedirs(
    "output/streetlight_tests",
    exist_ok=True
)


if cv2.imwrite(OUTPUT_PATH, frame):
    print("\nSaved:", OUTPUT_PATH)
else:
    print("\nUnable to save preview.")


print("\nDifferent camera angle test completed.")