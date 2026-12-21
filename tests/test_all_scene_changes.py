import cv2
from pathlib import Path

from detection.scene_change_detection import (
    SceneChangeDetector
)


INPUT_DIR = Path("input_videos")

OUTPUT_DIR = Path(
    "output/streetlight_tests/all_scene_changes"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

THRESHOLD = 0.05

video_files = sorted(INPUT_DIR.glob("*.mp4"))

summary = []


print("\nALL VIDEO SCENE CHANGE TEST")
print("=" * 65)


for video_path in video_files:

    print("\n" + "=" * 65)
    print("VIDEO:", video_path.name)
    print("=" * 65)

    detector = SceneChangeDetector(
        threshold=THRESHOLD,
        cooldown_frames=15
    )

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():

        print("Unable to open video.")
        continue

    fps = cap.get(cv2.CAP_PROP_FPS)

    if fps <= 0:
        fps = 25

    frame_number = 0
    scene_changes = []
    difference_scores = []

    previous_frame = None

    video_output = OUTPUT_DIR / video_path.stem

    video_output.mkdir(
        parents=True,
        exist_ok=True
    )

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

            scene_changes.append(frame_number)

            print(
                f"\nScene change at frame "
                f"{frame_number}"
            )

            print(
                f"Timestamp: "
                f"{frame_number / fps:.2f}s"
            )

            print(
                f"Difference score: {score:.4f}"
            )

            if previous_frame is not None:

                cv2.imwrite(
                    str(
                        video_output /
                        f"before_{frame_number}.jpg"
                    ),
                    previous_frame
                )

            cv2.imwrite(
                str(
                    video_output /
                    f"after_{frame_number}.jpg"
                ),
                frame
            )

        previous_frame = frame.copy()

        frame_number += 1

    cap.release()

    highest_score = max(
        difference_scores,
        key=lambda item: item[1],
        default=(0, 0.0)
    )

    print("\nTotal frames:", frame_number)

    print(
        "Scene changes detected:",
        len(scene_changes)
    )

    print(
        "Estimated scenes:",
        len(scene_changes) + 1
        if frame_number else 0
    )

    print(
        f"Highest difference score: "
        f"{highest_score[1]:.4f}"
    )

    print(
        "Highest score frame:",
        highest_score[0]
    )

    summary.append({
        "video": video_path.name,
        "frames": frame_number,
        "changes": len(scene_changes),
        "max_score": highest_score[1]
    })


print("\n" + "=" * 80)
print("FINAL ALL VIDEO SUMMARY")
print("=" * 80)

print(
    f"{'Video':35}"
    f"{'Frames':>10}"
    f"{'Changes':>10}"
    f"{'Max Score':>15}"
)

print("-" * 80)

for item in summary:

    print(
        f"{item['video']:35}"
        f"{item['frames']:>10}"
        f"{item['changes']:>10}"
        f"{item['max_score']:>15.4f}"
    )

print("-" * 80)

print("Total videos tested:", len(summary))

print(
    "Total scene changes:",
    sum(item["changes"] for item in summary)
)

print("\nAll video scene change test completed.")