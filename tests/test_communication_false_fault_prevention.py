import cv2
import json

from pathlib import Path

from automation.heartbeat_simulation import HeartbeatSimulator
from detection.communication_monitor import CommunicationMonitor
from detection.streetlight_monitor import StreetlightMonitor
from detection.fault_confirmation import FaultConfirmation
from detection.flickering_detection import FlickeringDetector
from detection.scene_calibration import get_scene_for_frame


VIDEO_DIR = Path("input_videos")

CALIBRATION_DIR = Path(
    "data/streetlight_calibrations/scenes"
)

OUTPUT_DIR = Path(
    "output/streetlight_tests/communication_false_fault_prevention"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


LIGHT_IDS = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]


TEST_CASES = [

    {
        "video": "empty_road.mp4",
        "brightness_events": [],
        "flickering_events": []
    },

    {
        "video": "low_traffic.mp4",
        "brightness_events": [],
        "flickering_events": []
    },

    {
        "video": "high_to_medium_traffic.mp4",
        "brightness_events": [],
        "flickering_events": []
    },

    {
        "video": "cctv_road.mp4",
        "brightness_events": [],
        "flickering_events": []
    },

    {
        "video": "Complete_light_failure.mp4",
        "brightness_events": [
            (
                "SL1",
                "FAULT",
                "COMPLETE LIGHT FAILURE"
            )
        ],
        "flickering_events": []
    },

    {
        "video": "Insufficient_brightness.mp4",
        "brightness_events": [
            (
                "SR2",
                "FAULT",
                "INSUFFICIENT BRIGHTNESS"
            ),
            (
                "SR2",
                "RECOVERY",
                "NORMAL"
            )
        ],
        "flickering_events": []
    },

    {
        "video": "Flickering.mp4",
        "brightness_events": [],
        "flickering_events": [
            (
                "SL2",
                "FAULT",
                "FLICKERING"
            ),
            (
                "SL2",
                "RECOVERY",
                "NORMAL"
            )
        ]
    }
]


# Convert events into comparable records

def simplify_events(events):

    return [

        (
            event["light_id"],
            event["event_type"],
            event["status"]
        )

        for event in events
    ]


# Test individual video

