import json

from pathlib import Path

from detection.combined_fault_manager import CombinedFaultManager


FPS = 24

LIGHT_IDS = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]

OUTPUT_DIR = Path(
    "output/streetlight_tests/combined_fault_manager"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

manager = CombinedFaultManager(fps=FPS)


# Create controlled detector outputs

def create_detector_results(
    frame_number,
    brightness_faults=None,
    flickering_lights=None,
    communication_failures=None,
    baseline_ready=True,
    scene_id=1
):

    brightness_faults = brightness_faults or {}

    flickering_lights = flickering_lights or []

    communication_failures = (
        communication_failures or []
    )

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

        brightness_status = brightness_faults.get(
            light_id,
            "NORMAL"
        )

        is_flickering = (
            light_id in flickering_lights
        )

        communication_failed = (
            light_id in communication_failures
        )


        # Controlled brightness measurements

        baseline = 100.0

        measured = 100.0

        if brightness_status == "COMPLETE LIGHT FAILURE":

            measured = 5.0

        elif brightness_status == "INSUFFICIENT BRIGHTNESS":

            measured = 50.0

        elif is_flickering:

            measured = 30.0


        monitoring_result[
            "brightness_readings"
        ][light_id] = measured

        monitoring_result[
            "baseline_brightness"
        ][light_id] = (
            baseline if baseline_ready else None
        )

        monitoring_result[
            "brightness_reduction"
        ][light_id] = (

            round(
                (baseline - measured)
                / baseline * 100,
                2
            )

            if baseline_ready else None
        )


        brightness_result[
            "confirmed_status"
        ][light_id] = (

            brightness_status

            if baseline_ready

            else "MONITORING"
        )


        # Controlled flickering results

        flickering_result[
            "streetlights"
        ][light_id] = {

            "confirmed": is_flickering,

            "status": (

                "FLICKERING"

                if is_flickering

                else "NO FLICKERING"
            ),

            "frequency_hz": (

                2.0 if is_flickering else None
            )
        }


        # Controlled communication results

        communication_status = (

            "COMMUNICATION FAILURE"

            if communication_failed

            else "CONNECTED"
        )

        communication_result[
            "streetlights"
        ][light_id] = {

            "status": communication_status,

            "display_status": communication_status,

            "communication_failure":
                communication_failed,

            "last_heartbeat_frame": (

                max(0, frame_number - 48)

                if communication_failed

                else frame_number
            ),

            "seconds_since_heartbeat": (

                2.0

                if communication_failed

                else 0.0
            ),

            "received_heartbeats": (

                5 if communication_failed else 10
            )
        }


    return (

        monitoring_result,

        brightness_result,

        flickering_result,

        communication_result
    )


# Update combined fault manager

def process_frame(
    frame_number,
    **kwargs
):

    results = create_detector_results(
        frame_number,
        **kwargs
    )

    return manager.update(

        monitoring_result=results[0],

        brightness_result=results[1],

        flickering_result=results[2],

        communication_result=results[3],

        frame_number=frame_number
    )


# Print combined monitoring results

def print_result(title, result):

    print("\n" + "=" * 75)

    print(title)

    print("=" * 75)


    for light_id, light in (
        result["streetlights"].items()
    ):

        print(

            f"{light_id} | "

            f"Visual: {light['visual_status']} | "

            f"Communication: "
            f"{light['communication_status']} | "

            f"Severity: {light['severity']} | "

            f"Faults: {light['fault_count']}"
        )


    print("\nSUMMARY")

    for key, value in result["summary"].items():

        print(f"{key}: {value}")


    print("\nNEW EVENTS")

    for event in result["new_events"]:

        print(

            f"{event['event_id']} | "

            f"{event['light_id']} | "

            f"{event['category']} | "

            f"{event['event_type']} | "

            f"{event['status']}"
        )


# Initialize validation

checks = {}

snapshots = {}


# TEST 1: Baseline calibration

result = process_frame(

    frame_number=0,

    baseline_ready=False
)

print_result(
    "TEST 1: BASELINE CALIBRATION",
    result
)

snapshots["calibration"] = result

checks["All six lights calibrating"] = (

    result["summary"]["monitoring_count"] == 6

    and all(

        light["visual_status"] == "CALIBRATING"

        for light in result["streetlights"].values()
    )
)

checks["No faults during calibration"] = (

    result["summary"]["total_active_faults"] == 0

    and len(result["new_events"]) == 0
)


# TEST 2: Normal streetlight operation

result = process_frame(
    frame_number=24
)

print_result(
    "TEST 2: NORMAL OPERATION",
    result
)

snapshots["normal"] = result

checks["All six lights healthy"] = (

    result["summary"]["healthy_count"] == 6
)

checks["No faults during normal operation"] = (

    result["summary"]["total_active_faults"] == 0

    and len(result["new_events"]) == 0
)


# TEST 3: All four fault types simultaneously

result = process_frame(

    frame_number=72,

    brightness_faults={

        "SL1": "COMPLETE LIGHT FAILURE",

        "SR2": "INSUFFICIENT BRIGHTNESS"
    },

    flickering_lights=["SL2"],

    communication_failures=["SL2", "SR1"]
)

print_result(
    "TEST 3: SIMULTANEOUS FAULTS",
    result
)

snapshots["simultaneous_faults"] = result

checks["Complete light failure identified"] = (

    result["streetlights"]["SL1"]["visual_status"]

    == "COMPLETE LIGHT FAILURE"
)

checks["Insufficient brightness identified"] = (

    result["streetlights"]["SR2"]["visual_status"]

    == "INSUFFICIENT BRIGHTNESS"
)

checks["Flickering identified"] = (

    result["streetlights"]["SL2"]["visual_status"]

    == "FLICKERING"
)

checks["Communication failure identified"] = (

    result["streetlights"]["SR1"][
        "communication_status"
    ]

    == "COMMUNICATION FAILURE"
)

checks["Two faults preserved on SL2"] = (

    set(

        result["streetlights"]["SL2"][
            "active_faults"
        ]

    ) == {

        "FLICKERING",

        "COMMUNICATION FAILURE"
    }
)

checks["Four faulty streetlights"] = (

    result["summary"]["faulty_count"] == 4
)

checks["Five total active faults"] = (

    result["summary"]["total_active_faults"] == 5
)

checks["Three critical streetlights"] = (

    result["summary"]["critical_count"] == 3
)

checks["One warning streetlight"] = (

    result["summary"]["warning_count"] == 1
)

checks["Two healthy streetlights"] = (

    result["summary"]["healthy_count"] == 2
)

checks["Correct individual fault counts"] = (

    result["summary"]["fault_counts"] == {

        "COMPLETE LIGHT FAILURE": 1,

        "INSUFFICIENT BRIGHTNESS": 1,

        "FLICKERING": 1,

        "COMMUNICATION FAILURE": 2
    }
)

checks["Five fault events generated"] = (

    len(result["new_events"]) == 5

    and all(

        event["event_type"] == "FAULT"

        for event in result["new_events"]
    )
)


# TEST 4: Repeated frames with unchanged faults

duplicate_events = []

for frame_number in range(73, 97):

    result = process_frame(

        frame_number=frame_number,

        brightness_faults={

            "SL1": "COMPLETE LIGHT FAILURE",

            "SR2": "INSUFFICIENT BRIGHTNESS"
        },

        flickering_lights=["SL2"],

        communication_failures=["SL2", "SR1"]
    )

    duplicate_events.extend(
        result["new_events"]
    )


print_result(
    "TEST 4: DUPLICATE EVENT PREVENTION",
    result
)

snapshots["unchanged_faults"] = result

checks["No duplicate fault events"] = (

    len(duplicate_events) == 0

    and len(manager.events) == 5
)

checks["All five active faults retained"] = (

    result["summary"]["total_active_faults"] == 5
)


# TEST 5: Visual fault priority

priority_manager = CombinedFaultManager(
    fps=FPS
)

checks["Complete failure overrides flickering"] = (

    priority_manager.classify_visual_status(

        baseline_ready=True,

        brightness_status="COMPLETE LIGHT FAILURE",

        flickering_confirmed=True

    ) == "COMPLETE LIGHT FAILURE"
)

checks["Flickering overrides dimming"] = (

    priority_manager.classify_visual_status(

        baseline_ready=True,

        brightness_status="INSUFFICIENT BRIGHTNESS",

        flickering_confirmed=True

    ) == "FLICKERING"
)

checks["Calibration overrides visual classification"] = (

    priority_manager.classify_visual_status(

        baseline_ready=False,

        brightness_status="COMPLETE LIGHT FAILURE",

        flickering_confirmed=True

    ) == "CALIBRATING"
)


# TEST 6: Independent communication recovery

result = process_frame(

    frame_number=120,

    brightness_faults={

        "SL1": "COMPLETE LIGHT FAILURE",

        "SR2": "INSUFFICIENT BRIGHTNESS"
    },

    flickering_lights=["SL2"],

    communication_failures=["SR1"]
)

print_result(
    "TEST 6: INDEPENDENT COMMUNICATION RECOVERY",
    result
)

snapshots["partial_recovery"] = result

checks["SL2 communication recovered"] = (

    result["streetlights"]["SL2"][
        "communication_status"
    ] == "CONNECTED"
)

checks["SL2 flickering remains active"] = (

    result["streetlights"]["SL2"][
        "visual_status"
    ] == "FLICKERING"
)

checks["Four active faults after partial recovery"] = (

    result["summary"]["total_active_faults"] == 4
)

checks["Only communication recovery recorded"] = (

    len(result["new_events"]) == 1

    and result["new_events"][0]["light_id"] == "SL2"

    and result["new_events"][0]["category"]
    == "COMMUNICATION"

    and result["new_events"][0]["event_type"]
    == "RECOVERY"
)


# TEST 7: Complete recovery

result = process_frame(
    frame_number=180
)

print_result(
    "TEST 7: COMPLETE RECOVERY",
    result
)

snapshots["complete_recovery"] = result

checks["All six lights healthy after recovery"] = (

    result["summary"]["healthy_count"] == 6
)

checks["No remaining active faults"] = (

    result["summary"]["total_active_faults"] == 0
)

checks["Four remaining recovery events generated"] = (

    len(result["new_events"]) == 4

    and all(

        event["event_type"] == "RECOVERY"

        for event in result["new_events"]
    )
)

checks["Active visual fault records cleared"] = (

    len(manager.active_visual_faults) == 0
)

checks["Active communication records cleared"] = (

    len(manager.active_communication_faults) == 0
)


# Validate complete event history

fault_events = [

    event for event in manager.events

    if event["event_type"] == "FAULT"
]

recovery_events = [

    event for event in manager.events

    if event["event_type"] == "RECOVERY"
]

checks["Exactly five fault events"] = (

    len(fault_events) == 5
)

checks["Exactly five recovery events"] = (

    len(recovery_events) == 5
)

checks["Unique sequential event IDs"] = (

    [

        event["event_id"]

        for event in manager.events

    ] == list(

        range(1, len(manager.events) + 1)
    )
)


# Final validation summary

print("\n" + "=" * 75)

print("FINAL COMBINED FAULT MANAGER VALIDATION")

print("=" * 75)


for name, passed in checks.items():

    print(

        f"{name}: "

        f"{'PASS' if passed else 'FAIL'}"
    )


passed_checks = sum(checks.values())

total_checks = len(checks)

failed_checks = total_checks - passed_checks

final_result = (

    "PASS"

    if all(checks.values())

    else "FAIL"
)


print("\nTotal validation checks:", total_checks)

print("Passed checks:", passed_checks)

print("Failed checks:", failed_checks)

print("Total fault events:", len(fault_events))

print("Total recovery events:", len(recovery_events))

print("Total unified events:", len(manager.events))

print("\nFINAL RESULT:", final_result)


# Save combined fault test report

report_path = OUTPUT_DIR / (
    "combined_fault_manager_report.json"
)

report = {

    "test_type": "CONTROLLED DETECTOR OUTPUTS",

    "fps": FPS,

    "total_checks": total_checks,

    "passed_checks": passed_checks,

    "failed_checks": failed_checks,

    "validation": checks,

    "snapshots": snapshots,

    "event_history": manager.events,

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

print("\nCombined fault manager test completed.")

if not all(checks.values()):
    raise SystemExit(1)
