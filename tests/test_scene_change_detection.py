import cv2
from pathlib import Path

from detection.scene_change_detection import (
    SceneChangeDetector
)


VIDEO_PATH = "input_videos/cctv_road.mp4"

OUTPUT_DIR = Path(
    "output/streetlight_tests/scene_changes"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


detector = SceneChangeDetector(
    threshold=0.05,
    cooldown_frames=15
)


cap = cv2.VideoCapture(VIDEO_PATH)

if not cap.isOpened():
    raise ValueError("Unable to open video.")


fps = cap.get(cv2.CAP_PROP_FPS)

if fps <= 0:
    fps = 30


frame_number = 0
scene_changes = []
difference_scores = []

previous_frame = None


print("\nSCENE CHANGE DETECTION TEST")
print("=" * 65)

print("Video:", VIDEO_PATH)
print("FPS:", fps)


while True:

    ret, frame = cap.read()

    if not ret:
        break

    result = detector.detect(
        frame,
        frame_number
    )

    score = result["difference_score"]

    difference_scores.append(
        (frame_number, score)
    )

    if result["scene_changed"]:

        timestamp = frame_number / fps

        scene_changes.append(frame_number)

        print("\nSCENE CHANGE DETECTED")
        print("-" * 65)

        print("Frame:", frame_number)

        print(
            f"Timestamp: {timestamp:.2f} seconds"
        )

        print(
            f"Difference score: {score:.4f}"
        )

        if previous_frame is not None:

            before_path = OUTPUT_DIR / (
                f"before_change_{frame_number}.jpg"
            )

            cv2.imwrite(
                str(before_path),
                previous_frame
            )

            print("Saved:", before_path)

        after_path = OUTPUT_DIR / (
            f"after_change_{frame_number}.jpg"
        )

        cv2.imwrite(
            str(after_path),
            frame
        )

        print("Saved:", after_path)

    previous_frame = frame.copy()

    frame_number += 1


cap.release()


print("\n" + "=" * 65)
print("FINAL SCENE CHANGE SUMMARY")
print("=" * 65)

print("Total frames processed:", frame_number)

print(
    "Total scene changes detected:",
    len(scene_changes)
)

print(
    "Estimated number of scenes:",
    len(scene_changes) + 1 if frame_number else 0
)


print("\nTOP 10 FRAME DIFFERENCE SCORES")
print("-" * 65)

top_scores = sorted(
    difference_scores,
    key=lambda item: item[1],
    reverse=True
)[:10]


for number, score in top_scores:

    print(
        f"Frame {number}: "
        f"Score={score:.4f}, "
        f"Time={number / fps:.2f}s"
    )


print("\nScene change detection test completed.")