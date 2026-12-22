from detection.scene_segmentation import (
    segment_video
)

from detection.streetlight_tracking import (
    track_streetlight_candidates
)

from detection.streetlight_selection import (
    filter_streetlight_candidates
)


VIDEO_PATH = "input_videos/cctv_road.mp4"


segmentation = segment_video(VIDEO_PATH)

scenes = segmentation["scenes"]

summary = []


print("\nSCENE-SPECIFIC STREETLIGHT TRACKING")
print("=" * 75)

print("Video:", VIDEO_PATH)
print("Total scenes:", len(scenes))


for scene in scenes:

    scene_id = scene["scene_id"]
    start_frame = scene["start_frame"]
    end_frame = scene["end_frame"]

    print("\n" + "=" * 75)
    print("SCENE:", scene_id)
    print("=" * 75)

    print("Start frame:", start_frame)
    print("End frame:", end_frame)

    print(
        f"Duration: {scene['duration']:.2f}s"
    )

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

    print("\nTRACKING RESULTS")
    print("-" * 75)

    print(
        "Analysis end frame:",
        tracking["analysis_end_frame"]
    )

    print(
        "Sampling interval:",
        tracking["frame_step"]
    )

    print(
        "Sampled frames:",
        tracking["sampled_frames"]
    )

    print(
        "Total tracks:",
        tracking["total_tracks"]
    )

    print(
        "Accepted candidates:",
        filtered["accepted_count"]
    )

    print(
        "Rejected candidates:",
        filtered["rejected_count"]
    )

    print("\nACCEPTED STREETLIGHT CANDIDATES")
    print("-" * 75)

    for index, candidate in enumerate(
        filtered["accepted"],
        start=1
    ):

        print(f"\nCandidate {index}")

        print(
            f"X: {candidate['x']:.4f}"
        )

        print(
            f"Y: {candidate['y']:.4f}"
        )

        print(
            f"Confidence: "
            f"{candidate['average_confidence']:.3f}"
        )

        print(
            "Observations:",
            candidate["observations"]
        )

        print(
            f"Visibility: "
            f"{candidate['visibility'] * 100:.1f}%"
        )

        print(
            "First absolute frame:",
            candidate["first_absolute_frame"]
        )

        print(
            "Last absolute frame:",
            candidate["last_absolute_frame"]
        )

        print(
            "Status:",
            candidate["selection_status"]
        )

    range_valid = (
        tracking["sampled_frames"] > 0
        and all(
            start_frame
            <= track["first_absolute_frame"]
            <= track["last_absolute_frame"]
            <= tracking["analysis_end_frame"]
            <= end_frame

            for track in tracking["tracks"]
        )
    )

    print("\nVALIDATION")
    print("-" * 75)

    print(
        "Frame boundary check:",
        "PASS" if range_valid else "FAIL"
    )

    print(
        "Minimum six accepted candidates:",
        "PASS"
        if filtered["accepted_count"] >= 6
        else "FAIL"
    )

    summary.append({

        "scene": scene_id,

        "sampled": tracking["sampled_frames"],

        "tracks": tracking["total_tracks"],

        "accepted": filtered["accepted_count"],

        "rejected": filtered["rejected_count"],

        "valid": range_valid

    })


print("\n" + "=" * 75)
print("FINAL SCENE TRACKING SUMMARY")
print("=" * 75)

print(
    f"{'Scene':<10}"
    f"{'Samples':>10}"
    f"{'Tracks':>10}"
    f"{'Accepted':>12}"
    f"{'Rejected':>12}"
    f"{'Boundary':>12}"
)

print("-" * 75)

for item in summary:

    status = "PASS" if item["valid"] else "FAIL"

    print(
        f"{item['scene']:<10}"
        f"{item['sampled']:>10}"
        f"{item['tracks']:>10}"
        f"{item['accepted']:>12}"
        f"{item['rejected']:>12}"
        f"{status:>12}"
    )

print("-" * 75)

print("Total scenes tested:", len(summary))

print(
    "\nScene-specific streetlight tracking "
    "test completed."
)

if not summary or any(not item["valid"] or item["accepted"] < 6 for item in summary):
    raise SystemExit(1)
