
import cv2
import json

from pathlib import Path

from detection.streetlight_pipeline import (
    StreetlightPipeline
)


LIGHT_IDS = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]

VIDEO_DIR = Path("input_videos")

OUTPUT_DIR = Path(
    "output/streetlight_tests/integrated_pipeline"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

checks = []
reports = []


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


def run_video(
    test_name,
    video_name,
    communication_failures=None,
    is_day=False
):

    print("\n" + "=" * 70)

    print(test_name)

    print("=" * 70)

    video_path = VIDEO_DIR / video_name

    if not video_path.exists():

        raise FileNotFoundError(
            f"Video not found: {video_path}"
        )

    pipeline = StreetlightPipeline(

        video_path=str(video_path),

        is_day=is_day,

        communication_failures=communication_failures
    )

    initialization = pipeline.initialize()

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():

        raise RuntimeError(
            f"Unable to open {video_path}"
        )

    frame_number = 0

    latest_result = None

    all_frames_valid = True

    original_frames_unchanged = True

    daytime_protection = True

    dual_fault_frames = {

        light_id: 0

        for light_id in LIGHT_IDS
    }

    detected_faults = set()

    try:

        while True:

            success, frame = cap.read()

            if not success:

                break

            original = frame.copy()

            result = pipeline.process_frame(

                original_frame=frame,

                frame_number=frame_number
            )

            if not (frame == original).all():

                original_frames_unchanged = False

            if set(result["streetlights"]) != set(LIGHT_IDS):

                all_frames_valid = False

            if is_day:

                if (

                    result["baseline_ready"]

                    or result["brightness_readings"]

                    or result["monitoring_result"] is not None

                ):

                    daytime_protection = False

            for light_id, light in (
                result["streetlights"].items()
            ):

                for fault in light["active_faults"]:

                    detected_faults.add(
                        (light_id, fault)
                    )

                if (

                    light["visual_status"] == "FLICKERING"

                    and light["communication_status"]
                    == "COMMUNICATION FAILURE"

                ):

                    dual_fault_frames[light_id] += 1

            for event in result["new_events"]:

                print(

                    f'Frame {event["frame_number"]} | '

                    f'{event["time_seconds"]:.3f}s | '

                    f'{event["light_id"]} | '

                    f'{event["category"]} | '

                    f'{event["event_type"]} | '

                    f'{event["status"]}'
                )

            latest_result = result

            frame_number += 1

    finally:

        cap.release()

    summary = pipeline.get_summary()

    events = pipeline.get_fault_records()

    print("\n--- FINAL SUMMARY ---")

    print("Processed frames:", frame_number)

    print(
        "Brightness measurements:",
        summary["total_brightness_measurements"]
    )

    print(
        "Heartbeat statistics:",
        summary["heartbeat_statistics"]
    )

    print("Total events:", len(events))

    print(
        "Detected faults:",
        sorted(detected_faults)
    )

    print("Dual fault frames:", dual_fault_frames)

    if latest_result is not None:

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

    check(

        "Pipeline initialized",

        initialization["initialized"]
    )

    check(

        "All scenes calibrated",

        initialization["failed_scenes"] == 0
    )

    check(

        "All video frames processed",

        frame_number > 0

        and frame_number == initialization["total_frames"]
    )

    check(

        "All six streetlights monitored",

        all_frames_valid
    )

    check(

        "Original frames unchanged",

        original_frames_unchanged
    )

    check(

        "Unique sequential event IDs",

        [event["event_id"] for event in events]

        == list(range(1, len(events) + 1))
    )

    check(

        "Summary event count correct",

        summary["total_fault_events"] == len(events)
    )

    report = {

        "test_name": test_name,

        "video_name": video_name,

        "is_day": is_day,

        "processed_frames": frame_number,

        "summary": summary,

        "events": events,

        "detected_faults": sorted(detected_faults),

        "dual_fault_frames": dual_fault_frames,

        "daytime_protection": daytime_protection,

        "final_streetlights": (

            latest_result["streetlights"]

            if latest_result is not None

            else {}
        )
    }

    reports.append(report)

    return report


def find_events(
    report,
    light_id,
    event_type,
    status,
    category
):

    return [

        event

        for event in report["events"]

        if (

            event["light_id"] == light_id

            and event["event_type"] == event_type

            and event["status"] == status

            and event["category"] == category
        )
    ]


def verify_fault(
    report,
    light_id,
    fault,
    category,
    recovery_expected=False
):

    fault_events = find_events(

        report,

        light_id,

        "FAULT",

        fault,

        category
    )

    check(

        f"{light_id} correct fault confirmed",

        len(fault_events) == 1
    )

    recovery_status = (

        "CONNECTED"

        if category == "COMMUNICATION"

        else "NORMAL"
    )

    recovery_events = find_events(

        report,

        light_id,

        "RECOVERY",

        recovery_status,

        category
    )

    if recovery_expected:

        check(

            f"{light_id} recovery confirmed",

            len(recovery_events) == 1
        )

        check(

            "Recovery occurs after fault",

            bool(fault_events)

            and bool(recovery_events)

            and recovery_events[0]["frame_number"]

            > fault_events[0]["frame_number"]
        )

    else:

        check(

            "No unexpected recovery",

            len(recovery_events) == 0
        )

    final_light = report[
        "final_streetlights"
    ].get(light_id, {})

    status_key = (

        "communication_status"

        if category == "COMMUNICATION"

        else "visual_status"
    )

    expected_status = (

        recovery_status

        if recovery_expected

        else fault
    )

    check(

        "Correct final streetlight status",

        final_light.get(status_key) == expected_status
    )


def verify_expected_faults(
    report,
    expected_faults
):

    actual_faults = {

        tuple(fault)

        for fault in report["detected_faults"]
    }

    check(

        "Only expected streetlights and faults detected",

        actual_faults == set(expected_faults)
    )


# ==================================================
# TEST 1: COMPLETE LIGHT FAILURE
# ==================================================

report = run_video(

    "TEST 1: COMPLETE LIGHT FAILURE",

    "Complete_light_failure.mp4"
)

verify_fault(

    report,

    "SL1",

    "COMPLETE LIGHT FAILURE",

    "VISUAL",

    recovery_expected=False
)

verify_expected_faults(

    report,

    {

        ("SL1", "COMPLETE LIGHT FAILURE")
    }
)

check(

    "No duplicate or unexpected events",

    len(report["events"]) == 1
)


# ==================================================
# TEST 2: INSUFFICIENT BRIGHTNESS
# ==================================================

report = run_video(

    "TEST 2: INSUFFICIENT BRIGHTNESS",

    "Insufficient_brightness.mp4"
)

verify_fault(

    report,

    "SR2",

    "INSUFFICIENT BRIGHTNESS",

    "VISUAL",

    recovery_expected=True
)

verify_expected_faults(

    report,

    {

        ("SR2", "INSUFFICIENT BRIGHTNESS")
    }
)

check(

    "Exactly one fault and one recovery",

    len(report["events"]) == 2
)


# ==================================================
# TEST 3: FLICKERING
# ==================================================

report = run_video(

    "TEST 3: FLICKERING",

    "Flickering.mp4"
)

verify_fault(

    report,

    "SL2",

    "FLICKERING",

    "VISUAL",

    recovery_expected=True
)

verify_expected_faults(

    report,

    {

        ("SL2", "FLICKERING")
    }
)

flickering_events = find_events(

    report,

    "SL2",

    "FAULT",

    "FLICKERING",

    "VISUAL"
)

frequency = (

    flickering_events[0]["details"].get(
        "flickering_frequency_hz"
    )

    if flickering_events

    else None
)

print("Detected frequency:", frequency, "Hz")

check(

    "Flickering frequency approximately 2 Hz",

    frequency is not None

    and abs(frequency - 2.0) <= 0.2
)

check(

    "Exactly one fault and one recovery",

    len(report["events"]) == 2
)


# ==================================================
# TEST 4: COMMUNICATION FAILURE
# ==================================================

report = run_video(

    "TEST 4: COMMUNICATION FAILURE",

    "low_traffic.mp4",

    communication_failures=[

        {

            "light_id": "SR1",

            "start_time": 2.0,

            "end_time": 7.0
        }
    ]
)

verify_fault(

    report,

    "SR1",

    "COMMUNICATION FAILURE",

    "COMMUNICATION",

    recovery_expected=True
)

verify_expected_faults(

    report,

    {

        ("SR1", "COMMUNICATION FAILURE")
    }
)

check(

    "Exactly 10 missed heartbeats",

    report["summary"]["heartbeat_statistics"][
        "total_missed"
    ] == 10
)

check(

    "Exactly one fault and one recovery",

    len(report["events"]) == 2
)


# ==================================================
# TEST 5: SIMULTANEOUS FAULTS
# ==================================================

report = run_video(

    "TEST 5: SIMULTANEOUS VISUAL AND COMMUNICATION FAULTS",

    "Flickering.mp4",

    communication_failures=[

        {

            "light_id": "SL2",

            "start_time": 2.0,

            "end_time": 5.0
        },

        {

            "light_id": "SR1",

            "start_time": 3.0,

            "end_time": 7.0
        }
    ]
)

verify_fault(

    report,

    "SL2",

    "FLICKERING",

    "VISUAL",

    recovery_expected=True
)

verify_fault(

    report,

    "SL2",

    "COMMUNICATION FAILURE",

    "COMMUNICATION",

    recovery_expected=True
)

verify_fault(

    report,

    "SR1",

    "COMMUNICATION FAILURE",

    "COMMUNICATION",

    recovery_expected=True
)

verify_expected_faults(

    report,

    {

        ("SL2", "FLICKERING"),

        ("SL2", "COMMUNICATION FAILURE"),

        ("SR1", "COMMUNICATION FAILURE")
    }
)

check(

    "SL2 simultaneous visual and communication faults",

    report["dual_fault_frames"]["SL2"] > 0
)

check(

    "Exactly six combined events",

    len(report["events"]) == 6
)

check(

    "Exactly 14 missed heartbeats",

    report["summary"]["heartbeat_statistics"][
        "total_missed"
    ] == 14
)

check(

    "All six streetlights healthy after recovery",

    report["summary"]["fault_summary"].get(
        "healthy_count"
    ) == 6
)


# ==================================================
# TEST 6: NORMAL VIDEO FALSE FAULT PREVENTION
# ==================================================

for video_name in [

    "empty_road.mp4",

    "low_traffic.mp4",

    "high_to_medium_traffic.mp4",

    "cctv_road.mp4"
]:

    report = run_video(

        f"TEST 6: NORMAL VIDEO - {video_name}",

        video_name
    )

    verify_expected_faults(report, set())

    check(

        "No false fault events",

        len(report["events"]) == 0
    )

    check(

        "No missed heartbeats",

        report["summary"]["heartbeat_statistics"][
            "total_missed"
        ] == 0
    )

    check(

        "All six streetlights healthy at end",

        report["summary"]["fault_summary"].get(
            "healthy_count"
        ) == 6
    )


# ==================================================
# TEST 7: DAYTIME COMMUNICATION MONITORING
# ==================================================

report = run_video(

    "TEST 7: DAYTIME COMMUNICATION MONITORING",

    "Complete_light_failure.mp4",

    is_day=True,

    communication_failures=[

        {

            "light_id": "SR1",

            "start_time": 2.0,

            "end_time": 7.0
        }
    ]
)

verify_fault(

    report,

    "SR1",

    "COMMUNICATION FAILURE",

    "COMMUNICATION",

    recovery_expected=True
)

verify_expected_faults(

    report,

    {

        ("SR1", "COMMUNICATION FAILURE")
    }
)

check(

    "Daytime visual monitoring disabled throughout",

    report["daytime_protection"]
)

check(

    "Zero daytime brightness measurements",

    report["summary"][
        "total_brightness_measurements"
    ] == 0
)

check(

    "Zero daytime visual fault events",

    report["summary"]["visual_fault_events"] == 0
)

check(

    "Exactly 10 daytime missed heartbeats",

    report["summary"]["heartbeat_statistics"][
        "total_missed"
    ] == 10
)

check(

    "Exactly two communication events",

    len(report["events"]) == 2
)

check(

    "All lights show OFF - DAY MODE",

    len(report["final_streetlights"]) == 6

    and all(

        light["visual_status"] == "OFF - DAY MODE"

        for light in report["final_streetlights"].values()
    )
)


# ==================================================
# FINAL VALIDATION REPORT
# ==================================================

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

print("FINAL INTEGRATED FAULT PIPELINE VALIDATION")

print("=" * 70)

print("Total video test runs:", len(reports))

print("Total validation checks:", total_checks)

print("Passed checks:", passed_checks)

print("Failed checks:", failed_checks)

print(

    "Total processed frames:",

    sum(

        report["processed_frames"]

        for report in reports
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

    / "integrated_fault_pipeline_report.json"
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

            "video_reports": reports
        },

        file,

        indent=4
    )

print("\nReport saved:", report_path)

print("\nIntegrated fault pipeline test completed.")

if failed_checks:

    raise SystemExit(1)
