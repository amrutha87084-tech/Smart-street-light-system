import cv2
from pathlib import Path

from detection.scene_calibration import calibrate_video_scenes


VIDEO_PATH = Path("input_videos/Flickering.mp4")

OUTPUT_DIR = Path(
    "output/streetlight_tests/flickering"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

EXPECTED_IDS = {
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
}


print("\nAUTOMATIC FLICKERING VIDEO CALIBRATION")
print("=" * 70)


# Automatically calibrate the video

result = calibrate_video_scenes(
    video_path=str(VIDEO_PATH),
    output_name="Flickering"
)


print("\nVideo:", result["video_name"])
print("FPS:", result["fps"])
print("Total frames:", result["total_frames"])
print("Total scenes:", result["total_scenes"])
print("Successful scenes:", result["successful_scenes"])
print("Failed scenes:", result["failed_scenes"])


# Open flickering video

cap = cv2.VideoCapture(str(VIDEO_PATH))

if not cap.isOpened():
    raise ValueError("Unable to open flickering video.")


all_passed = True

saved_previews = 0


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


        ids_correct = set(lights.keys()) == EXPECTED_IDS

        if not ids_correct:
            all_passed = False

        print(
            "\nSix streetlight IDs:",
            "PASS" if ids_correct else "FAIL"
        )


        # Preview normal, bright, dim and recovered states

        preview_frames = {
            "before_flickering": 0,
            "flickering_bright": int(result["fps"] * 3.0),
            "flickering_dim": int(result["fps"] * 3.25),
            "after_recovery": int(result["fps"] * 8.0)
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


            # Draw all six calibrated streetlights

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


            output_path = OUTPUT_DIR / f"{label}.jpg"

            saved = cv2.imwrite(
                str(output_path),
                frame
            )

            if saved:

                saved_previews += 1

                print("Preview saved:", output_path)

            else:

                print("Unable to save preview:", output_path)

                all_passed = False


finally:

    cap.release()


# Final validation

checks = {

    "Single continuous scene":
        result["total_scenes"] == 1,

    "Frame count":
        result["total_frames"] == 240,

    "Automatic calibration":
        result["successful_scenes"] == 1
        and result["failed_scenes"] == 0,

    "Six streetlight IDs":
        all_passed,

    "Four preview images":
        saved_previews == 4
}


print("\n" + "=" * 70)
print("FINAL CALIBRATION VALIDATION")
print("=" * 70)


for name, passed in checks.items():

    print(
        f"{name}: "
        f"{'PASS' if passed else 'FAIL'}"
    )


print(
    "\nFINAL RESULT:",
    "PASS" if all(checks.values()) else "FAIL"
)

print(
    "\nCalibration saved:",
    result.get("saved_path")
)

print("Preview folder:", OUTPUT_DIR)

print("\nFlickering calibration test completed.")

if not all(checks.values()):
    raise SystemExit(1)