def test_video(test_case):

    video_name = test_case["video"]

    video_path = VIDEO_DIR / video_name

    calibration_path = CALIBRATION_DIR / (
        Path(video_name).stem + ".json"
    )


    print("\n" + "=" * 75)

    print("TESTING:", video_name)

    print("=" * 75)


    if not video_path.exists():

        raise FileNotFoundError(video_path)


    if not calibration_path.exists():

        raise FileNotFoundError(calibration_path)


    # Load scene calibration

    with open(
        calibration_path,
        "r",
        encoding="utf-8"
    ) as file:

        calibration = json.load(file)


    # Open video

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():

        raise ValueError(
            f"Unable to open {video_name}"
        )


    fps = cap.get(cv2.CAP_PROP_FPS)

    if fps <= 0:

        fps = 25


    # Initialize visual monitoring

    streetlight_monitor = StreetlightMonitor(

        calibration=calibration["scenes"][0]["lights"],

        fps=fps,

        baseline_duration=0.5
    )


    brightness_confirmation = FaultConfirmation(
        fps=fps
    )


    flickering_detector = FlickeringDetector(
        fps=fps
    )


    # Initialize virtual heartbeat generation

    simulator = HeartbeatSimulator(

        fps=fps,

        heartbeat_interval=0.5
    )


    # No communication failures are injected


    communication_monitor = CommunicationMonitor(

        fps=fps,

        heartbeat_interval=0.5,

        timeout=1.5,

        recovery_heartbeats=2
    )


    # Initialize test records

    frame_number = 0

    processed_scenes = set()

    baseline_scenes = set()

    brightness_events = []

    flickering_events = []

    communication_events = []

    final_communication_status = {}

    final_brightness_status = {}

    final_flickering_status = {}


    communication_failure_frames = {

        light_id: 0

        for light_id in LIGHT_IDS
    }


    disconnected_frames = {

        light_id: 0

        for light_id in LIGHT_IDS
    }


    try:

        while True:

            ret, frame = cap.read()

            if not ret:

                break


            # Find the current scene

            scene = get_scene_for_frame(

                calibration,

                frame_number
            )


            if scene is None:

                raise ValueError(

                    f"No calibration for frame "
                    f"{frame_number}"
                )


            # Update visual monitoring calibration

            scene_changed = (
                streetlight_monitor.switch_scene(
                    scene
                )
            )


            processed_scenes.add(
                scene["scene_id"]
            )


            if scene_changed:

                print(

                    f"\nMonitoring scene: "
                    f"{scene['scene_id']}"
                )

                print(
                    "Start frame:",
                    frame_number
                )


            # Measure visible brightness

            monitoring_result = (
                streetlight_monitor.process_frame(
                    frame
                )
            )


            if monitoring_result["baseline_ready"]:

                baseline_scenes.add(
                    scene["scene_id"]
                )


            # Detect sustained brightness faults

            brightness_result = (
                brightness_confirmation.update(

                    monitoring_result,

                    frame_number
                )
            )


            # Detect flickering faults

            flickering_result = (
                flickering_detector.update(

                    monitoring_result,

                    frame_number
                )
            )


            # Generate normal heartbeat signals

            heartbeat_result = simulator.generate(
                frame_number
            )


            # Monitor communication independently

            communication_result = (
                communication_monitor.update(

                    frame_number=frame_number,

                    received_heartbeats=heartbeat_result[
                        "received_heartbeats"
                    ]
                )
            )


            # Collect brightness events

            for event in brightness_result["new_events"]:

                brightness_events.append(event)

                print(

                    "\nBRIGHTNESS EVENT:",

                    event["light_id"],

                    event["status"],

                    f"Time={event['time_seconds']}s"
                )


            # Collect flickering events

            for event in flickering_result["new_events"]:

                flickering_events.append(event)

                print(

                    "\nFLICKERING EVENT:",

                    event["light_id"],

                    event["status"],

                    f"Time={event['time_seconds']}s"
                )


            # Collect communication events

            for event in communication_result["new_events"]:

                communication_events.append(event)

                print(

                    "\nCOMMUNICATION EVENT:",

                    event["light_id"],

                    event["status"],

                    f"Time={event['time_seconds']}s"
                )


            # Record each streetlight's status

            for light_id in LIGHT_IDS:

                communication_state = (
                    communication_result[
                        "streetlights"
                    ][light_id]
                )


                final_communication_status[light_id] = (
                    communication_state["status"]
                )


                final_brightness_status[light_id] = (
                    brightness_result[
                        "confirmed_status"
                    ][light_id]
                )


                final_flickering_status[light_id] = (
                    flickering_result[
                        "streetlights"
                    ][light_id]["status"]
                )


                if communication_state[
                    "communication_failure"
                ]:

                    communication_failure_frames[
                        light_id
                    ] += 1


                if communication_state[
                    "status"
                ] != "CONNECTED":

                    disconnected_frames[
                        light_id
                    ] += 1


            frame_number += 1


    finally:

        cap.release()


    # Obtain heartbeat statistics

    statistics = simulator.get_statistics()


    expected_heartbeat_rounds = len(

        range(

            0,

            frame_number,

            simulator.heartbeat_frames
        )
    )


    expected_heartbeats = (

        expected_heartbeat_rounds

        * len(LIGHT_IDS)
    )


    # Validate results

    checks = {

        "All frames processed":

            frame_number
            == calibration["total_frames"],


        "All scenes processed":

            len(processed_scenes)
            == calibration["total_scenes"],


        "Baseline established for every scene":

            baseline_scenes == processed_scenes,


        "No incorrect communication events":

            len(communication_events) == 0,


        "No communication failure frames":

            all(

                count == 0

                for count in
                communication_failure_frames.values()
            ),


        "All lights connected throughout video":

            all(

                count == 0

                for count in
                disconnected_frames.values()
            ),


        "No missing heartbeat signals":

            statistics["total_missed"] == 0,


        "Correct heartbeat count":

            statistics["total_sent"]
            == expected_heartbeats,


        "Expected brightness events preserved":

            simplify_events(brightness_events)
            == test_case["brightness_events"],


        "Expected flickering events preserved":

            simplify_events(flickering_events)
            == test_case["flickering_events"],


        "All lights connected at end":

            all(

                final_communication_status.get(light_id)
                == "CONNECTED"

                for light_id in LIGHT_IDS
            )
    }


    print("\nINDIVIDUAL STREETLIGHT RESULTS")

    print("-" * 75)


    for light_id in LIGHT_IDS:

        print(

            f"{light_id}: "

            f"Communication="
            f"{final_communication_status.get(light_id)} | "

            f"Brightness="
            f"{final_brightness_status.get(light_id)} | "

            f"Flickering="
            f"{final_flickering_status.get(light_id)} | "

            f"Missing heartbeats="
            f"{statistics['missed_heartbeats'][light_id]}"
        )


    print("\nVIDEO VALIDATION")

    print("-" * 75)


    for name, passed in checks.items():

        print(

            f"{name}: "

            f"{'PASS' if passed else 'FAIL'}"
        )


    passed = all(checks.values())


    print("\nTotal frames:", frame_number)

    print("Total scenes:", len(processed_scenes))

    print(

        "Received heartbeats:",

        statistics["total_sent"]
    )

    print(

        "Missing heartbeats:",

        statistics["total_missed"]
    )

    print(

        "Brightness events:",

        len(brightness_events)
    )

    print(

        "Flickering events:",

        len(flickering_events)
    )

    print(

        "Communication events:",

        len(communication_events)
    )

    print(

        "VIDEO RESULT:",

        "PASS" if passed else "FAIL"
    )


    return {

        "video": video_name,

        "fps": fps,

        "total_frames": frame_number,

        "total_scenes": len(processed_scenes),

        "heartbeat_statistics": statistics,

        "brightness_events": brightness_events,

        "flickering_events": flickering_events,

        "communication_events": communication_events,

        "communication_failure_frames":
            communication_failure_frames,

        "disconnected_frames":
            disconnected_frames,

        "final_communication_status":
            final_communication_status,

        "final_brightness_status":
            final_brightness_status,

        "final_flickering_status":
            final_flickering_status,

        "validation": checks,

        "passed": passed
    }


