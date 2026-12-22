import cv2
import json

from pathlib import Path

from detection.streetlight_monitor import (
    StreetlightMonitor
)

from detection.scene_calibration import (
    get_scene_for_frame
)

from detection.fault_confirmation import (
    FaultConfirmation
)


VIDEO_DIR = Path("input_videos")

CALIBRATION_DIR = Path(
    "data/streetlight_calibrations/scenes"
)

OUTPUT_DIR = Path(
    "output/streetlight_tests/false_fault_prevention"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


VIDEO_NAMES = [

    "empty_road.mp4",

    "low_traffic.mp4",

    "high_to_medium_traffic.mp4",

    "cctv_road.mp4"
]


all_video_results = []

all_fault_events = []

total_processed_frames = 0

total_processed_scenes = 0


def test_video(video_name):

    video_path = VIDEO_DIR / video_name

    calibration_path = CALIBRATION_DIR / (
        f"{video_path.stem}.json"
    )

    print("\n" + "=" * 75)
    print("TESTING:", video_name)
    print("=" * 75)

    with open(
        calibration_path,
        "r",
        encoding="utf-8"
    ) as file:

        calibration = json.load(file)

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():

        raise ValueError(
            f"Unable to open {video_name}"
        )

    fps = cap.get(cv2.CAP_PROP_FPS)

    if fps <= 0:

        fps = 25

    monitor = StreetlightMonitor(
        calibration["scenes"][0]["lights"],
        fps=fps,
        baseline_duration=0.5
    )

    confirmation = FaultConfirmation(
        fps=fps,
        failure_duration=0.5,
        dimming_duration=1.0,
        recovery_duration=0.5
    )

    frame_number = 0

    scene_count = 0

    video_events = []

    scene_results = {}

    print("FPS:", fps)

    print(
        "Expected scenes:",
        calibration["total_scenes"]
    )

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
                    f"No calibration for frame "
                    f"{frame_number}"
                )

            changed = monitor.switch_scene(scene)

            scene_id = scene["scene_id"]

            if changed:

                scene_count += 1

                scene_results[scene_id] = {

                    "processed_frames": 0,

                    "baseline_ready": False,

                    "baseline_brightness": {},

                    "maximum_reduction": {
                        light_id: 0.0
                        for light_id in monitor.light_ids
                    },

                    "raw_failure_frames": {
                        light_id: 0
                        for light_id in monitor.light_ids
                    },

                    "raw_dimming_frames": {
                        light_id: 0
                        for light_id in monitor.light_ids
                    },

                    "final_status": {}
                }

                print("\nNEW SCENE:", scene_id)

                print(
                    "Start frame:",
                    frame_number
                )

            monitoring_result = (
                monitor.process_frame(frame)
            )

            fault_result = confirmation.update(
                monitoring_result,
                frame_number
            )

            current_scene = scene_results[scene_id]

            current_scene["processed_frames"] += 1

            if (
                monitoring_result["baseline_ready"]
                and not current_scene["baseline_ready"]
            ):

                current_scene["baseline_ready"] = True

                current_scene["baseline_brightness"] = (
                    monitoring_result[
                        "baseline_brightness"
                    ].copy()
                )

                print("\nBASELINE ESTABLISHED")

                for light_id, baseline in (
                    current_scene[
                        "baseline_brightness"
                    ].items()
                ):

                    print(
                        f"{light_id}: {baseline:.2f}"
                    )

            for light_id in monitor.light_ids:

                reduction = monitoring_result[
                    "brightness_reduction"
                ][light_id]

                raw_status = monitoring_result[
                    "light_status"
                ][light_id]

                if reduction is not None:

                    current_scene[
                        "maximum_reduction"
                    ][light_id] = max(

                        current_scene[
                            "maximum_reduction"
                        ][light_id],

                        reduction
                    )

                if raw_status == "POSSIBLE LIGHT FAILURE":

                    current_scene[
                        "raw_failure_frames"
                    ][light_id] += 1

                elif raw_status == "POSSIBLE DIMMING":

                    current_scene[
                        "raw_dimming_frames"
                    ][light_id] += 1

            current_scene["final_status"] = (
                fault_result[
                    "confirmed_status"
                ].copy()
            )

            for event in fault_result["new_events"]:

                event_record = {

                    "video_name": video_name,

                    **event
                }

                video_events.append(event_record)

                print("\nEVENT DETECTED")

                print("Light:", event["light_id"])

                print("Status:", event["status"])

                print(
                    "Frame:",
                    event["confirmed_frame"]
                )

                print(
                    "Reduction:",
                    event["reduction"]
                )

                visual = monitor.draw_monitoring_positions(
                    frame
                )

                x1, y1, x2, y2 = (
                    monitor.get_light_regions(frame)[
                        event["light_id"]
                    ]
                )

                cv2.rectangle(
                    visual,
                    (x1, y1),
                    (x2, y2),
                    (0, 0, 255),
                    3
                )

                output_path = OUTPUT_DIR / (

                    f"{video_path.stem}_"

                    f"scene_{scene_id}_"

                    f"{event['light_id']}_"

                    f"frame_{frame_number}.jpg"
                )

                cv2.imwrite(
                    str(output_path),
                    visual
                )

            frame_number += 1

    finally:

        cap.release()

    fault_events = [

        event for event in video_events

        if event["event_type"] == "FAULT"
    ]

    all_baselines_ready = (

        scene_count > 0

        and all(

            result["baseline_ready"]

            for result in scene_results.values()
        )
    )

    all_final_statuses_normal = (

        scene_count > 0

        and all(

            status == "NORMAL"

            for result in scene_results.values()

            for status in result["final_status"].values()
        )
    )

    print("\nSCENE-WISE MONITORING RESULTS")
    print("-" * 75)

    for scene_id, result in scene_results.items():

        print("\nScene:", scene_id)

        print(
            "Processed frames:",
            result["processed_frames"]
        )

        print(
            "Baseline ready:",
            result["baseline_ready"]
        )

        for light_id in monitor.light_ids:

            print(

                f"{light_id}: "

                f"Max reduction="
                f"{result['maximum_reduction'][light_id]:.2f}%, "

                f"Raw failures="
                f"{result['raw_failure_frames'][light_id]}, "

                f"Raw dimming="
                f"{result['raw_dimming_frames'][light_id]}, "

                f"Final="
                f"{result['final_status'][light_id]}"
            )

    frames_correct = (
        frame_number == calibration["total_frames"]
    )

    scenes_correct = (
        scene_count == calibration["total_scenes"]
    )

    passed = (

        frames_correct

        and scenes_correct

        and all_baselines_ready

        and all_final_statuses_normal

        and len(fault_events) == 0
    )

    print("\nVIDEO VALIDATION")
    print("-" * 75)

    print(
        "Frame count:",
        "PASS" if frames_correct else "FAIL"
    )

    print(
        "Scene count:",
        "PASS" if scenes_correct else "FAIL"
    )

    print(
        "All baselines established:",
        "PASS" if all_baselines_ready else "FAIL"
    )

    print(
        "All final statuses normal:",
        "PASS" if all_final_statuses_normal else "FAIL"
    )

    print(
        "No confirmed faults:",
        "PASS" if not fault_events else "FAIL"
    )

    print(
        "OVERALL:",
        "PASS" if passed else "FAIL"
    )

    return {

        "video_name": video_name,

        "processed_frames": frame_number,

        "processed_scenes": scene_count,

        "confirmed_faults": len(fault_events),

        "passed": passed,

        "scene_results": scene_results,

        "events": video_events
    }


