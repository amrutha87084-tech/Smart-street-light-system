import cv2
from pathlib import Path

from detection.streetlight_detection import detect_candidates


VIDEO_PATH = "input_videos/cctv_road.mp4"

OUTPUT_DIR = Path("output/streetlight_tests/alignment")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

cap = cv2.VideoCapture(VIDEO_PATH)

if not cap.isOpened():
    raise ValueError("Unable to open video.")


for frame_number in [0, 24, 48, 72, 96]:

    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)

    ret, frame = cap.read()

    if not ret:
        print("Unable to read frame:", frame_number)
        continue

    candidates = detect_candidates(frame, conf=0.20)

    height, width = frame.shape[:2]

    visual = frame.copy()

    print(f"\nFRAME {frame_number}")
    print("Detected candidates:", len(candidates))

    for i, candidate in enumerate(candidates, start=1):

        x = int(candidate["x"] * width)
        y = int(candidate["y"] * height)

        confidence = candidate["confidence"]

        if "box" in candidate:

            x1, y1, x2, y2 = map(
                int, candidate["box"]
            )

            cv2.rectangle(
                visual,
                (x1, y1),
                (x2, y2),
                (0, 255, 0),
                2
            )

        cv2.circle(
            visual,
            (x, y),
            5,
            (0, 0, 255),
            -1
        )

        label = f"C{i}: {confidence:.2f}"

        cv2.putText(
            visual,
            label,
            (max(0, x - 20), max(20, y - 12)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            (0, 255, 255),
            1
        )

        print(
            f"C{i}: "
            f"X={candidate['x']:.4f}, "
            f"Y={candidate['y']:.4f}, "
            f"Confidence={confidence:.3f}"
        )

    output_path = OUTPUT_DIR / (
        f"cctv_frame_{frame_number}.jpg"
    )

    if cv2.imwrite(str(output_path), visual):
        print("Saved:", output_path)
    else:
        print("Image save failed:", output_path)


cap.release()

print("\nDetection alignment test completed.")