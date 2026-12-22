import cv2
from pathlib import Path

from detection.scene_calibration import calibrate_video_scenes


VIDEO_PATH = Path(
    "input_videos/Insufficient_brightness.mp4"
)

OUTPUT_DIR = Path(
    "output/streetlight_tests/insufficient_brightness"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


print("\nAUTOMATIC INSUFFICIENT BRIGHTNESS CALIBRATION")
print("=" * 70)


# Automatically calibrate the video

result = calibrate_video_scenes(
    video_path=str(VIDEO_PATH),
    output_name="Insufficient_brightness"
)


print("\nVideo:", result["video_name"])
print("FPS:", result["fps"])
print("Total frames:", result["total_frames"])
print("Total scenes:", result["total_scenes"])
print("Successful scenes:", result["successful_scenes"])
print("Failed scenes:", result["failed_scenes"])


cap = cv2.VideoCapture(str(VIDEO_PATH))

if not cap.isOpened():
    raise ValueError("Unable to open test video.")


expected_ids = {
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
}

all_passed = True


try:

    for scene in result["scenes"]:

        print("\n" + "-" * 70)
        print("SCENE:", scene["scene_id"])
        print("Start frame:", scene["start_frame"])
        print("End frame:", scene["end_frame"])
        print("Sampled frames:", scene["sampled_frames"])
        print("Total tracks:", scene["total_tracks"])
        print("Accepted candidates:", scene["accepted_candidates"])

        if not scene["calibration_success"]:

            print("Calibration: FAIL")
            print(scene["calibration_message"])

            all_passed = False
            continue

        lights = scene["lights"]

        print("\nDETECTED STREETLIGHTS")

        for light_id in sorted(lights):

            light = lights[light_id]

            print(
                f"{light_id}: "
                f"X={light['x']:.4f}, "
                f"Y={light['y']:.4f}, "
                f"Confidence={light['confidence']:.3f}, "
                f"Visibility={light['visibility']:.2%}"
            )

        ids_correct = set(lights.keys()) == expected_ids

        if not ids_correct:
            all_passed = False

        print(
            "\nSix streetlight IDs:",
            "PASS" if ids_correct else "FAIL"
        )


        # Generate visual calibration previews

        preview_frames = {
            "before_dimming": 0,
            "during_dimming": int(result["fps"] * 4),
            "after_recovery": int(result["fps"] * 8)
        }

        for label, frame_number in preview_frames.items():

            if not (
                scene["start_frame"]
                <= frame_number
                <= scene["end_frame"]
            ):
                continue

            cap.set(
                cv2.CAP_PROP_POS_FRAMES,
                frame_number
            )

            ret, frame = cap.read()

            if not ret:

                print("Unable to read frame:", frame_number)
                all_passed = False
                continue

            height, width = frame.shape[:2]

            for light_id, light in lights.items():

                x = int(light["x"] * width)
                y = int(light["y"] * height)

                color = (
                    (0, 255, 255)
                    if light_id.startswith("SL")
                    else (0, 255, 0)
                )

                cv2.circle(
                    frame,
                    (x, y),
                    10,
                    color,
                    2
                )

                cv2.putText(
                    frame,
                    light_id,
                    (x + 12, max(15, y - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    color,
                    2
                )

            output_path = (
                OUTPUT_DIR / f"{label}.jpg"
            )

            saved = cv2.imwrite(
                str(output_path),
                frame
            )

            if saved:
                print("Preview saved:", output_path)
            else:
                print("Unable to save preview:", output_path)
                all_passed = False

finally:

    cap.release()


# Final validation

scene_count_correct = result["total_scenes"] == 1

frame_count_correct = result["total_frames"] == 240

calibration_correct = (
    result["successful_scenes"] == 1
    and result["failed_scenes"] == 0
)

final_pass = (
    all_passed
    and scene_count_correct
    and frame_count_correct
    and calibration_correct
)


print("\n" + "=" * 70)
print("FINAL CALIBRATION VALIDATION")
print("=" * 70)

print(
    "Single continuous scene:",
    "PASS" if scene_count_correct else "FAIL"
)

print(
    "Frame count:",
    "PASS" if frame_count_correct else "FAIL"
)

print(
    "Automatic calibration:",
    "PASS" if calibration_correct else "FAIL"
)

print(
    "Streetlight IDs and previews:",
    "PASS" if all_passed else "FAIL"
)

print(
    "\nFINAL RESULT:",
    "PASS" if final_pass else "FAIL"
)

print(
    "\nCalibration saved:",
    result.get("saved_path")
)

print("Preview folder:", OUTPUT_DIR)

if not final_pass:
    raise SystemExit(1)
