import cv2
import json
import csv

from pathlib import Path

from detection.streetlight_monitor import StreetlightMonitor
from detection.fault_confirmation import FaultConfirmation
from detection.flickering_detection import FlickeringDetector
from detection.scene_calibration import get_scene_for_frame


VIDEO_PATH = Path("input_videos/Flickering.mp4")

CALIBRATION_PATH = Path(
    "data/streetlight_calibrations/scenes/Flickering.json"
)

OUTPUT_DIR = Path(
    "output/streetlight_tests/flickering"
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
    raise ValueError("Unable to open flickering video.")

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

confirmed_flickering_frames = {
    light_id: 0 for light_id in LIGHT_IDS
}

maximum_cycles = {
    light_id: 0 for light_id in LIGHT_IDS
}

maximum_frequency = {
    light_id: 0.0 for light_id in LIGHT_IDS
}

all_flickering_events = []

other_fault_events = []

final_flickering_status = {}

final_brightness_status = {}

frame_number = 0

baseline_printed = False

preview_results = []


# Create CSV output

csv_path = OUTPUT_DIR / "automatic_flickering_results.csv"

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
    "Relative_Brightness",
    "Brightness_State",
    "Completed_Cycles",
    "Frequency_Hz",
    "Flickering_Status",
    "Brightness_Fault_Status"
])


print("\nAUTOMATIC FLICKERING DETECTION TEST")
print("=" * 75)

print("Video:", VIDEO_PATH)
print("FPS:", fps)
print("Minimum cycles:", flickering_detector.minimum_cycles)
print("Observation window:", 3.0, "seconds")
print("Recovery duration:", 1.0, "second")


