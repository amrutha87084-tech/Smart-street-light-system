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


VIDEO_PATH = "input_videos/Complete_light_failure.mp4"

CALIBRATION_PATH = (
    "data/streetlight_calibrations/scenes/"
    "Complete_light_failure.json"
)

OUTPUT_DIR = Path(
    "output/streetlight_tests/confirmed_faults"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


with open(
    CALIBRATION_PATH,
    "r",
    encoding="utf-8"
) as file:

    calibration = json.load(file)


cap = cv2.VideoCapture(VIDEO_PATH)

if not cap.isOpened():

    raise ValueError("Unable to open video.")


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

all_events = []

final_status = {}

confirmed_failure_counts = {
    light_id: 0
    for light_id in monitor.light_ids
}


print("\nSUSTAINED FAULT CONFIRMATION TEST")
print("=" * 75)

print("Video:", VIDEO_PATH)
print("FPS:", fps)

print("\nCONFIRMATION REQUIREMENTS")

for status, frames in (
    confirmation.required_frames.items()
):

    print(f"{status}: {frames} frames")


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

        monitor.switch_scene(scene)

        monitoring_result = (
            monitor.process_frame(frame)
        )

        fault_result = confirmation.update(
            monitoring_result,
            frame_number
        )

        final_status = (
            fault_result["confirmed_status"]
        )

        for light_id, status in final_status.items():

            if status == "COMPLETE LIGHT FAILURE":

                confirmed_failure_counts[
                    light_id
                ] += 1

        for event in fault_result["new_events"]:

            all_events.append(event)

            print("\n" + "=" * 75)
            print("CONFIRMED EVENT")
            print("=" * 75)

            print("Scene:", event["scene_id"])
            print("Streetlight:", event["light_id"])
            print("Event type:", event["event_type"])
            print("Status:", event["status"])
            print("Start frame:", event["start_frame"])

            print(
                "Confirmed frame:",
                event["confirmed_frame"]
            )

            print(
                "Time:",
                event["time_seconds"],
                "seconds"
            )

            print("Baseline:", event["baseline"])
            print("Brightness:", event["brightness"])

            print(
                "Reduction:",
                event["reduction"],
                "%"
            )

            visual = monitor.draw_monitoring_positions(
                frame
            )

            light_id = event["light_id"]

            x1, y1, x2, y2 = (
                monitor.get_light_regions(frame)[light_id]
            )

            color = (
                (0, 0, 255)
                if event["event_type"] == "FAULT"
                else (0, 255, 0)
            )

            cv2.rectangle(
                visual,
                (x1, y1),
                (x2, y2),
                color,
                3
            )

            cv2.putText(
                visual,
                f"{light_id}: {event['status']}",
                (15, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                color,
                2
            )

            output_path = OUTPUT_DIR / (
                f"scene_{event['scene_id']}_"
                f"{light_id}_"
                f"frame_{frame_number}.jpg"
            )

            if cv2.imwrite(str(output_path), visual):

                print("Preview saved:", output_path)

        if frame_number % 24 == 0:

            print("\nFRAME:", frame_number)
            print("-" * 75)

            for light_id in monitor.light_ids:

                raw_status = monitoring_result[
                    "light_status"
                ][light_id]

                confirmed = fault_result[
                    "display_status"
                ][light_id]

                pending = fault_result[
                    "pending_count"
                ][light_id]

                print(
                    f"{light_id}: "
                    f"Raw={raw_status}, "
                    f"Confirmed={confirmed}, "
                    f"Count={pending}"
                )

        frame_number += 1

finally:

    cap.release()


json_path = OUTPUT_DIR / (
    "confirmed_fault_events.json"
)

with open(
    json_path,
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        all_events,
        file,
        indent=4
    )


print("\n" + "=" * 75)
print("FINAL CONFIRMED FAULT SUMMARY")
print("=" * 75)

print("Total processed frames:", frame_number)
print("Total recorded events:", len(all_events))


for light_id in monitor.light_ids:

    print(
        f"{light_id}: "
        f"Final status="
        f"{final_status.get(light_id, 'UNKNOWN')}, "
        f"Confirmed failure frames="
        f"{confirmed_failure_counts[light_id]}"
    )


fault_events = [

    event for event in all_events

    if event["event_type"] == "FAULT"
]


sl1_failure_events = [

    event for event in fault_events

    if event["light_id"] == "SL1"

    and event["status"] == "COMPLETE LIGHT FAILURE"
]


unexpected_faults = [

    event for event in fault_events

    if event["light_id"] != "SL1"

    or event["status"] != "COMPLETE LIGHT FAILURE"
]


correct_confirmation = (

    len(sl1_failure_events) == 1

    and sl1_failure_events[0]["start_frame"] == 63

    and sl1_failure_events[0]["confirmed_frame"] == 74
)


other_lights_normal = all(

    final_status.get(light_id) == "NORMAL"

    for light_id in monitor.light_ids

    if light_id != "SL1"
)


print("\nVALIDATION")
print("-" * 75)

print(
    "All 240 frames processed:",
    "PASS" if frame_number == 240 else "FAIL"
)

print(
    "Exactly one SL1 failure event:",
    "PASS" if len(sl1_failure_events) == 1 else "FAIL"
)

print(
    "Correct confirmation timing:",
    "PASS" if correct_confirmation else "FAIL"
)

print(
    "No unexpected fault events:",
    "PASS" if not unexpected_faults else "FAIL"
)

print(
    "Other five streetlights normal:",
    "PASS" if other_lights_normal else "FAIL"
)

print(
    "SL1 final failure status:",
    "PASS"
    if final_status.get("SL1") == "COMPLETE LIGHT FAILURE"
    else "FAIL"
)

print("\nJSON saved:", json_path)

print("\nFault confirmation test completed.")

if not (
    frame_number == 240
    and correct_confirmation
    and not unexpected_faults
    and other_lights_normal
    and final_status.get("SL1") == "COMPLETE LIGHT FAILURE"
):
    raise SystemExit(1)