for video_name in VIDEO_NAMES:

    result = test_video(video_name)

    all_video_results.append(result)

    total_processed_frames += (
        result["processed_frames"]
    )

    total_processed_scenes += (
        result["processed_scenes"]
    )

    all_fault_events.extend([

        event for event in result["events"]

        if event["event_type"] == "FAULT"
    ])


report_path = OUTPUT_DIR / (
    "false_fault_test_report.json"
)

with open(
    report_path,
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        all_video_results,
        file,
        indent=4
    )


print("\n" + "=" * 75)
print("FINAL FALSE FAULT PREVENTION SUMMARY")
print("=" * 75)


for result in all_video_results:

    print(

        f"{result['video_name']}: "

        f"Frames={result['processed_frames']}, "

        f"Scenes={result['processed_scenes']}, "

        f"Faults={result['confirmed_faults']}, "

        f"{'PASS' if result['passed'] else 'FAIL'}"
    )


passed_videos = sum(

    result["passed"]

    for result in all_video_results
)


print("\nTotal videos:", len(VIDEO_NAMES))

print("Passed videos:", passed_videos)

print("Total frames:", total_processed_frames)

print("Total scenes:", total_processed_scenes)

print(
    "Total confirmed faults:",
    len(all_fault_events)
)

print(
    "FINAL RESULT:",
    "PASS"
    if passed_videos == len(VIDEO_NAMES)
    else "FAIL"
)

print("\nReport saved:", report_path)

print("\nFalse fault prevention test completed.")

if passed_videos != len(VIDEO_NAMES):
    raise SystemExit(1)
