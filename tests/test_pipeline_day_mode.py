
import cv2

from detection.streetlight_pipeline import (
    StreetlightPipeline
)


VIDEO_PATH = "input_videos/low_traffic.mp4"

EXPECTED_IDS = {
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
}

checks = {}

print("\n" + "=" * 70)
print("TEST: DAYTIME PIPELINE PROTECTION")
print("=" * 70)

pipeline = StreetlightPipeline(
    video_path=VIDEO_PATH,
    is_day=True
)

initialization = pipeline.initialize()

checks["Pipeline initialized"] = (
    initialization["initialized"]
)

checks["Automatic calibration successful"] = (
    initialization["successful_scenes"] == 1
    and initialization["failed_scenes"] == 0
)

cap = cv2.VideoCapture(VIDEO_PATH)

if not cap.isOpened():
    raise RuntimeError("Unable to open video.")

frame_number = 0

positions_correct = True
day_mode_correct = True
monitoring_disabled = True
baseline_disabled = True
no_brightness_readings = True
no_monitoring_results = True
original_frames_unchanged = True

try:

    while True:

        ret, frame = cap.read()

        if not ret:
            break

        original_copy = frame.copy()

        result = pipeline.process_frame(
            original_frame=frame,
            frame_number=frame_number
        )

        if set(result["light_positions"]) != EXPECTED_IDS:
            positions_correct = False

        if not result["is_day"]:
            day_mode_correct = False

        if result["monitoring_status"] != (
            "DAY MODE - VISUAL FAULT MONITORING DISABLED"
        ):
            monitoring_disabled = False

        if result["baseline_ready"]:
            baseline_disabled = False

        if result["brightness_readings"]:
            no_brightness_readings = False

        if result["monitoring_result"] is not None:
            no_monitoring_results = False

        if not (frame == original_copy).all():
            original_frames_unchanged = False

        if frame_number % 48 == 0:

            print(f"\nFrame: {frame_number}")

            print(
                "Streetlights identified:",
                len(result["light_positions"])
            )

            print(
                "Monitoring status:",
                result["monitoring_status"]
            )

            print(
                "Baseline ready:",
                result["baseline_ready"]
            )

            print(
                "Brightness readings:",
                result["brightness_readings"]
            )

        frame_number += 1

finally:

    cap.release()


checks["All six streetlight positions retained"] = (
    positions_correct
)

checks["Day mode active throughout video"] = (
    day_mode_correct
)

checks["Visual monitoring disabled"] = (
    monitoring_disabled
)

checks["Brightness baseline disabled"] = (
    baseline_disabled
)

checks["No daytime brightness measurements"] = (
    no_brightness_readings
)

checks["No visual monitoring results generated"] = (
    no_monitoring_results
)

checks["Original frames unchanged"] = (
    original_frames_unchanged
)

checks["All 240 frames processed"] = (
    frame_number == 240
)

summary = pipeline.get_summary()

checks["Pipeline summary confirms day mode"] = (
    summary["is_day"]
)

checks["Pipeline frame count correct"] = (
    summary["processed_frames"] == frame_number
)


print("\n" + "=" * 70)
print("FINAL DAYTIME PROTECTION VALIDATION")
print("=" * 70)

for name, passed in checks.items():

    print(
        f"{name}: "
        f"{'PASS' if passed else 'FAIL'}"
    )

total_checks = len(checks)
passed_checks = sum(checks.values())
failed_checks = total_checks - passed_checks

print("\nTotal validation checks:", total_checks)
print("Passed checks:", passed_checks)
print("Failed checks:", failed_checks)

print("Total processed frames:", frame_number)

print(
    "\nFINAL RESULT:",
    "PASS" if failed_checks == 0 else "FAIL"
)

print("\nDaytime pipeline test completed.")

if failed_checks:
    raise SystemExit(1)
