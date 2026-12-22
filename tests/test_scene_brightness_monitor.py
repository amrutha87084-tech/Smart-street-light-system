import cv2
import json

from pathlib import Path

from detection.streetlight_monitor import (
    StreetlightMonitor
)

from detection.scene_calibration import (
    get_scene_for_frame
)


VIDEO_PATH = "input_videos/cctv_road.mp4"

CALIBRATION_PATH = (
    "data/streetlight_calibrations/scenes/cctv_road.json"
)

OUTPUT_DIR = Path(
    "output/streetlight_tests/scene_monitoring"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


with open(
    CALIBRATION_PATH,
    "r",
    encoding="utf-8"
) as file:

    calibration = json.load(file)


first_scene = calibration["scenes"][0]

monitor = StreetlightMonitor(
    first_scene["lights"]
)

cap = cv2.VideoCapture(VIDEO_PATH)

if not cap.isOpened():

    raise ValueError("Unable to open video.")


frame_number = 0

scene_switches = 0

reset_checks = []

scene_frame_counts = {}

saved_previews = 0


print("\nSCENE-SPECIFIC BRIGHTNESS MONITORING")
print("=" * 70)


try:

    while True:

        ret, frame = cap.read()

        if not ret:

            break

        scene = get_scene_for_frame(
            calibration,
            frame_number
        )

        if scene is None:

            raise ValueError(
                f"No calibration for frame {frame_number}"
            )

        changed = monitor.switch_scene(scene)

        if changed:

            scene_switches += 1

            print("\n" + "=" * 70)
            print("NEW SCENE:", scene["scene_id"])
            print("Frame:", frame_number)
            print("=" * 70)

            history_reset = all(
                len(history) == 0
                for history in
                monitor.brightness_history.values()
            )

            baseline_reset = all(
                value is None
                for value in
                monitor.baseline_brightness.values()
            )

            previous_reset = all(
                value is None
                for value in
                monitor.previous_brightness.values()
            )

            counter_reset = (
                monitor.monitored_frames == 0
            )

            reset_passed = (
                history_reset
                and baseline_reset
                and previous_reset
                and counter_reset
            )

            reset_checks.append(reset_passed)

            print(
                "History reset:",
                "PASS" if history_reset else "FAIL"
            )

            print(
                "Baseline reset:",
                "PASS" if baseline_reset else "FAIL"
            )

            print(
                "Previous brightness reset:",
                "PASS" if previous_reset else "FAIL"
            )

            print(
                "Frame counter reset:",
                "PASS" if counter_reset else "FAIL"
            )

        result = monitor.process_frame(frame)

        scene_id = result["scene_id"]

        scene_frame_counts[scene_id] = (
            scene_frame_counts.get(scene_id, 0) + 1
        )

        if changed:

            visual = monitor.draw_monitoring_positions(
                frame
            )

            output_path = OUTPUT_DIR / (
                f"scene_{scene_id}_monitoring.jpg"
            )

            if cv2.imwrite(
                str(output_path),
                visual
            ):

                saved_previews += 1

                print("Preview saved:", output_path)

        if changed or frame_number % 30 == 0:

            print("\nFRAME:", frame_number)

            print("Scene:", scene_id)

            print(
                "Monitored frames:",
                result["monitored_frames"]
            )

            for light_id, brightness in (
                result["brightness_readings"].items()
            ):

                history_length = (
                    result["history_lengths"][light_id]
                )

                print(
                    f"{light_id}: "
                    f"Brightness={brightness:.2f}, "
                    f"History={history_length}"
                )

        frame_number += 1

finally:

    cap.release()


print("\n" + "=" * 70)
print("FINAL MONITORING SUMMARY")
print("=" * 70)

print("Total processed frames:", frame_number)

print("Total initialized scenes:", scene_switches)

print(
    "Camera transitions:",
    max(0, scene_switches - 1)
)

print(
    "Successful reset checks:",
    sum(reset_checks),
    "/",
    len(reset_checks)
)

print("Saved monitoring previews:", saved_previews)


frame_counts_ok = True
print("\nSCENE FRAME VALIDATION")
print("-" * 70)

for scene in calibration["scenes"]:

    scene_id = scene["scene_id"]

    expected = scene["total_frames"]

    actual = scene_frame_counts.get(
        scene_id,
        0
    )

    frame_counts_ok &= actual == expected
    status = (
        "PASS"
        if actual == expected
        else "FAIL"
    )

    print(
        f"Scene {scene_id}: "
        f"Processed={actual}, "
        f"Expected={expected}, "
        f"{status}"
    )


print("\nScene brightness monitoring test completed.")

if not (frame_counts_ok and len(reset_checks) == len(calibration["scenes"]) and all(reset_checks)):
    raise SystemExit(1)