try:

    while True:

        ret, frame = cap.read()

        if not ret:
            break


        # Get scene-specific calibration

        scene = get_scene_for_frame(
            calibration,
            frame_number
        )

        if scene is None:
            raise ValueError(
                f"No calibration for frame {frame_number}"
            )

        monitor.switch_scene(scene)


        # Measure actual streetlight brightness

        monitoring_result = monitor.process_frame(frame)


        # Check sustained brightness faults

        brightness_result = confirmation.update(
            monitoring_result,
            frame_number
        )


        # Check repeated flickering

        flickering_result = flickering_detector.update(
            monitoring_result,
            frame_number
        )


        final_brightness_status = brightness_result[
            "confirmed_status"
        ].copy()


        # Display established baselines

        if (
            monitoring_result["baseline_ready"]
            and not baseline_printed
        ):

            print("\nBASELINE ESTABLISHED")
            print("Frame:", frame_number)

            for light_id in LIGHT_IDS:

                print(
                    f"{light_id}: "
                    f"{monitoring_result['baseline_brightness'][light_id]}"
                )

            baseline_printed = True


        # Analyse all six streetlights

        for light_id in LIGHT_IDS:

            light_result = flickering_result[
                "streetlights"
            ][light_id]

            status = light_result["status"]

            cycles = light_result["completed_cycles"]

            frequency = light_result["frequency_hz"]

            final_flickering_status[light_id] = status


            if light_result["confirmed"]:

                confirmed_flickering_frames[light_id] += 1


            maximum_cycles[light_id] = max(
                maximum_cycles[light_id],
                cycles
            )

            maximum_frequency[light_id] = max(
                maximum_frequency[light_id],
                frequency
            )


            # Save individual frame measurements

            csv_writer.writerow([

                frame_number,

                round(frame_number / fps, 3),

                light_id,

                monitoring_result[
                    "baseline_brightness"
                ][light_id],

                monitoring_result[
                    "brightness_readings"
                ][light_id],

                light_result["relative_brightness"],

                light_result["brightness_state"],

                cycles,

                frequency,

                status,

                brightness_result[
                    "confirmed_status"
                ][light_id]
            ])


        # Print monitoring status every second

        if frame_number % max(1, int(fps)) == 0:

            print(
                f"\nFRAME {frame_number} | "
                f"TIME {frame_number / fps:.2f}s"
            )

            for light_id in LIGHT_IDS:

                light_result = flickering_result[
                    "streetlights"
                ][light_id]

                print(
                    f"{light_id}: "
                    f"Brightness="
                    f"{monitoring_result['brightness_readings'][light_id]:.2f}, "
                    f"State={light_result['brightness_state']}, "
                    f"Cycles={light_result['completed_cycles']}, "
                    f"Frequency={light_result['frequency_hz']:.2f} Hz, "
                    f"Status={light_result['status']}"
                )


        # Record any sustained brightness fault events

        for event in brightness_result["new_events"]:

            other_fault_events.append(event)

            print("\nSUSTAINED BRIGHTNESS EVENT")

            print("Streetlight:", event["light_id"])
            print("Status:", event["status"])
            print("Event type:", event["event_type"])


        # Record confirmed flickering and recovery events

        for event in flickering_result["new_events"]:

            all_flickering_events.append(event)

            print("\n" + "=" * 75)
            print("CONFIRMED FLICKERING EVENT")
            print("=" * 75)

            print("Streetlight:", event["light_id"])
            print("Event type:", event["event_type"])
            print("Status:", event["status"])
            print("Start frame:", event["start_frame"])
            print("Confirmed frame:", event["confirmed_frame"])
            print("Time:", event["time_seconds"], "seconds")
            print("Brightness:", event["brightness"])
            print("Baseline:", event["baseline"])
            print("Frequency:", event["frequency_hz"], "Hz")


            # Generate event preview

            preview = monitor.draw_monitoring_positions(
                frame
            )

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
                3
            )


            # Add fault or recovery information

            label = (
                f"{event['light_id']}: "
                f"{event['status']}"
            )

            if event["event_type"] == "FAULT":

                label += (
                    f" ({event['frequency_hz']:.2f} Hz)"
                )

            cv2.putText(
                preview,
                label,
                (15, preview.shape[0] - 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                color,
                2
            )


            preview_path = OUTPUT_DIR / (
                f"FLICKERING_"
                f"{event['event_type']}_"
                f"{event['light_id']}_"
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


# Separate fault and recovery events

fault_events = [

    event for event in all_flickering_events

    if event["event_type"] == "FAULT"
]

recovery_events = [

    event for event in all_flickering_events

    if event["event_type"] == "RECOVERY"
]


# Display individual streetlight results

print("\n" + "=" * 75)
print("FINAL STREETLIGHT MONITORING SUMMARY")
print("=" * 75)


for light_id in LIGHT_IDS:

    print(f"\nStreetlight: {light_id}")

    print(
        "Maximum completed cycles:",
        maximum_cycles[light_id]
    )

    print(
        "Maximum estimated frequency:",
        maximum_frequency[light_id],
        "Hz"
    )

    print(
        "Confirmed flickering frames:",
        confirmed_flickering_frames[light_id]
    )

    print(
        "Final flickering status:",
        final_flickering_status.get(
            light_id,
            "UNKNOWN"
        )
    )

    print(
        "Final brightness status:",
        final_brightness_status.get(
            light_id,
            "UNKNOWN"
        )
    )


# Validate automatic detection
# SL2 is used only for test assertions.

correct_fault = (

    len(fault_events) == 1

    and fault_events[0]["light_id"] == "SL2"

    and fault_events[0]["status"] == "FLICKERING"
)

correct_recovery = (

    len(recovery_events) == 1

    and recovery_events[0]["light_id"] == "SL2"

    and recovery_events[0]["status"] == "NORMAL"
)

correct_frequency = (

    correct_fault

    and abs(
        fault_events[0]["frequency_hz"] - 2.0
    ) <= 0.20
)

other_lights_normal = all(

    confirmed_flickering_frames[light_id] == 0

    for light_id in LIGHT_IDS

    if light_id != "SL2"
)

all_recovered = all(

    final_flickering_status.get(light_id)
    == "NO FLICKERING"

    for light_id in LIGHT_IDS
)

all_brightness_normal = all(

    final_brightness_status.get(light_id)
    == "NORMAL"

    for light_id in LIGHT_IDS
)


checks = {

    "Frame count":
        frame_number == 240,

    "Baseline established":
        baseline_printed,

    "SL2 flickering automatically detected":
        correct_fault,

    "SL2 frequency approximately 2 Hz":
        correct_frequency,

    "SL2 recovery automatically detected":
        correct_recovery,

    "Other five lights have no flickering":
        other_lights_normal,

    "No incorrect sustained brightness faults":
        len(other_fault_events) == 0,

    "All six lights free from flickering at end":
        all_recovered,

    "All six lights have normal brightness at end":
        all_brightness_normal,

    "Fault and recovery previews saved":
        len(preview_results) == 2
        and all(preview_results)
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

print(
    "Total brightness measurements:",
    frame_number * len(LIGHT_IDS)
)

print(
    "Total confirmed flickering faults:",
    len(fault_events)
)

print(
    "Total confirmed flickering recoveries:",
    len(recovery_events)
)

print(
    "Other brightness events:",
    len(other_fault_events)
)


final_result = (
    "PASS" if all(checks.values()) else "FAIL"
)

print("\nFINAL RESULT:", final_result)


# Save event report

report_path = OUTPUT_DIR / "confirmed_flickering_events.json"

report = {

    "video": str(VIDEO_PATH),

    "fps": fps,

    "total_frames": frame_number,

    "flickering_events": all_flickering_events,

    "other_brightness_events": other_fault_events,

    "confirmed_flickering_frames":
        confirmed_flickering_frames,

    "maximum_cycles": maximum_cycles,

    "maximum_frequency": maximum_frequency,

    "final_flickering_status":
        final_flickering_status,

    "final_brightness_status":
        final_brightness_status,

    "validation": checks,

    "final_result": final_result
}


with open(report_path, "w", encoding="utf-8") as file:

    json.dump(report, file, indent=4)


print("\nMeasurements saved:", csv_path)

print("Event report saved:", report_path)

print("\nAutomatic flickering test completed.")

if not all(checks.values()):
    raise SystemExit(1)
