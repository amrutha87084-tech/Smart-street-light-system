import cv2
import json
import csv

from pathlib import Path

from detection.streetlight_monitor import (
    StreetlightMonitor
)

from detection.scene_calibration import (
    get_scene_for_frame
)


VIDEO_PATH = "input_videos/Complete_light_failure.mp4"

CALIBRATION_PATH = (
    "data/streetlight_calibrations/scenes/"
    "Complete_light_failure.json"
)

OUTPUT_DIR = Path(
    "output/streetlight_tests/automatic_faults"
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


frame_number = 0

baseline_printed = False

first_failures = {}

failure_counts = {
    light_id: 0
    for light_id in monitor.light_ids
}

dimming_counts = {
    light_id: 0
    for light_id in monitor.light_ids
}

csv_path = OUTPUT_DIR / (
    "complete_failure_brightness.csv"
)


print("\nAUTOMATIC LIGHT FAILURE DETECTION")
print("=" * 75)

print("Video:", VIDEO_PATH)
print("FPS:", fps)

print(
    "Baseline required frames:",
    monitor.baseline_required_frames
)


try:

    with open(
        csv_path,
        "w",
        newline="",
        encoding="utf-8"
    ) as csv_file:

        writer = csv.writer(csv_file)

        writer.writerow([
            "Frame",
            "Time_seconds",
            "Scene",
            "Light_ID",
            "Baseline",
            "Current_brightness",
            "Reduction_percent",
            "Status"
        ])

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

            if changed:

                baseline_printed = False

            result = monitor.process_frame(frame)

            if (
                result["baseline_ready"]
                and not baseline_printed
            ):

                print("\nBASELINE ESTABLISHED")
                print("=" * 75)

                print("Frame:", frame_number)

                for light_id, baseline in (
                    result["baseline_brightness"].items()
                ):

                    print(
                        f"{light_id}: {baseline:.2f}"
                    )

                baseline_printed = True

                visual = monitor.draw_monitoring_positions(
                    frame
                )

                cv2.imwrite(
                    str(
                        OUTPUT_DIR /
                        "normal_baseline.jpg"
                    ),
                    visual
                )

            for light_id in monitor.light_ids:

                current = result[
                    "brightness_readings"
                ][light_id]

                baseline = result[
                    "baseline_brightness"
                ][light_id]

                reduction = result[
                    "brightness_reduction"
                ][light_id]

                status = result[
                    "light_status"
                ][light_id]

                writer.writerow([
                    frame_number,
                    round(frame_number / fps, 3),
                    scene["scene_id"],
                    light_id,
                    baseline,
                    current,
                    reduction,
                    status
                ])

                if status == "POSSIBLE DIMMING":

                    dimming_counts[light_id] += 1

                if status == "POSSIBLE LIGHT FAILURE":

                    failure_counts[light_id] += 1

                    if light_id not in first_failures:

                        first_failures[light_id] = {

                            "frame": frame_number,

                            "time": frame_number / fps,

                            "baseline": baseline,

                            "current": current,

                            "reduction": reduction
                        }

                        print("\nPOSSIBLE FAILURE DETECTED")
                        print("-" * 75)

                        print("Streetlight:", light_id)
                        print("Frame:", frame_number)

                        print(
                            f"Time: "
                            f"{frame_number / fps:.2f}s"
                        )

                        print("Baseline:", baseline)
                        print("Current:", current)

                        print(
                            f"Reduction: {reduction:.2f}%"
                        )

                        visual = (
                            monitor.draw_monitoring_positions(
                                frame
                            )
                        )

                        x1, y1, x2, y2 = (
                            monitor.get_light_regions(
                                frame
                            )[light_id]
                        )

                        cv2.rectangle(
                            visual,
                            (x1, y1),
                            (x2, y2),
                            (0, 0, 255),
                            3
                        )

                        cv2.putText(
                            visual,
                            f"{light_id}: POSSIBLE FAILURE",
                            (15, 35),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.7,
                            (0, 0, 255),
                            2
                        )

                        cv2.imwrite(
                            str(
                                OUTPUT_DIR /
                                f"{light_id}_failure.jpg"
                            ),
                            visual
                        )

            if frame_number % 24 == 0:

                print("\nFRAME:", frame_number)
                print("-" * 75)

                for light_id in monitor.light_ids:

                    current = result[
                        "brightness_readings"
                    ][light_id]

                    reduction = result[
                        "brightness_reduction"
                    ][light_id]

                    status = result[
                        "light_status"
                    ][light_id]

                    reduction_text = (
                        f"{reduction:.2f}%"
                        if reduction is not None
                        else "N/A"
                    )

                    print(
                        f"{light_id}: "
                        f"Brightness={current:.2f}, "
                        f"Reduction={reduction_text}, "
                        f"Status={status}"
                    )

            frame_number += 1

finally:

    cap.release()


print("\n" + "=" * 75)
print("FINAL FAULT DETECTION SUMMARY")
print("=" * 75)

print("Total processed frames:", frame_number)

for light_id in monitor.light_ids:

    print(
        f"{light_id}: "
        f"Failure frames={failure_counts[light_id]}, "
        f"Dimming frames={dimming_counts[light_id]}"
    )


print("\nFIRST FAILURE RECORDS")
print("-" * 75)

if first_failures:

    for light_id, record in first_failures.items():

        print(
            f"{light_id}: "
            f"Frame={record['frame']}, "
            f"Time={record['time']:.2f}s, "
            f"Reduction={record['reduction']:.2f}%"
        )

else:

    print("No possible light failures detected.")


expected_failure = "SL1" in first_failures

unexpected_failures = [
    light_id
    for light_id in first_failures
    if light_id != "SL1"
]


print("\nVALIDATION")
print("-" * 75)

print(
    "SL1 failure detected:",
    "PASS" if expected_failure else "FAIL"
)

print(
    "No unexpected light failures:",
    "PASS" if not unexpected_failures else "FAIL"
)

print("Unexpected failures:", unexpected_failures)

print("\nCSV saved:", csv_path)

print("\nAutomatic light failure test completed.")

if not expected_failure or unexpected_failures:
    raise SystemExit(1)
