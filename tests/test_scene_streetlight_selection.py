import cv2

from pathlib import Path

from detection.scene_segmentation import (
    segment_video
)

from detection.streetlight_tracking import (
    track_streetlight_candidates
)

from detection.streetlight_selection import (
    filter_streetlight_candidates,
    select_six_streetlights
)


VIDEO_PATH = "input_videos/cctv_road.mp4"

OUTPUT_DIR = Path(
    "output/streetlight_tests/scene_calibrations"
)

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


segmentation = segment_video(VIDEO_PATH)

scenes = segmentation["scenes"]

successful_scenes = 0


print("\nSCENE-SPECIFIC STREETLIGHT SELECTION")
print("=" * 70)


for scene in scenes:

    scene_id = scene["scene_id"]
    start_frame = scene["start_frame"]
    end_frame = scene["end_frame"]

    print("\n" + "=" * 70)
    print("SCENE:", scene_id)
    print("=" * 70)

    print("Start frame:", start_frame)
    print("End frame:", end_frame)

    tracking = track_streetlight_candidates(
        video_path=VIDEO_PATH,
        start_frame=start_frame,
        end_frame=end_frame,
        sample_interval=0.5,
        max_duration=5,
        min_samples=10,
        confidence=0.20
    )

    filtered = filter_streetlight_candidates(
        tracking["tracks"]
    )

    selection = select_six_streetlights(
        filtered["accepted"],
        min_confidence=0.50
    )

    print("\nSelection status:")
    print(selection["message"])

    if not selection["success"]:

        print("Manual calibration required.")

        continue

    lights = selection["lights"]

    print("\nSELECTED STREETLIGHTS")
    print("-" * 70)

    for light_id, light in lights.items():

        print(
            f"{light_id}: "
            f"X={light['x']:.4f}, "
            f"Y={light['y']:.4f}, "
            f"Confidence="
            f"{light['average_confidence']:.3f}"
        )

    cap = cv2.VideoCapture(VIDEO_PATH)

    if not cap.isOpened():

        print("Unable to open video.")

        continue

    cap.set(
        cv2.CAP_PROP_POS_FRAMES,
        start_frame
    )

    ret, frame = cap.read()

    cap.release()

    if not ret:

        print("Unable to read scene frame.")

        continue

    height, width = frame.shape[:2]

    visual = frame.copy()

    for light_id, light in lights.items():

        x = int(light["x"] * width)
        y = int(light["y"] * height)

        if light_id.startswith("SL"):

            color = (0, 255, 255)

        else:

            color = (0, 255, 0)

        cv2.circle(
            visual,
            (x, y),
            12,
            color,
            2
        )

        cv2.circle(
            visual,
            (x, y),
            3,
            (0, 0, 255),
            -1
        )

        cv2.putText(
            visual,
            light_id,
            (max(0, x - 15), max(20, y - 18)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            color,
            2
        )

    cv2.putText(
        visual,
        f"Scene {scene_id} | Frame {start_frame}",
        (15, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 255, 255),
        2
    )

    output_path = OUTPUT_DIR / (
        f"scene_{scene_id}_calibration.jpg"
    )

    if cv2.imwrite(str(output_path), visual):

        print("\nSaved:", output_path)

        successful_scenes += 1

    else:

        print("Unable to save calibration image.")


print("\n" + "=" * 70)
print("FINAL SELECTION SUMMARY")
print("=" * 70)

print("Total scenes:", len(scenes))

print(
    "Successful selection previews:",
    successful_scenes
)

print(
    "Failed selection previews:",
    len(scenes) - successful_scenes
)

print("\nScene streetlight selection test completed.")

if not scenes or successful_scenes != len(scenes):
    raise SystemExit(1)
