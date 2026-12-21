
import cv2
import json
import numpy as np

from pathlib import Path
from unittest.mock import patch

from detection.streetlight_pipeline import StreetlightPipeline


LIGHT_IDS = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]

OUTPUT_DIR = Path(
    "output/streetlight_tests/calibration_failure"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

checks = []


def check(name, condition):

    passed = bool(condition)

    checks.append({
        "check": name,
        "passed": passed
    })

    print(
        f"{name}: "
        f"{'PASS' if passed else 'FAIL'}"
    )


# ----------------------------------------
# SIMULATE UNSUCCESSFUL CALIBRATION
# ----------------------------------------

mock_calibration = {

    "video_name": "calibration_failure_test.mp4",

    "fps": 24.0,

    "total_frames": 240,

    "duration": 10.0,

    "total_scenes": 1,

    "successful_scenes": 0,

    "failed_scenes": 1,

    "scenes": [

        {

            "scene_id": 1,

            "start_frame": 0,

            "end_frame": 239,

            "total_frames": 240,

            "start_time": 0.0,

            "end_time": 10.0,

            "duration": 10.0,

            "calibration_success": False,

            "calibration_message":
                "Unable to identify six streetlights.",

            "validation_status":
                "MANUAL CALIBRATION REQUIRED",

            "lights": {}
        }
    ]
}


def run_test(
    test_name,
    communication_failures=None,
    is_day=False
):

    print("\n" + "=" * 70)

    print(test_name)

    print("=" * 70)

    pipeline = StreetlightPipeline(

        video_path="calibration_failure_test.mp4",

        is_day=is_day,

        communication_failures=communication_failures
    )

    # Replace calibration only during this test.

    with patch(

        "detection.streetlight_pipeline.calibrate_video_scenes",

        return_value=mock_calibration

    ):

        initialization = pipeline.initialize()

    all_frames_processed = True

    all_positions_empty = True

    all_measurements_empty = True

    all_baselines_disabled = True

    all_monitoring_unavailable = True

    all_frames_unchanged = True

    all_six_statuses_available = True

    no_visual_faults = True

    expected_visual_status = (

        "OFF - DAY MODE"

        if is_day

        else "MONITORING UNAVAILABLE"
    )

    correct_visual_status = True

    latest_result = None

    for frame_number in range(240):

        # Synthetic dark frame.
        # No real input video is modified.

        frame = np.zeros(

            (480, 848, 3),

            dtype=np.uint8
        )

        original = frame.copy()

        result = pipeline.process_frame(

            original_frame=frame,

            frame_number=frame_number
        )

        if result["frame_number"] != frame_number:

            all_frames_processed = False

        if result["light_positions"]:

            all_positions_empty = False

        if result["brightness_readings"]:

            all_measurements_empty = False

        if result["baseline_ready"]:

            all_baselines_disabled = False

        if (

            result["monitoring_status"]

            != "MANUAL CALIBRATION REQUIRED"

            or result["monitoring_result"] is not None

            or result["calibration_success"]

        ):

            all_monitoring_unavailable = False

        if not np.array_equal(frame, original):

            all_frames_unchanged = False

        if set(result["streetlights"]) != set(LIGHT_IDS):

            all_six_statuses_available = False

        for light in result["streetlights"].values():

            if (

                light["visual_status"]

                != expected_visual_status

            ):

                correct_visual_status = False

            if light["visual_status"] in [

                "COMPLETE LIGHT FAILURE",

                "INSUFFICIENT BRIGHTNESS",

                "FLICKERING"

            ]:

                no_visual_faults = False

        for event in result["new_events"]:

            print(

                f'Frame {event["frame_number"]} | '

                f'{event["time_seconds"]:.3f}s | '

                f'{event["light_id"]} | '

                f'{event["category"]} | '

                f'{event["event_type"]} | '

                f'{event["status"]}'
            )

        if frame_number % 48 == 0:

            print("\nFrame:", frame_number)

            print(

                "Monitoring status:",

                result["monitoring_status"]
            )

            print(

                "Identified positions:",

                len(result["light_positions"])
            )

            print(

                "Brightness readings:",

                result["brightness_readings"]
            )

            print(

                "Baseline ready:",

                result["baseline_ready"]
            )

        latest_result = result

    summary = pipeline.get_summary()

    events = pipeline.get_fault_records()

    print("\n--- FINAL VALIDATION ---")

    check(

        "Pipeline initialized despite calibration failure",

        initialization["initialized"]
    )

    check(

        "Calibration failure correctly reported",

        initialization["successful_scenes"] == 0

        and initialization["failed_scenes"] == 1
    )

    check(

        "All 240 frames processed without crashing",

        all_frames_processed

        and summary["processed_frames"] == 240
    )

    check(

        "No fabricated streetlight positions",

        all_positions_empty
    )

    check(

        "No fabricated brightness readings",

        all_measurements_empty
    )

    check(

        "Brightness baseline remains disabled",

        all_baselines_disabled
    )

    check(

        "Manual calibration requirement displayed",

        all_monitoring_unavailable
    )

    check(

        "Original frames unchanged",

        all_frames_unchanged
    )

    check(

        "All six logical streetlight statuses available",

        all_six_statuses_available
    )

    check(

        "Correct visual monitoring status",

        correct_visual_status
    )

    check(

        "No false visual faults",

        no_visual_faults
    )

    check(

        "Zero brightness measurements recorded",

        summary["total_brightness_measurements"] == 0
    )

    check(

        "Zero visual fault events",

        summary["visual_fault_events"] == 0
    )

    print("\nFinal streetlight statuses:")

    for light_id, light in (

        latest_result["streetlights"].items()

    ):

        print(

            f'{light_id}: '

            f'{light["visual_status"]} | '

            f'{light["communication_status"]} | '

            f'{light["severity"]}'
        )

    print(

        "\nHeartbeat statistics:",

        summary["heartbeat_statistics"]
    )

    print("Total events:", len(events))

    return {

        "test_name": test_name,

        "summary": summary,

        "events": events,

        "final_streetlights":
            latest_result["streetlights"]
    }


# ----------------------------------------
# TEST 1: CALIBRATION FAILURE
# ----------------------------------------

report1 = run_test(

    "TEST 1: CALIBRATION FAILURE - NIGHT MODE"
)

check(

    "All 120 heartbeats transmitted",

    report1["summary"]["heartbeat_statistics"][
        "total_sent"
    ] == 120
)

check(

    "Zero missed heartbeats",

    report1["summary"]["heartbeat_statistics"][
        "total_missed"
    ] == 0
)

check(

    "No unexpected fault events",

    len(report1["events"]) == 0
)

check(

    "All six lights remain connected",

    all(

        light["communication_status"] == "CONNECTED"

        for light in report1[
            "final_streetlights"
        ].values()
    )
)

check(

    "Unavailable monitoring is not classified as a fault",

    report1["summary"]["fault_summary"][
        "faulty_count"
    ] == 0
)


# ----------------------------------------
# TEST 2: CALIBRATION + COMMUNICATION FAILURE
# ----------------------------------------

report2 = run_test(

    "TEST 2: CALIBRATION FAILURE WITH COMMUNICATION FAILURE",

    communication_failures=[

        {

            "light_id": "SR1",

            "start_time": 2.0,

            "end_time": 7.0
        }
    ]
)

events = report2["events"]

fault_events = [

    event

    for event in events

    if (

        event["light_id"] == "SR1"

        and event["category"] == "COMMUNICATION"

        and event["event_type"] == "FAULT"

        and event["status"] == "COMMUNICATION FAILURE"
    )
]

recovery_events = [

    event

    for event in events

    if (

        event["light_id"] == "SR1"

        and event["category"] == "COMMUNICATION"

        and event["event_type"] == "RECOVERY"

        and event["status"] == "CONNECTED"
    )
]

check(

    "SR1 communication failure correctly detected",

    len(fault_events) == 1
)

check(

    "SR1 communication recovery correctly detected",

    len(recovery_events) == 1
)

check(

    "Communication failure confirmed at frame 72",

    bool(fault_events)

    and fault_events[0]["frame_number"] == 72
)

check(

    "Communication recovery confirmed at frame 180",

    bool(recovery_events)

    and recovery_events[0]["frame_number"] == 180
)

check(

    "Exactly 10 missed heartbeats",

    report2["summary"]["heartbeat_statistics"][
        "total_missed"
    ] == 10
)

check(

    "Exactly 110 transmitted heartbeats",

    report2["summary"]["heartbeat_statistics"][
        "total_sent"
    ] == 110
)

check(

    "No duplicate or unexpected events",

    len(events) == 2
)

check(

    "All six lights connected after recovery",

    all(

        light["communication_status"] == "CONNECTED"

        for light in report2[
            "final_streetlights"
        ].values()
    )
)

check(

    "No active faults after recovery",

    report2["summary"]["fault_summary"][
        "total_active_faults"
    ] == 0
)


# ----------------------------------------
# TEST 3: DAYTIME CALIBRATION FAILURE
# ----------------------------------------

report3 = run_test(

    "TEST 3: CALIBRATION FAILURE - DAY MODE",

    is_day=True
)

check(

    "Daytime mode retained",

    report3["summary"]["is_day"]
)

check(

    "All lights show OFF - DAY MODE",

    all(

        light["visual_status"] == "OFF - DAY MODE"

        for light in report3[
            "final_streetlights"
        ].values()
    )
)

check(

    "Daytime communication monitoring remains active",

    report3["summary"]["heartbeat_statistics"][
        "total_sent"
    ] == 120
)

check(

    "No daytime false fault events",

    len(report3["events"]) == 0
)


# ----------------------------------------
# FINAL TEST REPORT
# ----------------------------------------

total_checks = len(checks)

passed_checks = sum(

    item["passed"]

    for item in checks
)

failed_checks = total_checks - passed_checks

final_result = (

    "PASS"

    if failed_checks == 0

    else "FAIL"
)

print("\n" + "=" * 70)

print("FINAL CALIBRATION FAILURE PROTECTION VALIDATION")

print("=" * 70)

print("Total test scenarios: 3")

print("Total validation checks:", total_checks)

print("Passed checks:", passed_checks)

print("Failed checks:", failed_checks)

print(

    "Total processed frames:",

    sum(

        report["summary"]["processed_frames"]

        for report in [

            report1,

            report2,

            report3
        ]
    )
)

if failed_checks:

    print("\nFAILED VALIDATIONS:")

    for item in checks:

        if not item["passed"]:

            print("-", item["check"])

print("\nFINAL RESULT:", final_result)

report_path = (

    OUTPUT_DIR

    / "calibration_failure_report.json"
)

with open(

    report_path,

    "w",

    encoding="utf-8"

) as file:

    json.dump(

        {

            "total_checks": total_checks,

            "passed_checks": passed_checks,

            "failed_checks": failed_checks,

            "final_result": final_result,

            "checks": checks,

            "test_reports": [

                report1,

                report2,

                report3
            ]
        },

        file,

        indent=4
    )

print("\nReport saved:", report_path)

print("\nCalibration failure protection test completed.")

if failed_checks:

    raise SystemExit(1)
