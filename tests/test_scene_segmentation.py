from pathlib import Path

from detection.scene_segmentation import (
    segment_video
)


INPUT_DIR = Path("input_videos")

video_files = sorted(INPUT_DIR.glob("*.mp4"))

passed_videos = 0
total_scenes = 0


print("\nSCENE SEGMENTATION TEST")
print("=" * 70)


for video_path in video_files:

    print("\n" + "=" * 70)
    print("VIDEO:", video_path.name)
    print("=" * 70)

    result = segment_video(video_path)

    print("FPS:", result["fps"])
    print("Total frames:", result["total_frames"])

    print(
        f"Duration: {result['duration']:.2f}s"
    )

    print("Total scenes:", result["total_scenes"])

    scenes = result["scenes"]

    covered_frames = 0
    expected_start = 0
    valid = True

    for scene in scenes:

        print("\nSCENE", scene["scene_id"])
        print("-" * 50)

        print("Start frame:", scene["start_frame"])
        print("End frame:", scene["end_frame"])
        print("Total frames:", scene["total_frames"])

        print(
            f"Start time: {scene['start_time']:.2f}s"
        )

        print(
            f"End time: {scene['end_time']:.2f}s"
        )

        print(
            f"Duration: {scene['duration']:.2f}s"
        )

        if scene["start_frame"] != expected_start:
            valid = False

        if scene["end_frame"] < scene["start_frame"]:
            valid = False

        expected_count = (
            scene["end_frame"]
            - scene["start_frame"] + 1
        )

        if scene["total_frames"] != expected_count:
            valid = False

        covered_frames += scene["total_frames"]

        expected_start = scene["end_frame"] + 1

    if covered_frames != result["total_frames"]:
        valid = False

    if expected_start != result["total_frames"]:
        valid = False

    if not scenes:
        valid = False

    print("\nVALIDATION")
    print("-" * 50)

    print("Covered frames:", covered_frames)

    if valid:

        print("Frame continuity: PASS")
        print("Missing frames: NONE")
        print("Overlapping frames: NONE")

        passed_videos += 1

    else:

        print("Frame continuity: FAIL")

    total_scenes += result["total_scenes"]


print("\n" + "=" * 70)
print("FINAL SEGMENTATION SUMMARY")
print("=" * 70)

print("Total videos:", len(video_files))
print("Passed videos:", passed_videos)
print("Failed videos:", len(video_files) - passed_videos)
print("Total scenes:", total_scenes)

print("\nScene segmentation test completed.")

if not video_files or passed_videos != len(video_files):
    raise SystemExit(1)
