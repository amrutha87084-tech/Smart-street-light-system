import json

from pathlib import Path

from detection.fault_confirmation import FaultConfirmation
from detection.flickering_detection import FlickeringDetector
from detection.communication_monitor import CommunicationMonitor
from detection.combined_fault_manager import CombinedFaultManager
from automation.heartbeat_simulation import HeartbeatSimulator


FPS = 24
DURATION = 14

LIGHT_IDS = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]

TARGET_LIGHT = "SL2"

OUTPUT_DIR = Path(
    "output/streetlight_tests/detector_fault_transitions"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


brightness_detector = FaultConfirmation(fps=FPS)

flickering_detector = FlickeringDetector(fps=FPS)

communication_monitor = CommunicationMonitor(fps=FPS)

heartbeat_simulator = HeartbeatSimulator(fps=FPS)

manager = CombinedFaultManager(fps=FPS)


events = []

frame_records = []

snapshots = {}

checks = {}


# Generate controlled brightness measurements

def get_brightness(frame_number):

    time_seconds = frame_number / FPS

    # Normal brightness

    if time_seconds < 2:

        return 100.0

    # Flickering at 2 Hz

    elif time_seconds < 5:

        phase = ((time_seconds - 2) * 2) % 1

        return 100.0 if phase < 0.5 else 25.0

    # Complete light failure

    elif time_seconds < 8:

        return 5.0

    # Insufficient brightness

    elif time_seconds < 11:

        return 50.0

    # Complete recovery

    return 100.0


# Prepare monitoring measurements

def create_monitoring_result(frame_number):

    baseline_ready = frame_number >= 11

    result = {

        "scene_id": 1,

        "monitored_frames": frame_number + 1,

        "baseline_ready": baseline_ready,

        "baseline_required_frames": 12,

        "brightness_readings": {},

        "baseline_brightness": {},

        "brightness_reduction": {},

        "light_status": {},

        "history_lengths": {}
    }

    for light_id in LIGHT_IDS:

        brightness = (

            get_brightness(frame_number)

            if light_id == TARGET_LIGHT

            else 100.0
        )

        reduction = 100.0 - brightness

        if not baseline_ready:

            status = "CALIBRATING BASELINE"

        elif reduction >= 90:

            status = "POSSIBLE LIGHT FAILURE"

        elif reduction >= 40:

            status = "POSSIBLE DIMMING"

        else:

            status = "NORMAL"

        result["brightness_readings"][light_id] = (
            brightness
        )

        result["baseline_brightness"][light_id] = (
            100.0 if baseline_ready else None
        )

        result["brightness_reduction"][light_id] = (
            reduction if baseline_ready else None
        )

        result["light_status"][light_id] = status

        result["history_lengths"][light_id] = (
            min(frame_number + 1, 100)
        )

    return result


print("\nDETECTOR-LEVEL FAULT TRANSITION TEST")

print("=" * 75)

print("Target streetlight:", TARGET_LIGHT)

print("FPS:", FPS)

print("Duration:", DURATION, "seconds")

print("Input: Controlled brightness measurements")


# Process consecutive frames

for frame_number in range(FPS * DURATION):

    monitoring_result = create_monitoring_result(
        frame_number
    )

    brightness_result = brightness_detector.update(
        monitoring_result,
        frame_number
    )

    flickering_result = flickering_detector.update(
        monitoring_result,
        frame_number
    )

    heartbeat_result = heartbeat_simulator.generate(
        frame_number
    )

    communication_result = communication_monitor.update(

        frame_number=frame_number,

        received_heartbeats=heartbeat_result[
            "received_heartbeats"
        ]
    )

    combined_result = manager.update(

        monitoring_result=monitoring_result,

        brightness_result=brightness_result,

        flickering_result=flickering_result,

        communication_result=communication_result,

        frame_number=frame_number
    )

    light = combined_result["streetlights"][
        TARGET_LIGHT
    ]

    flickering_state = flickering_result[
        "streetlights"
    ][TARGET_LIGHT]

    record = {

        "frame": frame_number,

        "time": round(frame_number / FPS, 3),

        "brightness": monitoring_result[
            "brightness_readings"
        ][TARGET_LIGHT],

        "brightness_status": brightness_result[
            "confirmed_status"
        ][TARGET_LIGHT],

        "flickering_status": flickering_state[
            "status"
        ],

        "flickering_confirmed": flickering_state[
            "confirmed"
        ],

        "combined_visual_status": light[
            "visual_status"
        ],

        "communication_status": light[
            "communication_status"
        ],

        "severity": light["severity"],

        "unexpected_faults": [

            light_id

            for light_id in LIGHT_IDS

            if light_id != TARGET_LIGHT

            and combined_result["streetlights"][
                light_id
            ]["has_fault"]
        ]
    }

    frame_records.append(record)


    # Print status every second

    if frame_number % FPS == 0:

        print("\n" + "-" * 75)

        print("Time:", record["time"], "seconds")

        print("Brightness:", record["brightness"])

        print(
            "Brightness detector:",
            record["brightness_status"]
        )

        print(
            "Flickering detector:",
            record["flickering_status"]
        )

        print(
            "Flickering confirmed:",
            record["flickering_confirmed"]
        )

        print(
            "Combined visual status:",
            record["combined_visual_status"]
        )

        print("Severity:", record["severity"])


    # Save unified events

    for event in combined_result["new_events"]:

        events.append(event)

        print("\nCOMBINED EVENT")

        print("Streetlight:", event["light_id"])

        print("Event:", event["event_type"])

        print("Previous:", event["previous_status"])

        print("Current:", event["status"])

        print("Time:", event["time_seconds"])


    # Save representative measurements

    if frame_number in [

        36,     # Normal

        108,    # Flickering

        168,    # Complete failure

        240,    # Insufficient brightness

        312     # Recovered
    ]:

        snapshots[str(frame_number)] = record.copy()


# Validate each stage

checks["All 336 frames processed"] = (
    len(frame_records) == 336
)

checks["Initial normal operation"] = (

    snapshots["36"]["combined_visual_status"]
    == "NORMAL"
)

checks["Flickering correctly detected"] = (

    snapshots["108"]["combined_visual_status"]
    == "FLICKERING"
)

checks["Complete failure correctly detected"] = (

    snapshots["168"]["combined_visual_status"]
    == "COMPLETE LIGHT FAILURE"
)

checks["Flickering cleared during sustained failure"] = (

    not snapshots["168"]["flickering_confirmed"]
)

checks["Insufficient brightness correctly detected"] = (

    snapshots["240"]["combined_visual_status"]
    == "INSUFFICIENT BRIGHTNESS"
)

checks["No stale flickering during dimming"] = (

    not snapshots["240"]["flickering_confirmed"]
)

checks["Complete visual recovery"] = (

    snapshots["312"]["combined_visual_status"]
    == "NORMAL"
)

checks["No faults on other five streetlights"] = (

    all(
        not record["unexpected_faults"]
        for record in frame_records
    )
)

checks["No communication failures"] = (

    all(

        record["communication_status"]
        == "CONNECTED"

        for record in frame_records
    )
)

checks["All six lights healthy at end"] = (

    combined_result["summary"]["healthy_count"] == 6
)

checks["No active faults at end"] = (

    combined_result["summary"]["total_active_faults"]
    == 0
)


# Verify unified transition sequence

expected_sequence = [

    ("FAULT", "FLICKERING"),

    ("FAULT_TRANSITION", "COMPLETE LIGHT FAILURE"),

    ("FAULT_TRANSITION", "INSUFFICIENT BRIGHTNESS"),

    ("RECOVERY", "NORMAL")
]

actual_sequence = [

    (
        event["event_type"],
        event["status"]
    )

    for event in events
]

checks["Correct unified transition sequence"] = (

    actual_sequence == expected_sequence
)


# Print final event history

print("\n" + "=" * 75)

print("FINAL UNIFIED EVENT HISTORY")

print("=" * 75)

for event in events:

    print(

        event["event_id"],

        event["light_id"],

        event["event_type"],

        event["previous_status"],

        "->",

        event["status"],

        "| Time:",

        event["time_seconds"]
    )


print("\nExpected sequence:")

print(expected_sequence)

print("\nActual sequence:")

print(actual_sequence)


# Print final validation

print("\n" + "=" * 75)

print("FINAL DETECTOR TRANSITION VALIDATION")

print("=" * 75)

for name, passed in checks.items():

    print(
        f"{name}: {'PASS' if passed else 'FAIL'}"
    )

passed_checks = sum(checks.values())

total_checks = len(checks)

final_result = (

    "PASS" if all(checks.values()) else "FAIL"
)

print("\nTotal validation checks:", total_checks)

print("Passed checks:", passed_checks)

print("Failed checks:", total_checks - passed_checks)

print("\nFINAL RESULT:", final_result)


# Save diagnostic report

report_path = OUTPUT_DIR / (
    "detector_fault_transition_report.json"
)

report = {

    "target_light": TARGET_LIGHT,

    "fps": FPS,

    "duration": DURATION,

    "total_frames": len(frame_records),

    "validation": checks,

    "expected_sequence": expected_sequence,

    "actual_sequence": actual_sequence,

    "snapshots": snapshots,

    "events": events,

    "frame_records": frame_records,

    "final_result": final_result
}

with open(
    report_path,
    "w",
    encoding="utf-8"
) as file:

    json.dump(report, file, indent=4)

print("\nReport saved:", report_path)

print("\nDetector transition test completed.")

if not all(checks.values()):
    raise SystemExit(1)
