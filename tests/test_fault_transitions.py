import json

from pathlib import Path

from detection.combined_fault_manager import CombinedFaultManager


FPS = 24

LIGHT_IDS = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]

OUTPUT_DIR = Path(
    "output/streetlight_tests/fault_transitions"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

manager = CombinedFaultManager(fps=FPS)


# Generate controlled detector results

def process_frame(
    frame_number,
    visual_status="NORMAL",
    communication_failed=False,
    baseline_ready=True,
    scene_id=1
):

    monitoring_result = {
        "scene_id": scene_id,
        "baseline_ready": baseline_ready,
        "brightness_readings": {},
        "baseline_brightness": {},
        "brightness_reduction": {}
    }

    brightness_result = {
        "confirmed_status": {}
    }

    flickering_result = {
        "streetlights": {}
    }

    communication_result = {
        "streetlights": {}
    }

    for light_id in LIGHT_IDS:

        target = light_id == "SL1"

        status = (
            visual_status if target else "NORMAL"
        )

        flickering = status == "FLICKERING"

        disconnected = (
            target and communication_failed
        )

        brightness = {
            "NORMAL": 100.0,
            "INSUFFICIENT BRIGHTNESS": 50.0,
            "FLICKERING": 30.0,
            "COMPLETE LIGHT FAILURE": 5.0
        }.get(status, 100.0)

        monitoring_result[
            "brightness_readings"
        ][light_id] = brightness

        monitoring_result[
            "baseline_brightness"
        ][light_id] = (
            100.0 if baseline_ready else None
        )

        monitoring_result[
            "brightness_reduction"
        ][light_id] = (
            100.0 - brightness
            if baseline_ready else None
        )

        brightness_result[
            "confirmed_status"
        ][light_id] = (

            "MONITORING"

            if not baseline_ready

            else "NORMAL"

            if flickering

            else status
        )

        flickering_result[
            "streetlights"
        ][light_id] = {

            "confirmed": flickering,

            "status": (
                "FLICKERING"
                if flickering
                else "NO FLICKERING"
            ),

            "frequency_hz": (
                2.0 if flickering else None
            )
        }

        comm_status = (
            "COMMUNICATION FAILURE"
            if disconnected
            else "CONNECTED"
        )

        communication_result[
            "streetlights"
        ][light_id] = {

            "status": comm_status,

            "display_status": comm_status,

            "last_heartbeat_frame": (
                max(0, frame_number - 48)
                if disconnected
                else frame_number
            ),

            "seconds_since_heartbeat": (
                2.0 if disconnected else 0.0
            ),

            "received_heartbeats": (
                5 if disconnected else 10
            )
        }

    return manager.update(

        monitoring_result=monitoring_result,

        brightness_result=brightness_result,

        flickering_result=flickering_result,

        communication_result=communication_result,

        frame_number=frame_number
    )


# Define validation records

checks = {}

snapshots = {}

events = []


# Display and record results

def record_result(name, result):

    snapshots[name] = result

    events.extend(result["new_events"])

    light = result["streetlights"]["SL1"]

    print("\n" + "=" * 75)

    print(name)

    print("=" * 75)

    print("Frame:", result["frame_number"])

    print("Scene:", result["scene_id"])

    print("Visual status:", light["visual_status"])

    print(
        "Communication status:",
        light["communication_status"]
    )

    print("Severity:", light["severity"])

    print("Active faults:", light["active_faults"])

    print("New events:")

    for event in result["new_events"]:

        print(
            event["event_id"],
            event["light_id"],
            event["category"],
            event["event_type"],
            event["previous_status"],
            "->",
            event["status"]
        )


# Check a single expected event

def check_event(
    result,
    event_type,
    status,
    category="VISUAL"
):

    new_events = result["new_events"]

    return (

        len(new_events) == 1

        and new_events[0]["light_id"] == "SL1"

        and new_events[0]["event_type"] == event_type

        and new_events[0]["status"] == status

        and new_events[0]["category"] == category
    )


# TEST 1: Normal operation

result = process_frame(0)

record_result("TEST 1: NORMAL OPERATION", result)

checks["Initially all six lights healthy"] = (
    result["summary"]["healthy_count"] == 6
)


# TEST 2: Insufficient brightness

result = process_frame(
    24,
    visual_status="INSUFFICIENT BRIGHTNESS"
)

record_result("TEST 2: DIMMING FAULT", result)

checks["Dimming fault recorded"] = check_event(
    result,
    "FAULT",
    "INSUFFICIENT BRIGHTNESS"
)


# TEST 3: Dimming changes to flickering

result = process_frame(
    48,
    visual_status="FLICKERING"
)

record_result("TEST 3: DIMMING TO FLICKERING", result)

checks["Dimming to flickering transition"] = (
    check_event(
        result,
        "FAULT_TRANSITION",
        "FLICKERING"
    )
)

checks["Only one visual fault remains active"] = (
    result["summary"]["total_active_faults"] == 1
)


# TEST 4: Flickering changes to complete failure

result = process_frame(
    72,
    visual_status="COMPLETE LIGHT FAILURE"
)

record_result("TEST 4: FLICKERING TO FAILURE", result)

checks["Flickering to failure transition"] = (
    check_event(
        result,
        "FAULT_TRANSITION",
        "COMPLETE LIGHT FAILURE"
    )
)

checks["Complete failure severity critical"] = (
    result["streetlights"]["SL1"]["severity"]
    == "CRITICAL"
)


# TEST 5: Complete failure changes to dimming

result = process_frame(
    96,
    visual_status="INSUFFICIENT BRIGHTNESS"
)

record_result("TEST 5: PARTIAL IMPROVEMENT", result)

checks["Failure to dimming transition"] = (
    check_event(
        result,
        "FAULT_TRANSITION",
        "INSUFFICIENT BRIGHTNESS"
    )
)

checks["Partial improvement is not recovery"] = (
    result["streetlights"]["SL1"]["has_fault"]
    and result["summary"]["total_active_faults"] == 1
)

checks["Severity changes to warning"] = (
    result["streetlights"]["SL1"]["severity"]
    == "WARNING"
)


# TEST 6: Communication fails during dimming

result = process_frame(
    120,
    visual_status="INSUFFICIENT BRIGHTNESS",
    communication_failed=True
)

record_result("TEST 6: ADDITIONAL COMMUNICATION FAULT", result)

checks["Communication fault recorded independently"] = (
    check_event(
        result,
        "FAULT",
        "COMMUNICATION FAILURE",
        "COMMUNICATION"
    )
)

checks["Both faults remain active"] = (
    result["streetlights"]["SL1"]["fault_count"] == 2
)


# TEST 7: Visual recovery while communication fails

result = process_frame(
    144,
    visual_status="NORMAL",
    communication_failed=True
)

record_result("TEST 7: INDEPENDENT VISUAL RECOVERY", result)

checks["Visual recovery recorded"] = check_event(
    result,
    "RECOVERY",
    "NORMAL"
)

checks["Communication failure remains active"] = (
    result["streetlights"]["SL1"]["active_faults"]
    == ["COMMUNICATION FAILURE"]
)

checks["Severity remains critical"] = (
    result["streetlights"]["SL1"]["severity"]
    == "CRITICAL"
)


# TEST 8: Communication recovery

result = process_frame(168)

record_result("TEST 8: COMPLETE RECOVERY", result)

checks["Communication recovery recorded"] = (
    check_event(
        result,
        "RECOVERY",
        "CONNECTED",
        "COMMUNICATION"
    )
)

checks["All lights healthy after recovery"] = (
    result["summary"]["healthy_count"] == 6
)


# TEST 9: New visual and communication faults

result = process_frame(
    192,
    visual_status="FLICKERING",
    communication_failed=True
)

record_result("TEST 9: NEW SIMULTANEOUS FAULTS", result)

checks["Two new fault events recorded"] = (
    len(result["new_events"]) == 2
    and all(
        event["event_type"] == "FAULT"
        for event in result["new_events"]
    )
)


# TEST 10: Camera scene changes

result = process_frame(
    216,
    communication_failed=True,
    baseline_ready=False,
    scene_id=2
)

record_result("TEST 10: CAMERA SCENE CHANGE", result)

checks["Previous visual scene closed correctly"] = (
    check_event(
        result,
        "SCENE_ENDED",
        "MONITORING ENDED"
    )
)

checks["Scene change does not report false recovery"] = (
    not any(
        event["event_type"] == "RECOVERY"
        for event in result["new_events"]
    )
)

checks["New scene starts calibration"] = (
    all(
        light["visual_status"] == "CALIBRATING"
        for light in result["streetlights"].values()
    )
)

checks["Communication fault survives scene change"] = (
    result["streetlights"]["SL1"]["communication_status"]
    == "COMMUNICATION FAILURE"
)

checks["Previous visual fault records cleared"] = (
    not manager.active_visual_faults
)

checks["Scene closure references previous scene"] = (
    len(result["new_events"]) == 1
    and result["new_events"][0]["scene_id"] == 1
)


# TEST 11: New scene baseline established

result = process_frame(
    240,
    communication_failed=True,
    scene_id=2
)

record_result("TEST 11: NEW SCENE BASELINE READY", result)

checks["No duplicate communication fault"] = (
    len(result["new_events"]) == 0
)

checks["New scene visual status normal"] = (
    result["streetlights"]["SL1"]["visual_status"]
    == "NORMAL"
)


# TEST 12: Final communication recovery

result = process_frame(
    264,
    scene_id=2
)

record_result("TEST 12: FINAL RECOVERY", result)

checks["Final communication recovery recorded"] = (
    check_event(
        result,
        "RECOVERY",
        "CONNECTED",
        "COMMUNICATION"
    )
)

checks["No remaining active faults"] = (
    result["summary"]["total_active_faults"] == 0
    and not manager.active_visual_faults
    and not manager.active_communication_faults
)

checks["All six lights healthy at end"] = (
    result["summary"]["healthy_count"] == 6
)


# Verify complete event history

expected_event_types = [

    "FAULT",

    "FAULT_TRANSITION",

    "FAULT_TRANSITION",

    "FAULT_TRANSITION",

    "FAULT",

    "RECOVERY",

    "RECOVERY",

    "FAULT",

    "FAULT",

    "SCENE_ENDED",

    "RECOVERY"
]

actual_event_types = [

    event["event_type"]

    for event in events
]

checks["Correct complete event sequence"] = (
    actual_event_types == expected_event_types
)

checks["No faults on other five streetlights"] = (
    all(
        event["light_id"] == "SL1"
        for event in events
    )
)

checks["Unique sequential event IDs"] = (

    [event["event_id"] for event in events]

    == list(range(1, len(events) + 1))
)


# Final validation

print("\n" + "=" * 75)

print("FINAL FAULT TRANSITION VALIDATION")

print("=" * 75)

for name, passed in checks.items():

    print(
        f"{name}: "
        f"{'PASS' if passed else 'FAIL'}"
    )

passed_checks = sum(checks.values())

total_checks = len(checks)

final_result = (
    "PASS" if all(checks.values()) else "FAIL"
)

print("\nTotal validation checks:", total_checks)

print("Passed checks:", passed_checks)

print("Failed checks:", total_checks - passed_checks)

print("Total unified events:", len(events))

for event_type in [
    "FAULT",
    "FAULT_TRANSITION",
    "RECOVERY",
    "SCENE_ENDED"
]:

    count = sum(
        event["event_type"] == event_type
        for event in events
    )

    print(f"{event_type} events:", count)

print("\nFINAL RESULT:", final_result)


# Save report

report_path = OUTPUT_DIR / (
    "fault_transition_report.json"
)

report = {

    "test_type": "CONTROLLED DETECTOR OUTPUTS",

    "total_checks": total_checks,

    "passed_checks": passed_checks,

    "validation": checks,

    "expected_event_types": expected_event_types,

    "actual_event_types": actual_event_types,

    "events": events,

    "snapshots": snapshots,

    "final_result": final_result
}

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

print("\nFault transition test completed.")

if not all(checks.values()):
    raise SystemExit(1)