# Run all seven video tests

print("\nCOMMUNICATION FALSE FAULT PREVENTION TEST")

print("=" * 75)

print("Communication failure injection: DISABLED")

print("Visual fault monitoring: ENABLED")


results = []


for test_case in TEST_CASES:

    results.append(
        test_video(test_case)
    )


# Calculate overall results

passed_videos = sum(

    result["passed"]

    for result in results
)


failed_videos = len(results) - passed_videos


total_frames = sum(

    result["total_frames"]

    for result in results
)


total_scenes = sum(

    result["total_scenes"]

    for result in results
)


total_brightness_events = sum(

    len(result["brightness_events"])

    for result in results
)


total_flickering_events = sum(

    len(result["flickering_events"])

    for result in results
)


total_communication_events = sum(

    len(result["communication_events"])

    for result in results
)


total_received_heartbeats = sum(

    result["heartbeat_statistics"]["total_sent"]

    for result in results
)


total_missing_heartbeats = sum(

    result["heartbeat_statistics"]["total_missed"]

    for result in results
)


total_checks = sum(

    len(result["validation"])

    for result in results
)


passed_checks = sum(

    sum(result["validation"].values())

    for result in results
)


print("\n" + "=" * 75)

print("OVERALL COMMUNICATION FALSE FAULT SUMMARY")

print("=" * 75)


for result in results:

    print(

        f"{result['video']}: "

        f"{'PASS' if result['passed'] else 'FAIL'}"
    )


print("\nTotal videos:", len(results))

print("Passed videos:", passed_videos)

print("Failed videos:", failed_videos)

print("Total processed frames:", total_frames)

print("Total processed scenes:", total_scenes)

print(

    "Total brightness measurements:",

    total_frames * len(LIGHT_IDS)
)

print(

    "Total received heartbeats:",

    total_received_heartbeats
)

print(

    "Total missing heartbeats:",

    total_missing_heartbeats
)

print(

    "Preserved brightness events:",

    total_brightness_events
)

print(

    "Preserved flickering events:",

    total_flickering_events
)

print(

    "Incorrect communication events:",

    total_communication_events
)

print("Total validation checks:", total_checks)

print("Passed validation checks:", passed_checks)


overall_passed = (

    failed_videos == 0

    and total_frames == 2057

    and total_scenes == 9

    and total_brightness_events == 3

    and total_flickering_events == 2

    and total_communication_events == 0

    and total_missing_heartbeats == 0
)


final_result = (

    "PASS"

    if overall_passed

    else "FAIL"
)


print("\nFINAL RESULT:", final_result)


# Save final JSON report

report_path = OUTPUT_DIR / (
    "communication_false_fault_report.json"
)


report = {

    "total_videos": len(results),

    "passed_videos": passed_videos,

    "failed_videos": failed_videos,

    "total_frames": total_frames,

    "total_scenes": total_scenes,

    "total_received_heartbeats":
        total_received_heartbeats,

    "total_missing_heartbeats":
        total_missing_heartbeats,

    "total_brightness_events":
        total_brightness_events,

    "total_flickering_events":
        total_flickering_events,

    "total_communication_events":
        total_communication_events,

    "total_checks": total_checks,

    "passed_checks": passed_checks,

    "video_results": results,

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

print(
    "\nCommunication false fault prevention "
    "test completed."
)

if not overall_passed:
    raise SystemExit(1)
