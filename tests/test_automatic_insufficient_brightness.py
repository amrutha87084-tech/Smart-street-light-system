import cv2
import json
import csv

from pathlib import Path

from detection.streetlight_monitor import StreetlightMonitor
from detection.fault_confirmation import FaultConfirmation
from detection.scene_calibration import get_scene_for_frame


VIDEO_PATH = Path(
    "input_videos/Insufficient_brightness.mp4"
)

CALIBRATION_PATH = Path(
    "data/streetlight_calibrations/scenes/"
    "Insufficient_brightness.json"
)

OUTPUT_DIR = Path(
    "output/streetlight_tests/insufficient_brightness"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

LIGHT_IDS = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]


# Load automatic calibration

with open(CALIBRATION_PATH, "r", encoding="utf-8") as file:
    calibration = json.load(file)


# Open video

cap = cv2.VideoCapture(str(VIDEO_PATH))

if not cap.isOpened():
    raise ValueError("Unable to open video.")

fps = cap.get(cv2.CAP_PROP_FPS)

if fps <= 0:
    fps = 25


# Initialize monitoring modules

monitor = StreetlightMonitor(
    calibration=calibration["scenes"][0]["lights"],
    fps=fps,
    baseline_duration=0.5
)

confirmation = FaultConfirmation(
    fps=fps,
    failure_duration=0.5,
    dimming_duration=1.0,
    recovery_duration=0.5
)


# Initialize test records

maximum_reduction = {
    light_id: 0.0 for light_id in LIGHT_IDS
}

dimming_frames = {
    light_id: 0 for light_id in LIGHT_IDS
}

failure_frames = {
    light_id: 0 for light_id in LIGHT_IDS
}

confirmed_dimming_frames = {
    light_id: 0 for light_id in LIGHT_IDS
}

all_events = []

final_status = {}

frame_number = 0

baseline_printed = False


csv_path = OUTPUT_DIR / "brightness_measurements.csv"

csv_file = open(
    csv_path,
    "w",
    newline="",
    encoding="utf-8"
)

csv_writer = csv.writer(csv_file)

csv_writer.writerow([
    "Frame",
    "Time",
    "Streetlight",
    "Baseline",
    "Current_Brightness",
    "Reduction_Percentage",
    "Raw_Status",
    "Confirmed_Status"
])


print("\nAUTOMATIC INSUFFICIENT BRIGHTNESS TEST")
print("=" * 75)

