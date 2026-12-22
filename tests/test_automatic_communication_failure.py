import cv2
import json
import csv

from pathlib import Path

from automation.heartbeat_simulation import HeartbeatSimulator
from detection.communication_monitor import CommunicationMonitor
from detection.streetlight_monitor import StreetlightMonitor
from detection.fault_confirmation import FaultConfirmation
from detection.flickering_detection import FlickeringDetector
from detection.scene_calibration import get_scene_for_frame


VIDEO_PATH = Path("input_videos/low_traffic.mp4")

CALIBRATION_PATH = Path(
    "data/streetlight_calibrations/scenes/low_traffic.json"
)

OUTPUT_DIR = Path(
    "output/streetlight_tests/communication_failure"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


LIGHT_IDS = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]


# Load streetlight calibration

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


# Initialize virtual heartbeat generator

simulator = HeartbeatSimulator(
    fps=fps,
    heartbeat_interval=0.5
)

simulator.add_failure(
    light_id="SR1",
    start_time=2.0,
    end_time=7.0
)


# Initialize communication monitoring

communication_monitor = CommunicationMonitor(
    fps=fps,
    heartbeat_interval=0.5,
    timeout=1.5,
    recovery_heartbeats=2
)


# Initialize visual fault monitoring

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


# Initialize test records

frame_number = 0

communication_events = []

brightness_events = []

flickering_events = []

preview_results = []

final_status = {}

final_brightness_status = {}

final_flickering_status = {}

failure_frames = {
    light_id: 0
    for light_id in LIGHT_IDS
}


# Create CSV file

csv_path = OUTPUT_DIR / "communication_monitoring.csv"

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

    "Heartbeat_Due",

    "Heartbeat_Received",

    "Last_Heartbeat_Frame",

    "Seconds_Since_Heartbeat",

    "Communication_Status",

    "Display_Status",

    "Recovery_Count",

    "Measured_Brightness",

    "Brightness_Status",

    "Flickering_Status"
])


print("\nAUTOMATIC COMMUNICATION FAILURE TEST")
print("=" * 75)

print("Video:", VIDEO_PATH)
print("FPS:", fps)
print("Heartbeat interval: 0.5 seconds")
print("Communication timeout: 1.5 seconds")
print("Recovery heartbeats: 2")
print("Simulation target: SR1")
print("Interruption: 2 to 7 seconds")
print("Source: SIMULATED IOT HEARTBEAT")


