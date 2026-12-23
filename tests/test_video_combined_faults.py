import cv2
import json
import csv

from pathlib import Path

from detection.streetlight_monitor import StreetlightMonitor
from detection.fault_confirmation import FaultConfirmation
from detection.flickering_detection import FlickeringDetector
from detection.combined_fault_manager import CombinedFaultManager
from detection.scene_calibration import get_scene_for_frame


VIDEO_PATH = Path("input_videos/Flickering.mp4")

CALIBRATION_PATH = Path(
    "data/streetlight_calibrations/scenes/Flickering.json"
)

OUTPUT_DIR = Path(
    "output/streetlight_tests/video_combined_faults"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


LIGHT_IDS = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]


# Load calibration

with open(
    CALIBRATION_PATH,
    "r",
    encoding="utf-8"
) as file:

    calibration = json.load(file)


# Open video

cap = cv2.VideoCapture(str(VIDEO_PATH))

if not cap.isOpened():

    raise ValueError("Unable to open video.")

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


# Initialize combined fault manager

manager = CombinedFaultManager(
    fps=fps
)


# Initialize test records

frame_number = 0

events = []

brightness_events = []

flickering_events = []

snapshots = {}

preview_results = []

max_active_faults = 0

max_faulty_lights = 0

unexpected_fault_frames = 0

final_result = None


# Create CSV measurement file

csv_path = OUTPUT_DIR / (
    "combined_fault_measurements.csv"
)

csv_file = open(
    csv_path,
    "w",
    newline="",
    encoding="utf-8"
)

writer = csv.writer(csv_file)

writer.writerow([

    "Frame",

    "Time",

    "Streetlight",

    "Visual_Status",

    "Severity",

    "Active_Faults",

    "Fault_Count",

    "Measured_Brightness",

    "Baseline_Brightness",

    "Brightness_Reduction",

    "Flickering_Frequency",
])


print("\nVIDEO-BASED COMBINED FAULT TEST")

print("=" * 75)

print("Video:", VIDEO_PATH)

print("FPS:", fps)

print("Visual fault: SL2 flickering")

try:

    while True:

        ret, frame = cap.read()

        if not ret:

            break


        # Find current scene

        scene = get_scene_for_frame(
            calibration,
            frame_number
        )

        if scene is None:

            raise ValueError(
                f"No calibration for frame {frame_number}"
            )


        streetlight_monitor.switch_scene(scene)


        # Measure streetlight brightness

        monitoring_result = (
            streetlight_monitor.process_frame(frame)
        )


        # Detect complete failure and dimming

        brightness_result = (
            brightness_confirmation.update(
                monitoring_result,
                frame_number
            )
        )

        brightness_events.extend(
            brightness_result["new_events"]
        )


        # Detect flickering

        flickering_result = (
            flickering_detector.update(
                monitoring_result,
                frame_number
            )
        )

        flickering_events.extend(
            flickering_result["new_events"]
        )


        # Combine all detection results

        combined_result = manager.update(

            monitoring_result=monitoring_result,

            brightness_result=brightness_result,

            flickering_result=flickering_result,

            frame_number=frame_number
        )

        final_result = combined_result


        # Track maximum simultaneous faults

        max_active_faults = max(

            max_active_faults,

            combined_result["summary"][
                "total_active_faults"
            ]
        )

        max_faulty_lights = max(

            max_faulty_lights,

            combined_result["summary"][
                "faulty_count"
            ]
        )


        # Check unexpected faults

        allowed_faults = {"SL2": {"FLICKERING"}}


        # Save individual streetlight measurements

        for light_id in LIGHT_IDS:

            light = combined_result[
                "streetlights"
            ][light_id]

            visual_details = light["visual_details"]

            if not set(
                light["active_faults"]
            ).issubset(

                allowed_faults.get(light_id, set())
            ):

                unexpected_fault_frames += 1


            writer.writerow([

                frame_number,

                round(frame_number / fps, 3),

                light_id,

                light["visual_status"],

                light["severity"],

                " | ".join(light["active_faults"]),

                light["fault_count"],

                visual_details["measured_brightness"],

                visual_details["baseline_brightness"],

                visual_details["brightness_reduction"],

                visual_details["flickering_frequency_hz"],

            ])


        # Print combined status every second

        if frame_number % max(1, int(fps)) == 0:

            print("\n" + "-" * 75)

            print(
                f"TIME: {frame_number / fps:.2f}s"
            )

            for light_id in LIGHT_IDS:

                light = combined_result[
                    "streetlights"
                ][light_id]

                print(

                    f"{light_id} | "

                    f"{light['visual_status']} | "

                    f"{light['severity']}"
                )


            print(

                "Active faults:",

                combined_result["summary"][
                    "total_active_faults"
                ]
            )


        # Record unified fault and recovery events

        for event in combined_result["new_events"]:

            events.append(event)

            print("\n" + "=" * 75)

            print("COMBINED FAULT EVENT")

            print("=" * 75)

            print("Event ID:", event["event_id"])

            print("Streetlight:", event["light_id"])

            print("Category:", event["category"])

            print("Event type:", event["event_type"])

            print("Status:", event["status"])

            print("Frame:", event["frame_number"])

            print("Time:", event["time_seconds"])

            print("Source:", event["source"])


            # Save event snapshot

            snapshots[str(event["event_id"])] = {

                "event": event,

                "summary": combined_result["summary"],

                "streetlights":
                    combined_result["streetlights"]
            }


            # Generate annotated preview

            preview = frame.copy()

            regions = (
                streetlight_monitor.get_light_regions(
                    frame
                )
            )


            for light_id in LIGHT_IDS:

                light = combined_result[
                    "streetlights"
                ][light_id]

                x1, y1, x2, y2 = regions[light_id]

                severity = light["severity"]


                if severity == "CRITICAL":

                    color = (0, 0, 255)

                elif severity == "WARNING":

                    color = (0, 165, 255)

                elif severity == "HEALTHY":

                    color = (0, 255, 0)

                else:

                    color = (180, 180, 180)


                cv2.rectangle(

                    preview,

                    (x1, y1),

                    (x2, y2),

                    color,

                    2
                )


                cv2.putText(

                    preview,

                    light_id,

                    (x1, max(12, y1 - 5)),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.45,

                    color,

                    1
                )


            # Add event description

            label = (

                f"{event['light_id']}: "

                f"{event['status']}"
            )

            cv2.putText(

                preview,

                label,

                (15, preview.shape[0] - 45),

                cv2.FONT_HERSHEY_SIMPLEX,

                0.55,

                (255, 255, 255),

                2
            )

            preview_path = OUTPUT_DIR / (

                f"EVENT_{event['event_id']}_"

                f"{event['light_id']}_"

                f"{event['event_type']}_"

                f"frame_{frame_number}.jpg"
            )


            saved = cv2.imwrite(
                str(preview_path),
                preview
            )

            preview_results.append(saved)

            print(

                "Preview:",

                preview_path if saved else "SAVE FAILED"
            )


        frame_number += 1


