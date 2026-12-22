import cv2
import json
import csv

from pathlib import Path
from statistics import median

from detection.streetlight_monitor import StreetlightMonitor
from detection.scene_calibration import get_scene_for_frame


VIDEO_PATH = Path(
    "input_videos/Flickering.mp4"
)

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


# Temporary analysis thresholds

LOW_THRESHOLD = 0.60

HIGH_THRESHOLD = 0.80


# Load calibration

with open(CALIBRATION_PATH, "r", encoding="utf-8") as file:
    calibration = json.load(file)


# Open video

cap = cv2.VideoCapture(str(VIDEO_PATH))

if not cap.isOpened():
    raise ValueError("Unable to open flickering video.")

fps = cap.get(cv2.CAP_PROP_FPS)

if fps <= 0:
    fps = 25


# Initialize streetlight monitoring

monitor = StreetlightMonitor(
    calibration=calibration["scenes"][0]["lights"],
    fps=fps,
    baseline_duration=0.5
)


# Initialize analysis records

records = {
    light_id: {
        "brightness": [],
        "ratios": [],
        "reductions": [],
        "transitions": [],
        "low_frames": 0,
        "high_frames": 0,
        "intermediate_frames": 0,
        "current_low_run": 0,
        "maximum_low_run": 0,
        "previous_state": None
    }
    for light_id in LIGHT_IDS
}


frame_number = 0

baseline_printed = False


csv_path = OUTPUT_DIR / "flickering_brightness_analysis.csv"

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
    "Relative_Brightness_Percentage",
    "Reduction_Percentage",
    "Brightness_State",
    "Raw_Status"
])


print("\nFLICKERING BRIGHTNESS ANALYSIS")
print("=" * 75)

print("Video:", VIDEO_PATH)
print("FPS:", fps)
print("Low brightness threshold: 60% of baseline")
print("High brightness threshold: 80% of baseline")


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

        result = monitor.process_frame(frame)


        # Display baseline values

        if result["baseline_ready"] and not baseline_printed:

            print("\nBASELINE ESTABLISHED")
            print("Frame:", frame_number)

            for light_id in LIGHT_IDS:

                print(
                    f"{light_id}: "
                    f"{result['baseline_brightness'][light_id]}"
                )

            baseline_printed = True


        # Analyse all six streetlights

        for light_id in LIGHT_IDS:

            current = result["brightness_readings"][light_id]

            baseline = result["baseline_brightness"][light_id]

            reduction = result["brightness_reduction"][light_id]

            raw_status = result["light_status"][light_id]

            record = records[light_id]

            record["brightness"].append(current)

            ratio = None

            state = "CALIBRATING"


            if (
                result["baseline_ready"]
                and baseline is not None
                and baseline > 0
            ):

                ratio = current / baseline

                record["ratios"].append(ratio)

                record["reductions"].append(reduction)


                # Classify relative brightness

                if ratio <= LOW_THRESHOLD:

                    state = "LOW"

                    record["low_frames"] += 1

                    record["current_low_run"] += 1

                    record["maximum_low_run"] = max(
                        record["maximum_low_run"],
                        record["current_low_run"]
                    )

                elif ratio >= HIGH_THRESHOLD:

                    state = "HIGH"

                    record["high_frames"] += 1

                    record["current_low_run"] = 0

                else:

                    state = "INTERMEDIATE"

                    record["intermediate_frames"] += 1

                    record["current_low_run"] = 0


                # Count meaningful brightness transitions

                if state in ["LOW", "HIGH"]:

                    previous = record["previous_state"]

                    if previous is not None and previous != state:

                        transition = {
                            "frame": frame_number,
                            "time": round(frame_number / fps, 3),
                            "from": previous,
                            "to": state,
                            "brightness": current,
                            "relative_brightness": round(
                                ratio * 100,
                                2
                            )
                        }

                        record["transitions"].append(transition)

                        print(
                            f"\nTRANSITION | "
                            f"{light_id} | "
                            f"Frame={frame_number} | "
                            f"Time={frame_number / fps:.3f}s | "
                            f"{previous} -> {state} | "
                            f"Brightness={current:.2f} | "
                            f"Relative={ratio * 100:.2f}%"
                        )

                    record["previous_state"] = state


            # Save every measurement

            csv_writer.writerow([
                frame_number,
                round(frame_number / fps, 3),
                light_id,
                baseline,
                current,
                round(ratio * 100, 2)
                if ratio is not None else None,
                reduction,
                state,
                raw_status
            ])


        frame_number += 1


finally:

    cap.release()
    csv_file.close()


# Analyse transition patterns

print("\n" + "=" * 75)
print("INDIVIDUAL STREETLIGHT ANALYSIS")
print("=" * 75)


summary = {}