try:

    while True:

        ret, frame = cap.read()

        if not ret:

            break


        # Get scene calibration

        scene = get_scene_for_frame(
            calibration,
            frame_number
        )

        if scene is None:

            raise ValueError(
                f"No calibration for frame {frame_number}"
            )

        streetlight_monitor.switch_scene(scene)


        # Measure actual video brightness

        monitoring_result = (
            streetlight_monitor.process_frame(frame)
        )


        # Check complete failure and dimming

        brightness_result = (
            brightness_confirmation.update(
                monitoring_result,
                frame_number
            )
        )

        brightness_events.extend(
            brightness_result["new_events"]
        )


        # Check flickering

        flickering_result = (
            flickering_detector.update(
                monitoring_result,
                frame_number
            )
        )

        flickering_events.extend(
            flickering_result["new_events"]
        )


        # Generate virtual heartbeat signals

        heartbeat_result = simulator.generate(
            frame_number
        )


        # Detect missing communication independently

        communication_result = (
            communication_monitor.update(

                frame_number=frame_number,

                received_heartbeats=heartbeat_result[
                    "received_heartbeats"
                ]
            )
        )


        # Record heartbeat transmission

        if heartbeat_result["heartbeat_due"]:

            print(
                f"\nHEARTBEAT | "
                f"Frame={frame_number} | "
                f"Time={frame_number / fps:.2f}s"
            )

            print(
                "Received:",
                heartbeat_result["received_heartbeats"]
            )

            print(
                "Missing:",
                heartbeat_result["missing_heartbeats"]
            )


        # Record all six streetlights

        for light_id in LIGHT_IDS:

            light_result = communication_result[
                "streetlights"
            ][light_id]

            final_status[light_id] = (
                light_result["status"]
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


            if light_result["communication_failure"]:

                failure_frames[light_id] += 1


            writer.writerow([

                frame_number,

                round(frame_number / fps, 3),

                light_id,

                heartbeat_result["heartbeat_due"],

                light_result["heartbeat_received"],

                light_result["last_heartbeat_frame"],

                light_result["seconds_since_heartbeat"],

                light_result["status"],

                light_result["display_status"],

                light_result["recovery_count"],

                monitoring_result[
                    "brightness_readings"
                ][light_id],

                final_brightness_status[light_id],

                final_flickering_status[light_id]
            ])


        # Display status every second

        if frame_number % max(1, int(fps)) == 0:

            print("\nCOMMUNICATION STATUS")

            for light_id in LIGHT_IDS:

                result = communication_result[
                    "streetlights"
                ][light_id]

                print(

                    f"{light_id}: "

                    f"{result['display_status']} | "

                    f"Last heartbeat age="
                    f"{result['seconds_since_heartbeat']:.2f}s"
                )


        # Record confirmed communication events

        for event in communication_result["new_events"]:

            communication_events.append(event)

            print("\n" + "=" * 75)

            print("CONFIRMED COMMUNICATION EVENT")

            print("=" * 75)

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

            print("Source:", event["source"])


            # Generate fault or recovery preview

            preview = (
                streetlight_monitor.draw_monitoring_positions(
                    frame
                )
            )

            region = (
                streetlight_monitor.get_light_regions(frame)[
                    event["light_id"]
                ]
            )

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

            label = (

                f"{event['light_id']}: "

                f"{event['status']}"
            )

            cv2.putText(

                preview,

                label,

                (15, preview.shape[0] - 45),

                cv2.FONT_HERSHEY_SIMPLEX,

                0.60,

                color,

                2
            )

            cv2.putText(

                preview,

                "SIMULATED IOT HEARTBEAT",

                (15, preview.shape[0] - 20),

                cv2.FONT_HERSHEY_SIMPLEX,

                0.50,

                (255, 255, 255),

                1
            )

            preview_path = OUTPUT_DIR / (

                f"COMMUNICATION_"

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

    event for event in communication_events

    if event["event_type"] == "FAULT"
]

recovery_events = [

    event for event in communication_events

    if event["event_type"] == "RECOVERY"
]


# Get heartbeat statistics

statistics = simulator.get_statistics()


print("\n" + "=" * 75)

print("INDIVIDUAL STREETLIGHT SUMMARY")

print("=" * 75)


for light_id in LIGHT_IDS:

    print(f"\nStreetlight: {light_id}")

    print(

        "Received heartbeats:",

        statistics["sent_heartbeats"][light_id]
    )

    print(

        "Missing heartbeats:",

        statistics["missed_heartbeats"][light_id]
    )

    print(

        "Communication failure frames:",

        failure_frames[light_id]
    )

    print(

        "Final communication status:",

        final_status.get(light_id)
    )

    print(

        "Final brightness status:",

        final_brightness_status.get(light_id)
    )

    print(

        "Final flickering status:",

        final_flickering_status.get(light_id)
    )


# Validate fault confirmation

correct_fault = (

    len(fault_events) == 1

    and fault_events[0]["light_id"] == "SR1"

    and fault_events[0]["status"]
    == "COMMUNICATION FAILURE"
)


# Validate recovery confirmation

correct_recovery = (

    len(recovery_events) == 1

    and recovery_events[0]["light_id"] == "SR1"

    and recovery_events[0]["status"] == "CONNECTED"
)


# Expected confirmation frames

expected_fault_frame = (

    round(1.5 * fps)

    + communication_monitor.timeout_frames
)

expected_recovery_frame = (

    round(7.0 * fps)

    + communication_monitor.heartbeat_frames
)


# Final validation checks

checks = {

    "All 240 frames processed":

        frame_number == 240,

    "SR1 communication failure detected":

        correct_fault,

    "Correct fault confirmation frame":

        correct_fault

        and fault_events[0]["confirmed_frame"]
        == expected_fault_frame,

    "SR1 communication recovery detected":

        correct_recovery,

    "Correct recovery confirmation frame":

        correct_recovery

        and recovery_events[0]["confirmed_frame"]
        == expected_recovery_frame,

    "Other five lights remained connected":

        all(

            failure_frames[light_id] == 0

            for light_id in LIGHT_IDS

            if light_id != "SR1"
        ),

    "Correct received heartbeat count":

        statistics["total_sent"] == 110,

    "Correct missing heartbeat count":

        statistics["total_missed"] == 10

        and statistics["missed_heartbeats"]["SR1"] == 10,

    "Correct communication failure duration":

        failure_frames["SR1"]

        == expected_recovery_frame - expected_fault_frame,

    "No incorrect brightness faults":

        len(brightness_events) == 0,

    "No incorrect flickering faults":

        len(flickering_events) == 0,

    "All six lights connected at end":

        all(

            final_status.get(light_id) == "CONNECTED"

            for light_id in LIGHT_IDS
        ),

    "All six lights have normal brightness":

        all(

            final_brightness_status.get(light_id) == "NORMAL"

            for light_id in LIGHT_IDS
        ),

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

    "Total received heartbeats:",

    statistics["total_sent"]
)

print(

    "Total missing heartbeats:",

    statistics["total_missed"]
)

print(

    "Confirmed communication faults:",

    len(fault_events)
)

print(

    "Confirmed communication recoveries:",

    len(recovery_events)
)

print(

    "Incorrect brightness events:",

    len(brightness_events)
)

print(

    "Incorrect flickering events:",

    len(flickering_events)
)


final_result = (

    "PASS"

    if all(checks.values())

    else "FAIL"
)

print("\nFINAL RESULT:", final_result)


# Save final JSON report

report_path = OUTPUT_DIR / (
    "confirmed_communication_events.json"
)

report = {

    "video": str(VIDEO_PATH),

    "source": "SIMULATED IOT HEARTBEAT",

    "fps": fps,

    "total_frames": frame_number,

    "heartbeat_statistics": statistics,

    "communication_events": communication_events,

    "brightness_events": brightness_events,

    "flickering_events": flickering_events,

    "failure_frames": failure_frames,

    "final_communication_status": final_status,

    "final_brightness_status": final_brightness_status,

    "final_flickering_status": final_flickering_status,

    "validation": checks,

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


print("\nMeasurements saved:", csv_path)

print("Event report saved:", report_path)

print("\nAutomatic communication failure test completed.")

if not all(checks.values()):
    raise SystemExit(1)
