import cv2
from pathlib import Path

from detection.streetlight_tracking import (
    track_streetlight_candidates
)

from detection.streetlight_selection import (
    filter_streetlight_candidates,
    select_six_streetlights
)


from tests.calibration_fixtures import calibration_videos

OUTPUT_DIR = Path(
    "output/streetlight_tests/all_videos"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

video_files = calibration_videos()

results = []


def draw_selected_lights(frame, lights):

    output = frame.copy()

    height, width = frame.shape[:2]

    for light_id, position in lights.items():

        x = int(position["x"] * width)
        y = int(position["y"] * height)

        color = (0, 255, 255)

        cv2.circle(
            output,
            (x, y),
            10,
            color,
            2
        )

        cv2.circle(
            output,
            (x, y),
            2,
            color,
            -1
        )

        label_x = max(5, x - 15)
        label_y = max(25, y - 20)

        # Black outline improves label visibility
        cv2.putText(
            output,
            light_id,
            (label_x, label_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 0, 0),
            4
        )

        cv2.putText(
            output,
            light_id,
            (label_x, label_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2
        )

    return output


print("\nALL VIDEO CALIBRATION TEST")
print("=" * 70)

print("Total videos found:", len(video_files))


for video_path in video_files:

    print("\n" + "=" * 70)
    print("VIDEO:", video_path.name)
    print("=" * 70)

    try:

        tracking_result = track_streetlight_candidates(
            video_path=str(video_path),
            sample_interval=0.5,
            max_duration=5,
            distance_threshold=0.006,
            confidence=0.20
        )

        filtered_result = filter_streetlight_candidates(
            tracking_result["tracks"]
        )

        print(
            "Total tracks:",
            tracking_result["total_tracks"]
        )

        print(
            "Accepted:",
            filtered_result["accepted_count"]
        )

        print(
            "Rejected:",
            filtered_result["rejected_count"]
        )

        selection_result = select_six_streetlights(
            filtered_result["accepted"],
            min_confidence=0.60,
            edge_margin=0.05,
            min_group_gap=0.03
        )

        print("Success:", selection_result["success"])
        print("Message:", selection_result["message"])

        if not selection_result["success"]:

            results.append(
                (video_path.name, "SELECTION FAILED")
            )

            continue

        selected_lights = selection_result["lights"]

        print(
            "Estimated separation centre:",
            round(selection_result["estimated_center"], 3)
        )

        print(
            "Group gap:",
            round(selection_result["group_gap"], 3)
        )

        print("\nSELECTED STREETLIGHTS")

        for light_id, position in selected_lights.items():

            print(
                f"{light_id}: "
                f"X={position['x']:.4f}, "
                f"Y={position['y']:.4f}, "
                f"Confidence="
                f"{position['average_confidence']:.3f}"
            )

        cap = cv2.VideoCapture(str(video_path))

        ret, frame = cap.read()

        cap.release()

        if not ret:

            results.append(
                (video_path.name, "FRAME READ FAILED")
            )

            continue

        visual = draw_selected_lights(
            frame,
            selected_lights
        )

        output_path = OUTPUT_DIR / (
            video_path.stem + "_calibration.jpg"
        )

        if cv2.imwrite(str(output_path), visual):

            print("\nSaved:", output_path)

            results.append(
                (video_path.name, "VISUAL CHECK REQUIRED")
            )

        else:

            results.append(
                (video_path.name, "IMAGE SAVE FAILED")
            )

    except Exception as error:

        print("ERROR:", error)

        results.append(
            (video_path.name, "ERROR")
        )


print("\n" + "=" * 70)
print("FINAL CALIBRATION TEST SUMMARY")
print("=" * 70)

for video_name, status in results:

    print(f"{video_name}: {status}")


successful = sum(
    status == "VISUAL CHECK REQUIRED"
    for _, status in results
)

print("\nSuccessful provisional selections:", successful)

print("Total videos tested:", len(results))

print("\nAll video calibration tests completed.")

if successful != len(video_files):
    raise SystemExit(1)