for light_id in LIGHT_IDS:

    record = records[light_id]

    transitions = record["transitions"]

    falling_edges = [
        item for item in transitions
        if item["from"] == "HIGH"
        and item["to"] == "LOW"
    ]

    rising_edges = [
        item for item in transitions
        if item["from"] == "LOW"
        and item["to"] == "HIGH"
    ]


    # Calculate estimated flickering frequency

    periods = []

    for index in range(1, len(falling_edges)):

        difference = (
            falling_edges[index]["frame"]
            - falling_edges[index - 1]["frame"]
        ) / fps

        if difference > 0:
            periods.append(difference)


    frequency = (
        1.0 / median(periods)
        if periods else 0.0
    )


    minimum_brightness = min(
        record["brightness"],
        default=0.0
    )

    maximum_brightness = max(
        record["brightness"],
        default=0.0
    )

    maximum_reduction = max(
        record["reductions"],
        default=0.0
    )

    longest_low_duration = (
        record["maximum_low_run"] / fps
    )


    summary[light_id] = {

        "minimum_brightness":
            round(minimum_brightness, 2),

        "maximum_brightness":
            round(maximum_brightness, 2),

        "maximum_reduction":
            round(maximum_reduction, 2),

        "low_frames":
            record["low_frames"],

        "high_frames":
            record["high_frames"],

        "intermediate_frames":
            record["intermediate_frames"],

        "total_transitions":
            len(transitions),

        "falling_edges":
            len(falling_edges),

        "rising_edges":
            len(rising_edges),

        "estimated_frequency":
            round(frequency, 3),

        "longest_low_duration":
            round(longest_low_duration, 3),

        "transition_details":
            transitions
    }


    print(f"\nStreetlight: {light_id}")

    print(
        "Minimum brightness:",
        round(minimum_brightness, 2)
    )

    print(
        "Maximum brightness:",
        round(maximum_brightness, 2)
    )

    print(
        "Maximum reduction:",
        round(maximum_reduction, 2),
        "%"
    )

    print("Low brightness frames:", record["low_frames"])

    print("High brightness frames:", record["high_frames"])

    print(
        "Intermediate frames:",
        record["intermediate_frames"]
    )

    print("Total transitions:", len(transitions))

    print("HIGH -> LOW transitions:", len(falling_edges))

    print("LOW -> HIGH transitions:", len(rising_edges))

    print(
        "Estimated frequency:",
        round(frequency, 3),
        "Hz"
    )

    print(
        "Longest continuous low brightness:",
        round(longest_low_duration, 3),
        "seconds"
    )


# Identify streetlights showing repeated fluctuations

flickering_candidates = [

    light_id for light_id in LIGHT_IDS

    if summary[light_id]["falling_edges"] >= 3

    and summary[light_id]["rising_edges"] >= 3
]


print("\n" + "=" * 75)
print("FLICKERING ANALYSIS SUMMARY")
print("=" * 75)

print("Total frames:", frame_number)

print("Total streetlights:", len(LIGHT_IDS))

print(
    "Total brightness measurements:",
    frame_number * len(LIGHT_IDS)
)

print(
    "Repeated fluctuation candidates:",
    flickering_candidates
)


# Validate expected synthetic video behaviour

checks = {

    "Frame count":
        frame_number == 240,

    "Baseline established":
        baseline_printed,

    "SL2 repeated fluctuations":
        "SL2" in flickering_candidates,

    "SL2 expected transition count":
        summary["SL2"]["total_transitions"] == 20,

    "SL2 frequency approximately 2 Hz":
        abs(
            summary["SL2"]["estimated_frequency"] - 2.0
        ) <= 0.20,

    "SL2 low intervals shorter than failure confirmation":
        summary["SL2"]["longest_low_duration"] < 0.5,

    "No unintended SL3 low brightness":
        summary["SL3"]["low_frames"] == 0,

    "Other five lights have no low brightness transitions":
        all(
            summary[light_id]["total_transitions"] == 0
            and summary[light_id]["low_frames"] == 0
            for light_id in LIGHT_IDS
            if light_id != "SL2"
        ),

    "Only SL2 identified as fluctuation candidate":
        flickering_candidates == ["SL2"]
}


print("\nFINAL VALIDATION")
print("=" * 75)


for name, passed in checks.items():

    print(
        f"{name}: "
        f"{'PASS' if passed else 'FAIL'}"
    )


print(
    "\nFINAL RESULT:",
    "PASS" if all(checks.values()) else "FAIL"
)


# Save analysis report

report_path = OUTPUT_DIR / "flickering_analysis_report.json"

report = {

    "video": str(VIDEO_PATH),

    "fps": fps,

    "total_frames": frame_number,

    "low_threshold": LOW_THRESHOLD,

    "high_threshold": HIGH_THRESHOLD,

    "streetlight_analysis": summary,

    "flickering_candidates": flickering_candidates,

    "validation": checks,

    "final_result":
        "PASS" if all(checks.values()) else "FAIL"
}


with open(report_path, "w", encoding="utf-8") as file:

    json.dump(report, file, indent=4)


print("\nMeasurements saved:", csv_path)

print("Analysis report saved:", report_path)

print("\nFlickering brightness analysis completed.")

if not all(checks.values()):
    raise SystemExit(1)