finally:

    cap.release()

    csv_file.close()


if final_result is None:

    raise ValueError("No video frames processed.")


# Expected unified event sequence

expected_events = [

    (
        "SL2",
        "VISUAL",
        "FAULT",
        "FLICKERING",
        85
    ),

    (
        "SL2",
        "VISUAL",
        "RECOVERY",
        "NORMAL",
        191
    )
]


actual_events = [

    (

        event["light_id"],

        event["category"],

        event["event_type"],

        event["status"],

        event["frame_number"]
    )

    for event in events
]


# Separate faults and recoveries

fault_events = [

    event for event in events

    if event["event_type"] == "FAULT"
]

recovery_events = [

    event for event in events

    if event["event_type"] == "RECOVERY"
]


# Final validation checks

checks = {

    "All 240 frames processed":

        frame_number == 240,


    "Correct video FPS":

        abs(fps - 24) < 0.01,


    "Expected unified event sequence":

        actual_events == expected_events,


    "Exactly one fault event":

        len(fault_events) == 1,


    "Exactly one recovery event":

        len(recovery_events) == 1,


    "Maximum one active fault":

        max_active_faults == 1,


    "Maximum one faulty streetlight":

        max_faulty_lights == 1,


    "No unexpected streetlight faults":

        unexpected_fault_frames == 0,


    "No incorrect sustained brightness events":

        len(brightness_events) == 0,


    "Correct flickering event count":

        len(flickering_events) == 2,


    "All six streetlights healthy at end":

        final_result["summary"]["healthy_count"] == 6,


    "No active faults at end":

        final_result["summary"][
            "total_active_faults"
        ] == 0,


    "All active event records cleared":

        not manager.active_visual_faults,


    "Both event previews saved":

        len(preview_results) == 2

        and all(preview_results),


    "Unique sequential event IDs":

        [

            event["event_id"]

            for event in events

        ] == list(range(1, len(events) + 1))
}


# Print final event history

print("\n" + "=" * 75)

print("FINAL UNIFIED EVENT HISTORY")

print("=" * 75)


for event in events:

    print(

        f"{event['event_id']} | "

        f"{event['light_id']} | "

        f"{event['category']} | "

        f"{event['event_type']} | "

        f"{event['status']} | "

        f"Frame={event['frame_number']} | "

        f"Time={event['time_seconds']}s"
    )


# Print final validation

print("\n" + "=" * 75)

print("FINAL VALIDATION")

print("=" * 75)


for name, passed in checks.items():

    print(

        f"{name}: "

        f"{'PASS' if passed else 'FAIL'}"
    )


passed_checks = sum(checks.values())

total_checks = len(checks)

overall_result = (

    "PASS"

    if all(checks.values())

    else "FAIL"
)


print("\nTotal processed frames:", frame_number)

print(
    "Total brightness measurements:",
    frame_number * len(LIGHT_IDS)
)

print("Maximum active faults:", max_active_faults)

print("Maximum faulty lights:", max_faulty_lights)

print("Total fault events:", len(fault_events))

print("Total recovery events:", len(recovery_events))

print("Total unified events:", len(events))

print("Unexpected fault frames:", unexpected_fault_frames)

print("Total validation checks:", total_checks)

print("Passed validation checks:", passed_checks)

print("\nFINAL RESULT:", overall_result)


# Save final report

report_path = OUTPUT_DIR / (
    "video_combined_fault_report.json"
)

report = {

    "video": str(VIDEO_PATH),

    "fps": fps,

    "total_frames": frame_number,

    "max_active_faults": max_active_faults,

    "max_faulty_lights": max_faulty_lights,

    "unexpected_fault_frames":
        unexpected_fault_frames,

    "expected_events": expected_events,

    "actual_events": actual_events,

    "unified_events": events,

    "brightness_events": brightness_events,

    "flickering_events": flickering_events,

    "snapshots": snapshots,

    "final_streetlights":
        final_result["streetlights"],

    "validation": checks,

    "total_checks": total_checks,

    "passed_checks": passed_checks,

    "final_result": overall_result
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


print("\nMeasurements saved:", csv_path)

print("Report saved:", report_path)

print("\nVideo-based combined fault test completed.")

if not all(checks.values()):
    raise SystemExit(1)
