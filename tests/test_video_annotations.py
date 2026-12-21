
import cv2
import json
import numpy as np

from copy import deepcopy
from pathlib import Path

from detection.video_annotations import VideoAnnotator


LIGHT_IDS = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]

VIDEO_PATH = Path(
    "input_videos/low_traffic.mp4"
)

OUTPUT_DIR = Path(
    "output/streetlight_tests/video_annotations"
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


def heading(text):

    print("\n" + "=" * 70)

    print(text)

    print("=" * 70)


def save_preview(filename, frame):

    path = OUTPUT_DIR / filename

    saved = cv2.imwrite(
        str(path),
        frame
    )

    check(
        f"Preview saved: {filename}",
        saved
    )


# ----------------------------------------
# LOAD ORIGINAL VIDEO FRAME
# ----------------------------------------

heading("LOADING ORIGINAL VIDEO FRAME")

if not VIDEO_PATH.exists():

    raise FileNotFoundError(
        f"Video not found: {VIDEO_PATH}"
    )

cap = cv2.VideoCapture(str(VIDEO_PATH))

success, original_frame = cap.read()

cap.release()

if not success:

    raise RuntimeError(
        "Unable to read input video frame."
    )

original_copy = original_frame.copy()

height, width = original_frame.shape[:2]

print("Video:", VIDEO_PATH)

print("Resolution:", width, "x", height)

save_preview(
    "00_original_frame.jpg",
    original_frame
)


# ----------------------------------------
# VERIFIED LOW TRAFFIC POSITIONS
# ----------------------------------------

LIGHT_POSITIONS = {

    "SL1": {
        "x": 0.2028,
        "y": 0.0502
    },

    "SL2": {
        "x": 0.3054,
        "y": 0.1276
    },

    "SL3": {
        "x": 0.3267,
        "y": 0.1590
    },

    "SR1": {
        "x": 0.7665,
        "y": 0.0544
    },

    "SR2": {
        "x": 0.5425,
        "y": 0.1276
    },

    "SR3": {
        "x": 0.4788,
        "y": 0.1527
    }
}


TRAFFIC_INFO = {

    "vehicle_count": 2,

    "pedestrian_count": 0,

    "traffic_density": "Low"
}


def create_light_states(brightness=40):

    return {

        light_id: {

            "brightness": float(brightness),

            "target_brightness": float(brightness),

            "status": (

                "ON"

                if brightness > 0

                else "OFF"
            )
        }

        for light_id in LIGHT_IDS
    }


def create_pipeline_result(
    scene_id=1,
    is_day=False,
    calibration_success=True
):

    streetlights = {}

    for light_id in LIGHT_IDS:

        if is_day:

            visual_status = "OFF - DAY MODE"

            severity = "MONITORING"

        elif not calibration_success:

            visual_status = "MONITORING UNAVAILABLE"

            severity = "MONITORING"

        else:

            visual_status = "NORMAL"

            severity = "HEALTHY"

        streetlights[light_id] = {

            "light_id": light_id,

            "visual_status": visual_status,

            "communication_status": "CONNECTED",

            "severity": severity,

            "active_faults": [],

            "has_fault": False,

            "fault_count": 0
        }

    if not calibration_success:

        monitoring_status = (
            "MANUAL CALIBRATION REQUIRED"
        )

    elif is_day:

        monitoring_status = (
            "DAY MODE - VISUAL FAULT MONITORING DISABLED"
        )

    else:

        monitoring_status = "MONITORING ACTIVE"

    return {

        "scene_id": scene_id,

        "calibration_success": calibration_success,

        "is_day": is_day,

        "light_positions": (

            deepcopy(LIGHT_POSITIONS)

            if calibration_success

            else {}
        ),

        "monitoring_status": monitoring_status,

        "streetlights": streetlights,

        "fault_summary": {

            "total_streetlights": 6,

            "healthy_count": (

                6

                if not is_day and calibration_success

                else 0
            ),

            "faulty_count": 0,

            "monitoring_count": (

                6

                if is_day or not calibration_success

                else 0
            ),

            "critical_count": 0,

            "warning_count": 0,

            "total_active_faults": 0
        }
    }


def update_fault_summary(pipeline_result):

    lights = pipeline_result["streetlights"]

    summary = pipeline_result["fault_summary"]

    summary["healthy_count"] = sum(

        light["severity"] == "HEALTHY"

        for light in lights.values()
    )

    summary["faulty_count"] = sum(

        light["has_fault"]

        for light in lights.values()
    )

    summary["monitoring_count"] = sum(

        light["severity"] == "MONITORING"

        for light in lights.values()
    )

    summary["critical_count"] = sum(

        light["severity"] == "CRITICAL"

        for light in lights.values()
    )

    summary["warning_count"] = sum(

        light["severity"] == "WARNING"

        for light in lights.values()
    )

    summary["total_active_faults"] = sum(

        light["fault_count"]

        for light in lights.values()
    )


def set_fault(
    pipeline_result,
    light_id,
    fault
):

    light = pipeline_result[
        "streetlights"
    ][light_id]

    if fault == "COMMUNICATION FAILURE":

        light["communication_status"] = fault

    else:

        light["visual_status"] = fault

    if fault not in light["active_faults"]:

        light["active_faults"].append(fault)

    light["has_fault"] = True

    light["fault_count"] = len(
        light["active_faults"]
    )

    light["severity"] = (

        "CRITICAL"

        if any(

            item in [

                "COMPLETE LIGHT FAILURE",

                "COMMUNICATION FAILURE"

            ]

            for item in light["active_faults"]
        )

        else "WARNING"
    )

    update_fault_summary(pipeline_result)


def render(
    annotator,
    pipeline_result,
    light_states,
    is_day=False,
    target_brightness=40
):

    return annotator.annotate_frame(

        frame=original_frame,

        traffic_info=TRAFFIC_INFO,

        pipeline_result=pipeline_result,

        light_states=light_states,

        target_brightness=target_brightness,

        is_day=is_day,

        delta_time=1 / 24
    )


def valid_output(frame):

    return (

        isinstance(frame, np.ndarray)

        and frame.shape == original_frame.shape

        and frame.dtype == np.uint8
    )


# ----------------------------------------
# TEST 1: NORMAL NIGHTTIME OPERATION
# ----------------------------------------

heading("TEST 1: NORMAL NIGHTTIME OPERATION")

annotator = VideoAnnotator()

pipeline = create_pipeline_result()

states = create_light_states(40)

result = render(
    annotator,
    pipeline,
    states
)

check(

    "Valid annotated frame",

    valid_output(result)
)

check(

    "Annotations modify output frame",

    not np.array_equal(
        result,
        original_frame
    )
)

check(

    "All six streetlight glow states available",

    set(annotator.previous_glow) == set(LIGHT_IDS)
)

check(

    "All six glow values initialized at 40%",

    all(

        abs(value - 40) < 0.01

        for value in annotator.previous_glow.values()
    )
)

check(

    "Original frame unchanged",

    np.array_equal(
        original_frame,
        original_copy
    )
)

save_preview(
    "01_normal_night.jpg",
    result
)


# ----------------------------------------
# TEST 2: COMPLETE LIGHT FAILURE
# ----------------------------------------

heading("TEST 2: COMPLETE LIGHT FAILURE")

pipeline = create_pipeline_result()

states = create_light_states(40)

set_fault(

    pipeline,

    "SL1",

    "COMPLETE LIGHT FAILURE"
)

states["SL1"]["brightness"] = 0

states["SL1"]["status"] = "OFF"

result = render(
    annotator,
    pipeline,
    states
)

check(

    "Valid complete failure annotation",

    valid_output(result)
)

check(

    "SL1 artificial glow immediately zero",

    annotator.previous_glow["SL1"] == 0
)

check(

    "Other five streetlights remain at 40%",

    all(

        abs(annotator.previous_glow[light_id] - 40)
        < 0.01

        for light_id in LIGHT_IDS

        if light_id != "SL1"
    )
)

check(

    "SL1 critical colour selected",

    annotator.get_status_color(

        pipeline["streetlights"]["SL1"]

    ) == (50, 50, 255)
)

save_preview(
    "02_complete_light_failure.jpg",
    result
)


# ----------------------------------------
# TEST 3: INSUFFICIENT BRIGHTNESS
# ----------------------------------------

heading("TEST 3: INSUFFICIENT BRIGHTNESS")

annotator = VideoAnnotator()

pipeline = create_pipeline_result()

states = create_light_states(40)

render(
    annotator,
    pipeline,
    states
)

set_fault(

    pipeline,

    "SR2",

    "INSUFFICIENT BRIGHTNESS"
)

states["SR2"]["brightness"] = 20

result = render(
    annotator,
    pipeline,
    states
)

first_glow = annotator.previous_glow["SR2"]

check(

    "Dimming changes smoothly",

    20 < first_glow < 40
)

for _ in range(48):

    result = render(

        annotator,

        pipeline,

        states
    )

check(

    "SR2 glow settles near 20%",

    abs(

        annotator.previous_glow["SR2"] - 20

    ) < 0.1
)

check(

    "SR2 warning colour selected",

    annotator.get_status_color(

        pipeline["streetlights"]["SR2"]

    ) == (0, 210, 255)
)

check(

    "Other five lights remain unaffected",

    all(

        abs(annotator.previous_glow[light_id] - 40)
        < 0.01

        for light_id in LIGHT_IDS

        if light_id != "SR2"
    )
)

save_preview(
    "03_insufficient_brightness.jpg",
    result
)


# ----------------------------------------
# TEST 4: INTENTIONAL FLICKERING
# ----------------------------------------

heading("TEST 4: INTENTIONAL FLICKERING")

annotator = VideoAnnotator()

pipeline = create_pipeline_result()

states = create_light_states(40)

set_fault(

    pipeline,

    "SL2",

    "FLICKERING"
)

expected_sequence = [

    40, 10, 40, 10, 40, 10
]

observed_sequence = []

for brightness in expected_sequence:

    states["SL2"]["brightness"] = brightness

    result = render(

        annotator,

        pipeline,

        states
    )

    observed_sequence.append(

        annotator.previous_glow["SL2"]
    )

check(

    "Intentional flickering preserved",

    observed_sequence == expected_sequence
)

check(

    "Other five lights remain stable",

    all(

        abs(annotator.previous_glow[light_id] - 40)
        < 0.01

        for light_id in LIGHT_IDS

        if light_id != "SL2"
    )
)

save_preview(
    "04_flickering_low_phase.jpg",
    result
)

states["SL2"]["brightness"] = 40

result = render(
    annotator,
    pipeline,
    states
)

save_preview(
    "05_flickering_high_phase.jpg",
    result
)


# ----------------------------------------
# TEST 5: COMMUNICATION FAILURE
# ----------------------------------------

heading("TEST 5: COMMUNICATION FAILURE")

annotator = VideoAnnotator()

pipeline = create_pipeline_result()

states = create_light_states(40)

set_fault(

    pipeline,

    "SR1",

    "COMMUNICATION FAILURE"
)

result = render(
    annotator,
    pipeline,
    states
)

check(

    "Communication failure uses critical colour",

    annotator.get_status_color(

        pipeline["streetlights"]["SR1"]

    ) == (50, 50, 255)
)

check(

    "Communication failure does not force light OFF",

    annotator.previous_glow["SR1"] == 40
)

check(

    "Valid communication failure annotation",

    valid_output(result)
)

save_preview(
    "06_communication_failure.jpg",
    result
)


# ----------------------------------------
# TEST 6: SIMULTANEOUS FAULTS
# ----------------------------------------

heading("TEST 6: SIMULTANEOUS FAULTS")

annotator = VideoAnnotator()

pipeline = create_pipeline_result()

states = create_light_states(40)

set_fault(

    pipeline,

    "SL2",

    "FLICKERING"
)

set_fault(

    pipeline,

    "SL2",

    "COMMUNICATION FAILURE"
)

set_fault(

    pipeline,

    "SR1",

    "COMMUNICATION FAILURE"
)

states["SL2"]["brightness"] = 10

result = render(
    annotator,
    pipeline,
    states
)

check(

    "SL2 retains both active fault names",

    set(

        pipeline["streetlights"]["SL2"][
            "active_faults"
        ]

    ) == {

        "FLICKERING",

        "COMMUNICATION FAILURE"
    }
)

check(

    "Critical colour takes priority",

    annotator.get_status_color(

        pipeline["streetlights"]["SL2"]

    ) == (50, 50, 255)
)

check(

    "Three faults across two streetlights",

    pipeline["fault_summary"][
        "total_active_faults"
    ] == 3

    and pipeline["fault_summary"][
        "faulty_count"
    ] == 2
)

check(

    "Valid simultaneous fault annotation",

    valid_output(result)
)

save_preview(
    "07_simultaneous_faults.jpg",
    result
)


# ----------------------------------------
# TEST 7: DAYTIME PROTECTION
# ----------------------------------------

heading("TEST 7: DAYTIME PROTECTION")

pipeline = create_pipeline_result(
    is_day=True
)

states = create_light_states(0)

result = render(

    annotator,

    pipeline,

    states,

    is_day=True,

    target_brightness=0
)

check(

    "Daytime clears previous glow history",

    annotator.previous_glow == {}
)

# Deliberately supply nonzero brightness.
# Day mode must still prevent artificial glow.

day_glow = annotator.apply_streetlight_glow(

    frame=original_frame,

    light_positions=LIGHT_POSITIONS,

    light_states=create_light_states(100),

    pipeline_result=pipeline,

    is_day=True
)

check(

    "Daytime prevents all artificial glow",

    np.array_equal(

        day_glow,

        original_frame
    )
)

check(

    "Valid daytime annotation",

    valid_output(result)
)

save_preview(
    "08_day_mode.jpg",
    result
)


# ----------------------------------------
# TEST 8: CAMERA SCENE CHANGE
# ----------------------------------------

heading("TEST 8: CAMERA SCENE CHANGE")

annotator = VideoAnnotator()

pipeline = create_pipeline_result(
    scene_id=1
)

states = create_light_states(100)

render(

    annotator,

    pipeline,

    states,

    target_brightness=100
)

check(

    "Scene 1 glow initialized at 100%",

    all(

        value == 100

        for value in annotator.previous_glow.values()
    )
)

pipeline = create_pipeline_result(
    scene_id=2
)

states = create_light_states(5)

result = render(

    annotator,

    pipeline,

    states,

    target_brightness=5
)

check(

    "New scene ID correctly updated",

    annotator.current_scene_id == 2
)

check(

    "Previous scene glow history cleared",

    all(

        value == 5

        for value in annotator.previous_glow.values()
    )
)

save_preview(
    "09_scene_change.jpg",
    result
)


# ----------------------------------------
# TEST 9: CALIBRATION FAILURE
# ----------------------------------------

heading("TEST 9: CALIBRATION FAILURE")

pipeline = create_pipeline_result(

    scene_id=3,

    calibration_success=False
)

states = create_light_states(70)

# Deliberately supply stale positions.
# The main annotation function must ignore them.

pipeline["light_positions"] = deepcopy(
    LIGHT_POSITIONS
)

result = render(

    annotator,

    pipeline,

    states,

    target_brightness=70
)

check(

    "No glow generated for failed calibration",

    annotator.previous_glow == {}
)

panel_only = annotator.draw_information_panel(

    frame=original_frame,

    traffic_info=TRAFFIC_INFO,

    pipeline_result=pipeline,

    target_brightness=70,

    is_day=False
)

check(

    "No fabricated streetlight annotations",

    np.array_equal(
        result,
        panel_only
    )
)

check(

    "Valid calibration failure annotation",

    valid_output(result)
)

save_preview(
    "10_calibration_failure.jpg",
    result
)


# ----------------------------------------
# TEST 10: INVALID STREETLIGHT POSITIONS
# ----------------------------------------

heading("TEST 10: INVALID STREETLIGHT POSITIONS")

annotator = VideoAnnotator()

invalid_positions = [

    None,

    {},

    {"x": -0.1, "y": 0.5},

    {"x": 1.2, "y": 0.5},

    {"x": 0.5, "y": 1.5},

    {"x": "invalid", "y": 0.5},

    {"x": float("nan"), "y": 0.5},

    {"x": 0.5, "y": float("inf")}
]

check(

    "All invalid positions safely rejected",

    all(

        annotator.get_pixel_position(

            original_frame,

            position

        ) is None

        for position in invalid_positions
    )
)

check(

    "All six valid positions accepted",

    all(

        annotator.get_pixel_position(

            original_frame,

            position

        ) is not None

        for position in LIGHT_POSITIONS.values()
    )
)

boundary_position = annotator.get_pixel_position(

    original_frame,

    {"x": 1.0, "y": 1.0}
)

check(

    "Boundary coordinates safely clamped",

    boundary_position == (

        width - 1,

        height - 1
    )
)


# ----------------------------------------
# TEST 11: MISSING BRIGHTNESS DATA
# ----------------------------------------

heading("TEST 11: MISSING BRIGHTNESS DATA")

annotator = VideoAnnotator()

pipeline = create_pipeline_result()

states = create_light_states(40)

states.pop("SL1")

result = render(

    annotator,

    pipeline,

    states
)

check(

    "Missing brightness returns unavailable",

    annotator.get_brightness(

        "SL1",

        states

    ) is None
)

check(

    "No fabricated glow for missing brightness",

    "SL1" not in annotator.previous_glow
)

check(

    "Other five streetlights still rendered",

    len(annotator.previous_glow) == 5
)

check(

    "Valid annotation with missing brightness",

    valid_output(result)
)

save_preview(
    "11_missing_brightness.jpg",
    result
)


# ----------------------------------------
# TEST 12: FINAL FRAME PRESERVATION
# ----------------------------------------

heading("TEST 12: FINAL FRAME PRESERVATION")

check(

    "Original frame unchanged after all tests",

    np.array_equal(

        original_frame,

        original_copy
    )
)

annotator.reset()

check(

    "Reset clears glow history",

    annotator.previous_glow == {}
)

check(

    "Reset clears active scene ID",

    annotator.current_scene_id is None
)


# ----------------------------------------
# FINAL VALIDATION REPORT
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

heading("FINAL VIDEO ANNOTATION VALIDATION")

print("Total test scenarios: 12")

print("Total validation checks:", total_checks)

print("Passed checks:", passed_checks)

print("Failed checks:", failed_checks)

if failed_checks:

    print("\nFAILED VALIDATIONS:")

    for item in checks:

        if not item["passed"]:

            print("-", item["check"])

print("\nFINAL RESULT:", final_result)

report_path = (

    OUTPUT_DIR

    / "video_annotation_report.json"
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

            "checks": checks
        },

        file,

        indent=4
    )

print("\nReport saved:", report_path)

print("Preview folder:", OUTPUT_DIR)

print("\nVideo annotation testing completed.")

if failed_checks:

    raise SystemExit(1)
