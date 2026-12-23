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
    baseline_ready=True,
    scene_id=1
):

    brightness_faults = brightness_faults or {}

    flickering_lights = flickering_lights or []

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

    for light_id in LIGHT_IDS:

        brightness_status = brightness_faults.get(
            light_id,
            "NORMAL"
        )

        is_flickering = (
            light_id in flickering_lights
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


    return (

        monitoring_result,

        brightness_result,

        flickering_result,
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


# TEST 3: All three nighttime fault types simultaneously

result = process_frame(

    frame_number=72,

    brightness_faults={

        "SL1": "COMPLETE LIGHT FAILURE",

        "SR2": "INSUFFICIENT BRIGHTNESS"
    },

    flickering_lights=["SL2"],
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

checks["Three faulty streetlights"] = (

    result["summary"]["faulty_count"] == 3
)

checks["Three total active faults"] = (

    result["summary"]["total_active_faults"] == 3
)

checks["One critical streetlight"] = (

    result["summary"]["critical_count"] == 1
)

checks["Two warning streetlights"] = (

    result["summary"]["warning_count"] == 2
)

checks["Three healthy streetlights"] = (

    result["summary"]["healthy_count"] == 3
)

checks["Correct individual fault counts"] = (

    result["summary"]["fault_counts"] == {

        "COMPLETE LIGHT FAILURE": 1,

        "INSUFFICIENT BRIGHTNESS": 1,

        "FLICKERING": 1,

    }
)

checks["Three fault events generated"] = (

    len(result["new_events"]) == 3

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

    and len(manager.events) == 3
)

checks["All three active faults retained"] = (

    result["summary"]["total_active_faults"] == 3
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


# TEST 6: Complete recovery

result = process_frame(
    frame_number=180
)

print_result(
    "TEST 6: COMPLETE RECOVERY",
    result
)

snapshots["complete_recovery"] = result

checks["All six lights healthy after recovery"] = (

    result["summary"]["healthy_count"] == 6
)

checks["No remaining active faults"] = (

    result["summary"]["total_active_faults"] == 0
)

checks["Three recovery events generated"] = (

    len(result["new_events"]) == 3

    and all(

        event["event_type"] == "RECOVERY"

        for event in result["new_events"]
    )
)

checks["Active visual fault records cleared"] = (

    len(manager.active_visual_faults) == 0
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

checks["Exactly three fault events"] = (

    len(fault_events) == 3
)

checks["Exactly three recovery events"] = (

    len(recovery_events) == 3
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
