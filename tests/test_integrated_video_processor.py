
import cv2
import csv
import json
import math
import shutil
import numpy as np

from pathlib import Path

from detection.video_processor import process_video


LIGHT_IDS = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]

INPUT_DIR = Path("input_videos")

OUTPUT_DIR = Path(
    "output/streetlight_tests/integrated_video_processor"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

checks = []
reports = []


def heading(text):

    print("\n" + "=" * 70)
    print(text)
    print("=" * 70)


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


def read_csv(path):

    with open(
        path,
        "r",
        encoding="utf-8",
        newline=""
    ) as file:

        return list(
            csv.DictReader(file)
        )


def inspect_video(path):

    cap = cv2.VideoCapture(str(path))

    opened = cap.isOpened()

    fps = cap.get(cv2.CAP_PROP_FPS)

    width = int(
        cap.get(cv2.CAP_PROP_FRAME_WIDTH)
    )

    height = int(
        cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
    )

    frame_count = 0

    while opened:

        success, frame = cap.read()

        if not success:
            break

        frame_count += 1

    cap.release()

    return {
        "opened": opened,
        "fps": fps,
        "width": width,
        "height": height,
        "frame_count": frame_count
    }


def preserve_outputs(details, test_name):

    test_folder = OUTPUT_DIR / test_name

    test_folder.mkdir(
        parents=True,
        exist_ok=True
    )

    saved_files = {}

    for key in [
        "output_path",
        "csv_path",
        "streetlight_csv_path"
    ]:

        source = details.get(key)

        if source is None:
            continue

        source = Path(source)

        destination = (
            test_folder / source.name
        )

        shutil.copy2(
            source,
            destination
        )

        saved_files[key] = str(destination)

    return saved_files


# ----------------------------------------
# TEST 1: LEGACY DASHBOARD COMPATIBILITY
# ----------------------------------------

heading("TEST 1: LEGACY DASHBOARD COMPATIBILITY")

legacy_frames = []

legacy_preview_frames = []

legacy_callback_valid = True


def legacy_callback(info):

    global legacy_callback_valid

    required_keys = [

        "frame_number",
        "vehicle_count",
        "pedestrian_count",
        "traffic_density",
        "processed_frame"
    ]

    if not all(
        key in info
        for key in required_keys
    ):

        legacy_callback_valid = False

    legacy_frames.append(
        info["frame_number"]
    )

    return {
        "brightness": 40
    }


def legacy_preview(info):

    legacy_preview_frames.append(
        info["frame_number"]
    )


legacy_details = process_video(

    video_path=str(
        INPUT_DIR / "low_traffic.mp4"
    ),

    on_frame=legacy_callback,

    on_processed_frame=legacy_preview,

    return_details=True
)

legacy_rows = read_csv(
    legacy_details["csv_path"]
)

legacy_video = inspect_video(
    legacy_details["output_path"]
)

legacy_count = legacy_details[
    "processed_frames"
]

check(

    "Legacy mode remains default",

    not legacy_details["integrated_mode"]
)

check(

    "Legacy callback keys preserved",

    legacy_callback_valid
)

check(

    "Legacy callback called for every frame",

    legacy_frames == list(
        range(1, legacy_count + 1)
    )
)

check(

    "Legacy preview callback called for every frame",

    legacy_preview_frames == legacy_frames
)

check(

    "Legacy brightness override preserved",

    all(

        float(
            row["Streetlight Brightness"]
        ) == 40

        for row in legacy_rows
    )
)

check(

    "Legacy CSV contains five original columns",

    bool(legacy_rows)

    and len(legacy_rows[0]) == 5
)

check(

    "Legacy CSV frame count correct",

    len(legacy_rows) == legacy_count
)

check(

    "Legacy output video readable",

    legacy_video["opened"]

    and legacy_video["frame_count"] == legacy_count
)

check(

    "Legacy mode has no individual streetlight CSV",

    legacy_details["streetlight_csv_path"] is None
)

check(

    "Legacy mode has no integrated energy summary",

    legacy_details["energy_summary"] is None
)

legacy_saved = preserve_outputs(

    legacy_details,

    "01_legacy_mode"
)

reports.append({

    "test_name": "01_legacy_mode",

    "processed_frames": legacy_count,

    "video": legacy_video,

    "saved_files": legacy_saved
})


# ----------------------------------------
# COMMON INTEGRATED TEST FUNCTION
# ----------------------------------------

def run_integrated_test(

    test_name,

    video_name,

    is_day=False,

    communication_failures=None
):

    heading(test_name)

    video_path = INPUT_DIR / video_name

    source_video = inspect_video(
        video_path
    )

    callback_frames = []

    preview_frames = []

    detected_faults = set()

    scene_ids = set()

    original_frames_unchanged = True

    all_six_lights = True

    callback_data_valid = True

    preview_data_valid = True

    brightness_valid = True

    daytime_protection = True

    callback_brightness_matches = True

    target_brightness_valid = True

    callback_snapshot = None

    preview_images = {}

    first_brightness = None

    dual_fault_frames = 0

    source_cap = cv2.VideoCapture(
        str(video_path)
    )

    def frame_callback(info):

        nonlocal original_frames_unchanged
        nonlocal all_six_lights
        nonlocal callback_data_valid
        nonlocal brightness_valid
        nonlocal daytime_protection
        nonlocal callback_brightness_matches
        nonlocal target_brightness_valid
        nonlocal callback_snapshot
        nonlocal first_brightness
        nonlocal dual_fault_frames

        required_keys = [

            "frame_number",
            "frame_index",
            "original_frame",
            "processed_frame",
            "brightness",
            "target_brightness",
            "light_states",
            "pipeline_result",
            "fault_summary",
            "energy_summary",
            "new_events"
        ]

        if not all(

            key in info

            for key in required_keys
        ):

            callback_data_valid = False

        frame_index = info["frame_index"]

        callback_frames.append(
            frame_index
        )

        success, source_frame = source_cap.read()

        if (

            not success

            or not np.array_equal(

                source_frame,

                info["original_frame"]
            )
        ):

            original_frames_unchanged = False

        states = info["light_states"]

        if set(states) != set(LIGHT_IDS):

            all_six_lights = False

        scene_ids.add(

            info["pipeline_result"]["scene_id"]
        )

        if first_brightness is None:

            first_brightness = info["brightness"]

        total_brightness = 0.0

        for light_id, light in states.items():

            brightness = light["brightness"]

            target = light["target_brightness"]

            total_brightness += brightness

            if not 0 <= brightness <= 100:

                brightness_valid = False

            if target not in [
                0, 5, 40, 70, 100
            ]:

                target_brightness_valid = False

            for fault in light["active_faults"]:

                detected_faults.add(
                    (light_id, fault)
                )

            if is_day and (

                brightness != 0

                or target != 0

                or light["status"] != "OFF"
            ):

                daytime_protection = False

        expected_average = round(

            total_brightness / len(LIGHT_IDS),

            2
        )

        if abs(

            expected_average - info["brightness"]

        ) > 0.01:

            callback_brightness_matches = False

        sl2_faults = states.get(

            "SL2", {}

        ).get("active_faults", [])

        if (

            "FLICKERING" in sl2_faults

            and "COMMUNICATION FAILURE" in sl2_faults
        ):

            dual_fault_frames += 1

        if frame_index == 0:

            preview_images[
                "first_frame.jpg"
            ] = info["processed_frame"].copy()

        if info["pipeline_result"]["scene_changed"]:

            scene_id = info[
                "pipeline_result"
            ]["scene_id"]

            preview_images[
                f"scene_{scene_id}_start.jpg"
            ] = info["processed_frame"].copy()

        for event in info["new_events"]:

            event_id = event["event_id"]

            light_id = event["light_id"]

            event_type = event["event_type"]

            preview_images[

                f"event_{event_id}_{light_id}_{event_type}.jpg"

            ] = info["processed_frame"].copy()

        callback_snapshot = (

            info["processed_frame"].copy()
        )

        # Integrated mode must ignore this
        # legacy brightness override.

        return {
            "brightness": 99
        }

    def preview_callback(info):

        nonlocal preview_data_valid

        preview_frames.append(
            info["frame_index"]
        )

        if (

            callback_snapshot is None

            or not np.array_equal(

                callback_snapshot,

                info["processed_frame"]
            )
        ):

            preview_data_valid = False

    try:

        details = process_video(

            video_path=str(video_path),

            on_frame=frame_callback,

            integrated_mode=True,

            is_day=is_day,

            communication_failures=
                communication_failures,

            on_processed_frame=preview_callback,

            return_details=True
        )

    finally:

        source_cap.release()

    processed_frames = details[
        "processed_frames"
    ]

    traffic_rows = read_csv(
        details["csv_path"]
    )

    streetlight_rows = read_csv(
        details["streetlight_csv_path"]
    )

    output_video = inspect_video(
        details["output_path"]
    )

    energy = details["energy_summary"]["total"]

    pipeline = details["pipeline_summary"]

    events = details["fault_records"]

    print("\n--- COMMON VALIDATION ---")

    check(

        "Integrated mode enabled",

        details["integrated_mode"]
    )

    check(

        "All source frames processed",

        processed_frames == source_video[
            "frame_count"
        ]

        and processed_frames > 0
    )

    check(

        "All six logical streetlights available",

        all_six_lights
    )

    check(

        "All video scenes successfully calibrated",

        pipeline["successful_scenes"]

        == pipeline["total_scenes"]

        and pipeline["failed_scenes"] == 0
    )

    check(

        "Original video frames preserved",

        original_frames_unchanged
    )

    check(

        "Integrated callback data available",

        callback_data_valid
    )

    check(

        "Frame callback sequence correct",

        callback_frames == list(
            range(processed_frames)
        )
    )

    check(

        "Processed preview callback sequence correct",

        preview_frames == callback_frames
    )

    check(

        "Preview contains fully annotated callback frame",

        preview_data_valid
    )

    check(

        "All simulated brightness values within range",

        brightness_valid
    )

    check(

        "Target brightness values valid",

        target_brightness_valid
    )

    check(

        "Average brightness matches individual lights",

        callback_brightness_matches
    )

    check(

        "Initial brightness correct and callback override ignored",

        first_brightness == (

            0 if is_day else 5
        )
    )

    check(

        "Traffic CSV row count correct",

        len(traffic_rows) == processed_frames
    )

    check(

        "Individual streetlight CSV row count correct",

        len(streetlight_rows)

        == processed_frames * 6
    )

    check(

        "Traffic CSV frame indices correct",

        [

            int(row["Frame Index"])

            for row in traffic_rows

        ] == list(range(processed_frames))
    )

    correct_light_rows = True

    for index in range(processed_frames):

        rows = streetlight_rows[
            index * 6:(index + 1) * 6
        ]

        if (

            len(rows) != 6

            or {

                row["Streetlight ID"]

                for row in rows

            } != set(LIGHT_IDS)

            or any(

                int(row["Frame Index"]) != index

                for row in rows
            )
        ):

            correct_light_rows = False

            break

    check(

        "Exactly six individual CSV records per frame",

        correct_light_rows
    )

    check(

        "Output video readable",

        output_video["opened"]
    )

    check(

        "Output video frame count correct",

        output_video["frame_count"]

        == processed_frames
    )

    check(

        "Output video resolution preserved",

        output_video["width"]

        == source_video["width"]

        and output_video["height"]

        == source_video["height"]
    )

    check(

        "Output video FPS preserved",

        abs(

            output_video["fps"]

            - source_video["fps"]

        ) < 0.1
    )

    check(

        "Energy analysis includes six streetlights",

        energy["total_streetlights"] == 6
    )

    check(

        "Total rated power equals 600 W",

        energy["total_rated_power_w"] == 600
    )

    expected_baseline = (

        600 / 1000

        * processed_frames

        / details["fps"]

        / 3600
    )

    check(

        "Full-power baseline energy correct",

        math.isclose(

            energy["baseline_energy_kwh"],

            expected_baseline,

            abs_tol=0.00000002
        )
    )

    check(

        "Energy consumption within valid range",

        0 <= energy["total_energy_kwh"]

        <= energy["baseline_energy_kwh"] + 0.00000002
    )

    check(

        "Energy accounting identity correct",

        math.isclose(

            energy["baseline_energy_kwh"],

            energy["total_energy_kwh"]

            + energy["total_automation_saved_kwh"]

            + energy["total_fault_reduction_kwh"],

            abs_tol=0.00000004
        )
    )

    check(

        "Unique sequential fault event IDs",

        [

            event["event_id"]

            for event in events

        ] == list(
            range(1, len(events) + 1)
        )
    )

    check(

        "Pipeline processed frame count correct",

        pipeline["processed_frames"]

        == processed_frames
    )

    saved_files = preserve_outputs(

        details,

        test_name
    )

    test_folder = OUTPUT_DIR / test_name

    for filename, image in preview_images.items():

        saved = cv2.imwrite(

            str(test_folder / filename),

            image
        )

        check(

            f"Preview saved: {filename}",

            saved
        )

    report = {

        "test_name": test_name,

        "video_name": video_name,

        "processed_frames": processed_frames,

        "scene_ids": sorted(

            scene_id

            for scene_id in scene_ids

            if scene_id is not None
        ),

        "detected_faults": sorted(
            detected_faults
        ),

        "dual_fault_frames": dual_fault_frames,

        "daytime_protection": daytime_protection,

        "energy_summary": energy,

        "pipeline_summary": pipeline,

        "fault_records": events,

        "final_light_states":
            details["final_light_states"],

        "saved_files": saved_files,

        "output_video": output_video
    }

    reports.append(report)

    print("\n--- PROCESSING SUMMARY ---")

    print("Frames:", processed_frames)

    print("Scenes:", report["scene_ids"])

    print("Detected faults:", sorted(detected_faults))

    print("Fault events:", len(events))

    print("Energy consumed:", energy["total_energy_kwh"])

    print("Saved outputs:", test_folder)

    return report


def verify_faults(report, expected_faults):

    actual = {

        tuple(item)

        for item in report["detected_faults"]
    }

    check(

        "Only expected faults detected",

        actual == set(expected_faults)
    )


def verify_event(

    report,

    light_id,

    event_type,

    status
):

    matches = [

        event

        for event in report["fault_records"]

        if (

            event["light_id"] == light_id

            and event["event_type"] == event_type

            and event["status"] == status
        )
    ]

    check(

        f"{light_id} {event_type}: {status}",

        len(matches) == 1
    )


# ----------------------------------------
# TEST 2: NORMAL NIGHTTIME OPERATION
# ----------------------------------------

normal = run_integrated_test(

    "02_normal_night",

    "low_traffic.mp4"
)

verify_faults(normal, [])

check(

    "Normal video generates zero fault events",

    len(normal["fault_records"]) == 0
)

check(

    "All six lights healthy at end",

    normal["pipeline_summary"]["fault_summary"][
        "healthy_count"
    ] == 6
)

check(

    "Normal operation has zero fault energy reduction",

    abs(

        normal["energy_summary"][
            "total_fault_reduction_kwh"
        ]

    ) < 0.00000002
)


# ----------------------------------------
# TEST 3: COMPLETE LIGHT FAILURE
# ----------------------------------------

failure = run_integrated_test(

    "03_complete_light_failure",

    "Complete_light_failure.mp4"
)

verify_faults(

    failure,

    [("SL1", "COMPLETE LIGHT FAILURE")]
)

verify_event(

    failure,

    "SL1",

    "FAULT",

    "COMPLETE LIGHT FAILURE"
)

check(

    "SL1 final simulated brightness zero",

    failure["final_light_states"]["SL1"][
        "brightness"
    ] == 0
)

check(

    "Complete failure remains active",

    failure["final_light_states"]["SL1"][
        "visual_status"
    ] == "COMPLETE LIGHT FAILURE"
)

check(

    "Fault energy reduction recorded separately",

    failure["energy_summary"][
        "total_fault_reduction_kwh"
    ] > 0
)


# ----------------------------------------
# TEST 4: INSUFFICIENT BRIGHTNESS
# ----------------------------------------

dimming = run_integrated_test(

    "04_insufficient_brightness",

    "Insufficient_brightness.mp4"
)

verify_faults(

    dimming,

    [("SR2", "INSUFFICIENT BRIGHTNESS")]
)

verify_event(

    dimming,

    "SR2",

    "FAULT",

    "INSUFFICIENT BRIGHTNESS"
)

verify_event(

    dimming,

    "SR2",

    "RECOVERY",

    "NORMAL"
)

dimming_rows = read_csv(

    dimming["saved_files"][
        "streetlight_csv_path"
    ]
)

active_dimming_rows = [

    row

    for row in dimming_rows

    if (

        row["Streetlight ID"] == "SR2"

        and row["Visual Status"]

        == "INSUFFICIENT BRIGHTNESS"
    )
]

check(

    "SR2 simulated brightness reduced during dimming",

    bool(active_dimming_rows)

    and any(

        float(row["Simulated Brightness Percent"])

        < float(row["Normal Brightness Percent"])

        for row in active_dimming_rows
    )
)

check(

    "SR2 returns to normal status",

    dimming["final_light_states"]["SR2"][
        "visual_status"
    ] == "NORMAL"
)


# ----------------------------------------
# TEST 5: FLICKERING
# ----------------------------------------

flickering = run_integrated_test(

    "05_flickering",

    "Flickering.mp4"
)

verify_faults(

    flickering,

    [("SL2", "FLICKERING")]
)

verify_event(

    flickering,

    "SL2",

    "FAULT",

    "FLICKERING"
)

verify_event(

    flickering,

    "SL2",

    "RECOVERY",

    "NORMAL"
)

flickering_rows = read_csv(

    flickering["saved_files"][
        "streetlight_csv_path"
    ]
)

active_flickering_rows = [

    row

    for row in flickering_rows

    if (

        row["Streetlight ID"] == "SL2"

        and row["Visual Status"] == "FLICKERING"
    )
]

flickering_ratios = [

    float(row["Simulated Brightness Percent"])

    / float(row["Normal Brightness Percent"])

    for row in active_flickering_rows

    if float(row["Normal Brightness Percent"]) > 0
]

check(

    "SL2 simulated flickering brightness varies",

    bool(flickering_ratios)

    and max(flickering_ratios)

    - min(flickering_ratios) > 0.3
)

check(

    "SL2 returns to normal status",

    flickering["final_light_states"]["SL2"][
        "visual_status"
    ] == "NORMAL"
)


# ----------------------------------------
# TEST 6: COMMUNICATION FAILURE
# ----------------------------------------

communication = run_integrated_test(

    "06_communication_failure",

    "low_traffic.mp4",

    communication_failures=[{

        "light_id": "SR1",

        "start_time": 2.0,

        "end_time": 7.0
    }]
)

verify_faults(

    communication,

    [("SR1", "COMMUNICATION FAILURE")]
)

verify_event(

    communication,

    "SR1",

    "FAULT",

    "COMMUNICATION FAILURE"
)

verify_event(

    communication,

    "SR1",

    "RECOVERY",

    "CONNECTED"
)

check(

    "Exactly ten missed heartbeats",

    communication["pipeline_summary"][
        "heartbeat_statistics"
    ]["total_missed"] == 10
)

communication_rows = read_csv(

    communication["saved_files"][
        "streetlight_csv_path"
    ]
)

active_communication_rows = [

    row

    for row in communication_rows

    if (

        row["Streetlight ID"] == "SR1"

        and row["Communication Status"]

        == "COMMUNICATION FAILURE"
    )
]

check(

    "Communication failure does not alter brightness",

    bool(active_communication_rows)

    and all(

        float(row["Simulated Brightness Percent"])

        == float(row["Normal Brightness Percent"])

        for row in active_communication_rows
    )
)


# ----------------------------------------
# TEST 7: SIMULTANEOUS FAULTS
# ----------------------------------------

combined = run_integrated_test(

    "07_simultaneous_faults",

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

verify_faults(

    combined,

    [

        ("SL2", "FLICKERING"),

        ("SL2", "COMMUNICATION FAILURE"),

        ("SR1", "COMMUNICATION FAILURE")
    ]
)

check(

    "Simultaneous faults preserved on SL2",

    combined["dual_fault_frames"] > 0
)

check(

    "Exactly six combined fault and recovery events",

    len(combined["fault_records"]) == 6
)

check(

    "Exactly fourteen missed heartbeats",

    combined["pipeline_summary"][
        "heartbeat_statistics"
    ]["total_missed"] == 14
)

check(

    "All six lights healthy after recovery",

    combined["pipeline_summary"]["fault_summary"][
        "healthy_count"
    ] == 6
)


# ----------------------------------------
# TEST 8: MULTIPLE CAMERA SCENES
# ----------------------------------------

multiple_scenes = run_integrated_test(

    "08_multiple_camera_scenes",

    "cctv_road.mp4"
)

verify_faults(multiple_scenes, [])

check(

    "All three camera scenes identified",

    multiple_scenes["scene_ids"] == [1, 2, 3]
)

check(

    "Three scene activations recorded",

    multiple_scenes["pipeline_summary"][
        "scene_switches"
    ] == 3
)

check(

    "No false faults during scene transitions",

    len(multiple_scenes["fault_records"]) == 0
)


# ----------------------------------------
# TEST 9: DAYTIME PROTECTION
# ----------------------------------------

daytime = run_integrated_test(

    "09_day_mode",

    "Complete_light_failure.mp4",

    is_day=True
)

verify_faults(daytime, [])

check(

    "All daytime brightness values remain zero",

    daytime["daytime_protection"]
)

check(

    "Zero daytime energy consumption",

    daytime["energy_summary"][
        "total_energy_kwh"
    ] == 0
)

check(

    "Zero daytime visual fault events",

    daytime["pipeline_summary"][
        "visual_fault_events"
    ] == 0
)

check(

    "Zero daytime brightness measurements",

    daytime["pipeline_summary"][
        "total_brightness_measurements"
    ] == 0
)

check(

    "Daytime communication monitoring active",

    daytime["pipeline_summary"][
        "heartbeat_statistics"
    ]["total_sent"] == 120
)


# ----------------------------------------
# FINAL INTEGRATION REPORT
# ----------------------------------------

total_checks = len(checks)

passed_checks = sum(

    item["passed"]

    for item in checks
)

failed_checks = total_checks - passed_checks

total_frames = sum(

    report["processed_frames"]

    for report in reports
)

final_result = (

    "PASS"

    if failed_checks == 0

    else "FAIL"
)

heading("FINAL INTEGRATED VIDEO PROCESSOR VALIDATION")

print("Total video test runs:", len(reports))

print("Total validation checks:", total_checks)

print("Passed checks:", passed_checks)

print("Failed checks:", failed_checks)

print("Total processed frames:", total_frames)

if failed_checks:

    print("\nFAILED VALIDATIONS:")

    for item in checks:

        if not item["passed"]:

            print("-", item["check"])

print("\nFINAL RESULT:", final_result)

report_path = (

    OUTPUT_DIR

    / "integrated_video_processor_report.json"
)

with open(

    report_path,

    "w",

    encoding="utf-8"

) as file:

    json.dump(

        {

            "total_video_runs": len(reports),

            "total_checks": total_checks,

            "passed_checks": passed_checks,

            "failed_checks": failed_checks,

            "total_processed_frames": total_frames,

            "final_result": final_result,

            "checks": checks,

            "reports": reports
        },

        file,

        indent=4
    )

print("\nReport saved:", report_path)

print("Test output folder:", OUTPUT_DIR)

print("\nIntegrated video processor testing completed.")

if failed_checks:

    raise SystemExit(1)
