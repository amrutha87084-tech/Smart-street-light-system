import cv2
import os

from detection.streetlight_tracking import (
    track_streetlight_candidates
)

from detection.streetlight_selection import (
    filter_streetlight_candidates,
    select_six_streetlights
)


VIDEO_PATH = "input_videos/Complete_light_failure.mp4"

OUTPUT_DIR = "output/streetlight_tests"

os.makedirs(OUTPUT_DIR, exist_ok=True)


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


selection_result = select_six_streetlights(
    filtered_result["accepted"],
    road_center=0.5,
    min_confidence=0.60,
    edge_margin=0.05
)


if not selection_result["success"]:

    print(selection_result["message"])
    raise SystemExit(1)


selected_lights = selection_result["lights"]


def draw_selected_lights(frame, lights):

    output = frame.copy()

    height, width = frame.shape[:2]

    for light_id, position in lights.items():

        x = int(position["x"] * width)
        y = int(position["y"] * height)

        color = (0, 255, 255)

        cv2.circle(
            output,
            (x, y),
            10,
            color,
            2
        )

        cv2.circle(
            output,
            (x, y),
            2,
            color,
            -1
        )

        cv2.putText(
            output,
            light_id,
            (x - 15, max(20, y - 18)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2
        )

    return output


cap = cv2.VideoCapture(VIDEO_PATH)

if not cap.isOpened():

    print("Unable to open video.")
    raise SystemExit(1)


test_frames = {
    0: "before_light_failure.jpg",
    96: "after_light_failure.jpg"
}


for frame_number, filename in test_frames.items():

    cap.set(
        cv2.CAP_PROP_POS_FRAMES,
        frame_number
    )

    ret, frame = cap.read()

    if not ret:

        print("Unable to read frame:", frame_number)
        continue

    visual = draw_selected_lights(
        frame,
        selected_lights
    )

    output_path = os.path.join(
        OUTPUT_DIR,
        filename
    )

    if cv2.imwrite(output_path, visual):
        print("Saved:", output_path)
    else:
        print("Unable to save:", output_path)


cap.release()

print("\nVisual validation test completed.")