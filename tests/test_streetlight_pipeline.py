
import cv2
import json

from pathlib import Path

from detection.streetlight_pipeline import (
    StreetlightPipeline
)


VIDEO_PATH = "input_videos/cctv_road.mp4"

OUTPUT_DIR = Path(
    "output/streetlight_tests/pipeline"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

EXPECTED_IDS = {
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
}

checks = {}

scene_records = {}

total_measurements = 0
total_processed_frames = 0

all_positions_correct = True
all_readings_correct = True
all_frames_unchanged = True


# INITIALIZE PIPELINE

print("\n" + "=" * 70)
print("TEST 1: AUTOMATIC PIPELINE INITIALIZATION")
print("=" * 70)

pipeline = StreetlightPipeline(
    video_path=VIDEO_PATH,
    is_day=False
)

initialization = pipeline.initialize()

print("Initialized:", initialization["initialized"])
print("FPS:", initialization["fps"])
print("Total frames:", initialization["total_frames"])
print("Total scenes:", initialization["total_scenes"])
print("Successful scenes:", initialization["successful_scenes"])
print("Failed scenes:", initialization["failed_scenes"])

checks["Pipeline initialized successfully"] = (
    initialization["initialized"]
)

checks["Three camera scenes identified"] = (
    initialization["total_scenes"] == 3
)

checks["All three scenes calibrated"] = (
    initialization["successful_scenes"] == 3
    and initialization["failed_scenes"] == 0
)

checks["Correct total video frames"] = (
    initialization["total_frames"] == 617
)


# PROCESS VIDEO

print("\n" + "=" * 70)
print("TEST 2: SCENE-SPECIFIC STREETLIGHT MONITORING")
print("=" * 70)

cap = cv2.VideoCapture(VIDEO_PATH)

if not cap.isOpened():
    raise RuntimeError("Unable to open CCTV video.")

frame_number = 0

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

        total_processed_frames += 1

        scene_id = result["scene_id"]

        # Verify original pixels remain unchanged

        if not (frame == original_copy).all():
            all_frames_unchanged = False

        if scene_id not in scene_records:

            scene_records[scene_id] = {
                "start_frame": frame_number,
                "end_frame": frame_number,
                "processed_frames": 0,
                "baseline_ready_frame": None,
                "scene_change_count": 0
            }

        record = scene_records[scene_id]

        record["end_frame"] = frame_number
        record["processed_frames"] += 1

        if result["scene_changed"]:

            record["scene_change_count"] += 1

            print("\n" + "-" * 60)
            print("SCENE:", scene_id)
            print("Start frame:", frame_number)
            print("Calibration:", result["calibration_success"])
            print("Status:", result["monitoring_status"])

            for light_id, position in (
                result["light_positions"].items()
            ):

                print(
                    f"{light_id}: "
                    f"X={position['x']:.4f}, "
                    f"Y={position['y']:.4f}"
                )

            preview = pipeline.draw_positions(
                frame
            )

            preview_path = (
                OUTPUT_DIR
                / f"scene_{scene_id}_start.jpg"
            )

            cv2.imwrite(
                str(preview_path),
                preview
            )

        # Validate six light positions

        if set(result["light_positions"]) != EXPECTED_IDS:
            all_positions_correct = False

        # Validate brightness readings

        readings = result["brightness_readings"]

        if set(readings) != EXPECTED_IDS:
            all_readings_correct = False

        for value in readings.values():

            if not 0 <= value <= 255:
                all_readings_correct = False

        total_measurements += len(readings)

        # Record baseline initialization

        if (
            result["baseline_ready"]
            and record["baseline_ready_frame"] is None
        ):

            record["baseline_ready_frame"] = (
                frame_number
            )

            print(
                "Baseline ready at frame:",
                frame_number
            )

            print("Brightness readings:")

            for light_id, value in readings.items():

                print(
                    f"  {light_id}: {value}"
                )

            preview = pipeline.draw_positions(
                frame
            )

            preview_path = (
                OUTPUT_DIR
                / f"scene_{scene_id}_baseline.jpg"
            )

            cv2.imwrite(
                str(preview_path),
                preview
            )

        frame_number += 1

finally:

    cap.release()


# SCENE VALIDATION

print("\n" + "=" * 70)
print("TEST 3: CAMERA SCENE TRANSITION VALIDATION")
print("=" * 70)

for scene_id, record in scene_records.items():

    print(f"\nScene {scene_id}")

    for name, value in record.items():

        print(f"  {name}: {value}")


expected_scenes = {
    1: (0, 29, 30),
    2: (30, 316, 287),
    3: (317, 616, 300)
}

scene_boundaries_correct = (
    set(scene_records) == set(expected_scenes)
)

for scene_id, expected in expected_scenes.items():

    record = scene_records.get(scene_id)

    if record is None:

        scene_boundaries_correct = False
        continue

    actual = (
        record["start_frame"],
        record["end_frame"],
        record["processed_frames"]
    )

    if actual != expected:
        scene_boundaries_correct = False


checks["All 617 frames processed"] = (
    total_processed_frames == 617
)

checks["Correct scene boundaries"] = (
    scene_boundaries_correct
)

checks["All six light positions available"] = (
    all_positions_correct
)

checks["All brightness readings valid"] = (
    all_readings_correct
)

checks["Original video frames unchanged"] = (
    all_frames_unchanged
)

checks["Total brightness measurements correct"] = (
    total_measurements == 617 * 6
)

checks["Baseline established in every scene"] = (
    len(scene_records) == 3
    and all(
        record["baseline_ready_frame"] is not None
        for record in scene_records.values()
    )
)

checks["Baseline resets correctly after scene changes"] = (
    len(scene_records) == 3
    and all(
        record["baseline_ready_frame"]
        == record["start_frame"] + 14
        for record in scene_records.values()
    )
)

checks["Each scene activated exactly once"] = (
    len(scene_records) == 3
    and all(
        record["scene_change_count"] == 1
        for record in scene_records.values()
    )
)


# PIPELINE SUMMARY

print("\n" + "=" * 70)
print("TEST 4: PIPELINE SUMMARY")
print("=" * 70)

summary = pipeline.get_summary()

for name, value in summary.items():

    print(f"{name}: {value}")

checks["Pipeline summary frame count correct"] = (
    summary["processed_frames"] == 617
)

checks["Pipeline summary scene activations correct"] = (
    summary["scene_switches"] == 3
)

checks["Final active scene is scene 3"] = (
    summary["current_scene_id"] == 3
)


# FINAL VALIDATION

print("\n" + "=" * 70)
print("FINAL STREETLIGHT PIPELINE VALIDATION")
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

print("Total processed frames:", total_processed_frames)
print("Total brightness measurements:", total_measurements)

print(
    "\nFINAL RESULT:",
    "PASS" if failed_checks == 0 else "FAIL"
)


# SAVE TEST REPORT

report = {
    "video": VIDEO_PATH,
    "pipeline_summary": summary,
    "scene_records": scene_records,
    "total_measurements": total_measurements,
    "checks": checks,
    "total_checks": total_checks,
    "passed_checks": passed_checks,
    "failed_checks": failed_checks,
    "final_result": (
        "PASS" if failed_checks == 0 else "FAIL"
    )
}

report_path = (
    OUTPUT_DIR
    / "streetlight_pipeline_report.json"
)

with open(
    report_path,
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        report,
        file,
        indent=4
    )

print("\nReport saved:", report_path)
print("Preview folder:", OUTPUT_DIR)

print("\nStreetlight pipeline test completed.")

if failed_checks:
    raise SystemExit(1)
