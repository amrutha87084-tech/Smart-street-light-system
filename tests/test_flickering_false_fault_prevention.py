import cv2
import json

from pathlib import Path

from detection.streetlight_monitor import StreetlightMonitor
from detection.fault_confirmation import FaultConfirmation
from detection.flickering_detection import FlickeringDetector
from detection.scene_calibration import get_scene_for_frame


VIDEO_DIR = Path("input_videos")

CALIBRATION_DIR = Path(
    "data/streetlight_calibrations/scenes"
)

OUTPUT_DIR = Path(
    "output/streetlight_tests/flickering_false_fault_prevention"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


LIGHT_IDS = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]


TEST_CASES = [

    {
        "video": "empty_road.mp4",
        "expected_events": []
    },

    {
        "video": "low_traffic.mp4",
        "expected_events": []
    },

    {
        "video": "high_to_medium_traffic.mp4",
        "expected_events": []
    },

    {
        "video": "cctv_road.mp4",
        "expected_events": []
    },

    {
        "video": "Complete_light_failure.mp4",
        "expected_events": [
            (
                "SL1",
                "FAULT",
                "COMPLETE LIGHT FAILURE"
            )
        ]
    },

    {
        "video": "Insufficient_brightness.mp4",
        "expected_events": [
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
        ]
    }
]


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


    # Initialize monitoring modules

    monitor = StreetlightMonitor(
        calibration=calibration["scenes"][0]["lights"],
        fps=fps,
        baseline_duration=0.5
    )

    brightness_confirmation = FaultConfirmation(
        fps=fps,
        failure_duration=0.5,
        dimming_duration=1.0,
        recovery_duration=0.5
    )

    flickering_detector = FlickeringDetector(
        fps=fps,
        low_threshold=0.60,
        high_threshold=0.80,
        observation_window=3.0,
        minimum_cycles=3,
        minimum_state_duration=0.08,
        maximum_low_duration=0.5,
        recovery_duration=1.0
    )


    # Initialize test records

    frame_number = 0

    processed_scenes = set()

    baseline_scenes = set()

    flickering_events = []

    brightness_events = []

    maximum_cycles = {
        light_id: 0 for light_id in LIGHT_IDS
    }

    confirmed_flickering_frames = {
        light_id: 0 for light_id in LIGHT_IDS
    }

    final_flickering_status = {}

    final_brightness_status = {}


    try:

        while True:

            ret, frame = cap.read()

            if not ret:

                break


            scene = get_scene_for_frame(
                calibration,
                frame_number
            )

            if scene is None:

                raise ValueError(
                    f"No calibration for frame {frame_number}"
                )


            # Reset monitoring when camera changes

            scene_changed = monitor.switch_scene(
                scene
            )

            processed_scenes.add(
                scene["scene_id"]
            )

            if scene_changed:

                print(
                    "\nMonitoring scene:",
                    scene["scene_id"]
                )

                print(
                    "Start frame:",
                    frame_number
                )


            # Measure brightness

            monitoring_result = monitor.process_frame(
                frame
            )

            if monitoring_result["baseline_ready"]:

                baseline_scenes.add(
                    scene["scene_id"]
                )


            # Check sustained brightness faults

            brightness_result = (
                brightness_confirmation.update(
                    monitoring_result,
                    frame_number
                )
            )


            # Check flickering faults

            flickering_result = (
                flickering_detector.update(
                    monitoring_result,
                    frame_number
                )
            )


            final_brightness_status = (
                brightness_result[
                    "confirmed_status"
                ].copy()
            )


            # Record individual streetlight results

            for light_id in LIGHT_IDS:

                light_result = flickering_result[
                    "streetlights"
                ][light_id]

                maximum_cycles[light_id] = max(

                    maximum_cycles[light_id],

                    light_result["completed_cycles"]
                )

                final_flickering_status[light_id] = (
                    light_result["status"]
                )

                if light_result["confirmed"]:

                    confirmed_flickering_frames[
                        light_id
                    ] += 1


            # Collect all flickering events

            for event in flickering_result["new_events"]:

                flickering_events.append(event)

                print("\nFLICKERING EVENT")

                print(
                    "Streetlight:",
                    event["light_id"]
                )

                print(
                    "Status:",
                    event["status"]
                )

                print(
                    "Time:",
                    event["time_seconds"]
                )


            # Collect sustained brightness events

            for event in brightness_result["new_events"]:

                brightness_events.append(event)

                print("\nBRIGHTNESS EVENT")

                print(
                    "Streetlight:",
                    event["light_id"]
                )

                print(
                    "Event type:",
                    event["event_type"]
                )

                print(
                    "Status:",
                    event["status"]
                )

                print(
                    "Time:",
                    event["time_seconds"]
                )


            frame_number += 1


    finally:

        cap.release()


    # Compare actual brightness events with expectations

    actual_events = [

        (
            event["light_id"],
            event["event_type"],
            event["status"]
        )

        for event in brightness_events
    ]


    # Validate test results

    checks = {

        "All frames processed":

            frame_number == calibration["total_frames"],

        "All scenes processed":

            len(processed_scenes)
            == calibration["total_scenes"],

        "Baseline established for every scene":

            baseline_scenes == processed_scenes,

        "No incorrect flickering events":

            len(flickering_events) == 0,

        "No confirmed flickering frames":

            all(
                count == 0
                for count in
                confirmed_flickering_frames.values()
            ),

        "Expected brightness events preserved":

            actual_events
            == test_case["expected_events"],

        "All lights free from flickering at end":

            all(

                final_flickering_status.get(light_id)
                == "NO FLICKERING"

                for light_id in LIGHT_IDS
            )
    }


    print("\nINDIVIDUAL STREETLIGHT RESULTS")
    print("-" * 75)

    for light_id in LIGHT_IDS:

        print(
            f"{light_id}: "
            f"Maximum cycles={maximum_cycles[light_id]}, "
            f"Flickering frames="
            f"{confirmed_flickering_frames[light_id]}, "
            f"Flickering status="
            f"{final_flickering_status.get(light_id)}, "
            f"Brightness status="
            f"{final_brightness_status.get(light_id)}"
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

    print(
        "Total scenes:",
        len(processed_scenes)
    )

    print(
        "Flickering events:",
        len(flickering_events)
    )

    print(
        "Brightness events:",
        len(brightness_events)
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

        "maximum_cycles": maximum_cycles,

        "confirmed_flickering_frames":
            confirmed_flickering_frames,

        "flickering_events": flickering_events,

        "brightness_events": brightness_events,

        "final_flickering_status":
            final_flickering_status,

        "final_brightness_status":
            final_brightness_status,

        "validation": checks,

        "passed": passed
    }


# Run all six regression tests

print("\nFLICKERING FALSE FAULT PREVENTION TEST")
print("=" * 75)

results = []


for test_case in TEST_CASES:

    result = test_video(test_case)

    results.append(result)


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

total_flickering_events = sum(

    len(result["flickering_events"])

    for result in results
)

total_brightness_events = sum(

    len(result["brightness_events"])

    for result in results
)


print("\n" + "=" * 75)
print("OVERALL FALSE FAULT PREVENTION SUMMARY")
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
    "Incorrect flickering events:",
    total_flickering_events
)

print(
    "Preserved brightness events:",
    total_brightness_events
)


overall_passed = (

    failed_videos == 0

    and total_flickering_events == 0

    and total_frames == 1817

    and total_scenes == 8

    and total_brightness_events == 3
)


final_result = (

    "PASS"

    if overall_passed

    else "FAIL"
)


print("\nFINAL RESULT:", final_result)


# Save final test report

report_path = OUTPUT_DIR / (
    "flickering_false_fault_report.json"
)

report = {

    "total_videos": len(results),

    "passed_videos": passed_videos,

    "failed_videos": failed_videos,

    "total_frames": total_frames,

    "total_scenes": total_scenes,

    "total_flickering_events":
        total_flickering_events,

    "total_brightness_events":
        total_brightness_events,

    "video_results": results,

    "final_result": final_result
}


with open(
    report_path,
    "w",
    encoding="utf-8"
) as file:

    json.dump(report, file, indent=4)


print("\nReport saved:", report_path)

print("\nFlickering false fault prevention test completed.")

if not overall_passed:
    raise SystemExit(1)
