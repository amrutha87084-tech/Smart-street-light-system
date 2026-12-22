import cv2

from pathlib import Path

from detection.scene_calibration import (
    calibrate_video_scenes,
    get_scene_for_frame
)


from tests.calibration_fixtures import LIGHT_IDS, calibration_videos

OUTPUT_DIR = Path(
    "output/streetlight_tests/final_calibrations"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

video_files = calibration_videos()

total_scenes = 0
successful_scenes = 0
failed_scenes = 0
total_lights = 0
saved_previews = 0
preview_failures = 0

summary = []


print("\nALL VIDEO AUTOMATIC CALIBRATION TEST")
print("=" * 75)


for video_path in video_files:

    print("\n" + "=" * 75)
    print("VIDEO:", video_path.name)
    print("=" * 75)

    result = calibrate_video_scenes(
        video_path=str(video_path)
    )

    video_success = 0

    total_scenes += result["total_scenes"]

    print("Total scenes:", result["total_scenes"])

    if not result["scenes"]:
        print("FAIL: no usable scenes found.")
        failed_scenes += 1
        continue

    cap = cv2.VideoCapture(str(video_path))

    for scene in result["scenes"]:

        scene_id = scene["scene_id"]

        print("\nSCENE:", scene_id)

        print(
            "Frame range:",
            scene["start_frame"],
            "-",
            scene["end_frame"]
        )

        lights = scene["lights"]

        valid_ids = (
            lights.keys() == LIGHT_IDS
        )

        valid_coordinates = all(
            0 <= light["x"] < 1
            and 0 <= light["y"] < 1

            for light in lights.values()
        )

        start_scene = get_scene_for_frame(
            result,
            scene["start_frame"]
        )

        end_scene = get_scene_for_frame(
            result,
            scene["end_frame"]
        )

        valid_lookup = (
            start_scene is not None
            and end_scene is not None
            and start_scene["scene_id"] == scene_id
            and end_scene["scene_id"] == scene_id
        )

        valid = (
            scene["calibration_success"]
            and valid_ids
            and valid_coordinates
            and valid_lookup
        )

        print(
            "Calibration:",
            "PASS" if valid else "FAIL"
        )

        if not valid:

            failed_scenes += 1

            print("Manual calibration required.")

            continue

        successful_scenes += 1
        video_success += 1
        total_lights += len(lights)

        for light_id, light in lights.items():

            print(
                f"{light_id}: "
                f"X={light['x']:.4f}, "
                f"Y={light['y']:.4f}, "
                f"Confidence="
                f"{light['confidence']:.3f}"
            )

        cap.set(
            cv2.CAP_PROP_POS_FRAMES,
            scene["start_frame"]
        )

        ret, frame = cap.read()

        if not ret:

            print("Unable to read preview frame.")
            preview_failures += 1

            continue

        height, width = frame.shape[:2]

        for light_id, light in lights.items():

            x = int(light["x"] * width)
            y = int(light["y"] * height)

            color = (
                (0, 255, 255)
                if light_id.startswith("SL")
                else (0, 255, 0)
            )

            cv2.circle(
                frame,
                (x, y),
                12,
                color,
                2
            )

            cv2.circle(
                frame,
                (x, y),
                3,
                (0, 0, 255),
                -1
            )

            cv2.putText(
                frame,
                light_id,
                (
                    max(0, x - 15),
                    max(20, y - 18)
                ),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                color,
                2
            )

        cv2.putText(
            frame,
            f"Scene {scene_id}",
            (15, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2
        )

        output_path = OUTPUT_DIR / (
            f"{video_path.stem}"
            f"_scene_{scene_id}.jpg"
        )

        if cv2.imwrite(str(output_path), frame):

            saved_previews += 1

            print("Preview saved:", output_path)

        else:

            print("Preview save failed.")
            preview_failures += 1

    cap.release()

    summary.append({
        "video": video_path.name,
        "scenes": result["total_scenes"],
        "passed": video_success
    })



print("\n" + "=" * 75)
print("FINAL CALIBRATION SUMMARY")
print("=" * 75)


for item in summary:

    print(
        f"{item['video']}: "
        f"{item['passed']}/{item['scenes']} "
        f"scenes passed"
    )


print("\nTotal videos:", len(video_files))
print("Total scenes:", total_scenes)
print("Successful scenes:", successful_scenes)
print("Failed scenes:", failed_scenes)
print("Total selected light positions:", total_lights)
print("Saved previews:", saved_previews)
print("Preview failures:", preview_failures)

print("\nAll video calibration test completed.")

if failed_scenes or preview_failures:
    raise SystemExit(1)