print("Video:", VIDEO_PATH)
print("FPS:", fps)
print("Dimming threshold: 40% reduction")
print("Failure threshold: 90% reduction")
print("Dimming confirmation duration: 1 second")
print("Recovery confirmation duration: 0.5 seconds")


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

        monitor.switch_scene(scene)


        # Measure actual brightness

        result = monitor.process_frame(frame)


        # Confirm sustained faults

        confirmed = confirmation.update(
            result,
            frame_number
        )

        final_status = confirmed["confirmed_status"].copy()


        # Display individual baselines

        if result["baseline_ready"] and not baseline_printed:

            print("\nBASELINE ESTABLISHED")
            print("Frame:", frame_number)

            for light_id in LIGHT_IDS:

                print(
                    f"{light_id}: "
                    f"{result['baseline_brightness'][light_id]}"
                )

            baseline_printed = True


        # Record measurements for every streetlight

        for light_id in LIGHT_IDS:

            current = result["brightness_readings"][light_id]

            baseline = result["baseline_brightness"][light_id]

            reduction = result["brightness_reduction"][light_id]

            raw_status = result["light_status"][light_id]

            status = confirmed["confirmed_status"][light_id]


            if reduction is not None:

                maximum_reduction[light_id] = max(
                    maximum_reduction[light_id],
                    reduction
                )


            if raw_status == "POSSIBLE DIMMING":

                dimming_frames[light_id] += 1


            if raw_status == "POSSIBLE LIGHT FAILURE":

                failure_frames[light_id] += 1


            if status == "INSUFFICIENT BRIGHTNESS":

                confirmed_dimming_frames[light_id] += 1


            csv_writer.writerow([
                frame_number,
                round(frame_number / fps, 3),
                light_id,
                baseline,
                current,
                reduction,
                raw_status,
                status
            ])


        # Display brightness every second

        if frame_number % max(1, int(fps)) == 0:

            print(
                f"\nFRAME {frame_number} | "
                f"TIME {frame_number / fps:.2f}s"
            )

            for light_id in LIGHT_IDS:

                reduction = result[
                    "brightness_reduction"
                ][light_id]

                reduction_text = (
                    f"{reduction:.2f}%"
                    if reduction is not None
                    else "Calibrating"
                )

                print(
                    f"{light_id}: "
                    f"Brightness="
                    f"{result['brightness_readings'][light_id]:.2f}, "
                    f"Reduction={reduction_text}, "
                    f"Status={confirmed['display_status'][light_id]}"
                )


        # Record confirmed fault and recovery events

        for event in confirmed["new_events"]:

            all_events.append(event)

            print("\n" + "=" * 75)
            print("CONFIRMED EVENT")
            print("=" * 75)

            print("Streetlight:", event["light_id"])
            print("Event type:", event["event_type"])
            print("Status:", event["status"])
            print("Start frame:", event["start_frame"])
            print("Confirmed frame:", event["confirmed_frame"])
            print("Time:", event["time_seconds"], "seconds")
            print("Baseline:", event["baseline"])
            print("Current brightness:", event["brightness"])
            print("Reduction:", event["reduction"], "%")


            # Save event preview

            preview = monitor.draw_monitoring_positions(frame)

            region = monitor.get_light_regions(frame)[
                event["light_id"]
            ]

            x1, y1, x2, y2 = region

            color = (
                (0, 0, 255)
                if event["event_type"] == "FAULT"
                else (0, 255, 0)
            )

            cv2.rectangle(
                preview,
                (x1, y1),
                (x2, y2),
                color,
                2
            )

            cv2.putText(
                preview,
                f"{event['light_id']}: {event['status']}",
                (15, preview.shape[0] - 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                color,
                2
            )

            preview_path = OUTPUT_DIR / (
                f"{event['event_type']}_"
                f"{event['light_id']}_"
                f"frame_{frame_number}.jpg"
            )

            cv2.imwrite(str(preview_path), preview)

            print("Preview saved:", preview_path)


        frame_number += 1


finally:

    cap.release()
    csv_file.close()


# Save all confirmed events

event_path = OUTPUT_DIR / "confirmed_dimming_events.json"

with open(event_path, "w", encoding="utf-8") as file:

    json.dump(all_events, file, indent=4)


# Display final monitoring summary

print("\n" + "=" * 75)
print("FINAL STREETLIGHT MONITORING SUMMARY")
print("=" * 75)

for light_id in LIGHT_IDS:

    print(f"\nStreetlight: {light_id}")

    print(
        "Maximum reduction:",
        round(maximum_reduction[light_id], 2),
        "%"
    )

    print("Raw dimming frames:", dimming_frames[light_id])

    print("Raw failure frames:", failure_frames[light_id])

    print(
        "Confirmed dimming frames:",
        confirmed_dimming_frames[light_id]
    )

    print(
        "Final status:",
        final_status.get(light_id, "UNKNOWN")
    )


# Validate expected results
# SR2 is used only for test validation,
# not inside the detection algorithm.

fault_events = [
    event for event in all_events
    if event["event_type"] == "FAULT"
]

recovery_events = [
    event for event in all_events
    if event["event_type"] == "RECOVERY"
]

correct_dimming = (
    len(fault_events) == 1
    and fault_events[0]["light_id"] == "SR2"
    and fault_events[0]["status"] == "INSUFFICIENT BRIGHTNESS"
)

correct_recovery = (
    len(recovery_events) == 1
    and recovery_events[0]["light_id"] == "SR2"
    and recovery_events[0]["status"] == "NORMAL"
    and recovery_events[0]["previous_status"]
    == "INSUFFICIENT BRIGHTNESS"
)

no_complete_failure = all(
    count == 0 for count in failure_frames.values()
)

other_lights_normal = all(
    dimming_frames[light_id] == 0
    and failure_frames[light_id] == 0
    for light_id in LIGHT_IDS
    if light_id != "SR2"
)

all_recovered = all(
    final_status.get(light_id) == "NORMAL"
    for light_id in LIGHT_IDS
)

frame_count_correct = frame_number == 240

baseline_correct = baseline_printed


checks = {
    "Frame count": frame_count_correct,
    "Baseline established": baseline_correct,
    "SR2 insufficient brightness detected": correct_dimming,
    "SR2 recovery detected": correct_recovery,
    "No complete light failure": no_complete_failure,
    "Other five streetlights normal": other_lights_normal,
    "All six lights normal at end": all_recovered
}


print("\n" + "=" * 75)
print("FINAL VALIDATION")
print("=" * 75)

for name, passed in checks.items():

    print(
        f"{name}: "
        f"{'PASS' if passed else 'FAIL'}"
    )


print("\nTotal frames:", frame_number)
print("Total confirmed faults:", len(fault_events))
print("Total confirmed recoveries:", len(recovery_events))

print(
    "\nFINAL RESULT:",
    "PASS" if all(checks.values()) else "FAIL"
)

print("\nMeasurements saved:", csv_path)
print("Events saved:", event_path)

print("\nInsufficient brightness test completed.")

if not all(checks.values()):
    raise SystemExit(1)
