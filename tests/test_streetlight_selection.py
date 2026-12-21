from detection.streetlight_tracking import (
    track_streetlight_candidates
)

from detection.streetlight_selection import (
    filter_streetlight_candidates
)


VIDEO_PATH = "input_videos/Complete_light_failure.mp4"

tracking_result = track_streetlight_candidates(
    video_path=VIDEO_PATH,
    sample_interval=0.5,
    max_duration=5,
    distance_threshold=0.006,
    confidence=0.20
)

result = filter_streetlight_candidates(
    tracking_result["tracks"]
)

print("\nSTREETLIGHT CANDIDATE FILTERING TEST")
print("=" * 65)

print("Total candidates:", tracking_result["total_tracks"])
print("Accepted candidates:", result["accepted_count"])
print("Rejected candidates:", result["rejected_count"])

print("\nACCEPTED CANDIDATES")
print("-" * 65)

for i, candidate in enumerate(result["accepted"], start=1):

    print(
        f"Candidate {i}:",
        f"X={candidate['x']:.3f},",
        f"Y={candidate['y']:.3f},",
        f"Confidence={candidate['average_confidence']:.3f},",
        f"Visibility={candidate['visibility'] * 100:.1f}%,",
        f"Status={candidate['selection_status']}"
    )

print("\nREJECTED CANDIDATES")
print("-" * 65)

for i, candidate in enumerate(result["rejected"], start=1):

    print(
        f"Candidate {i}:",
        f"X={candidate['x']:.3f},",
        f"Y={candidate['y']:.3f},",
        f"Confidence={candidate['average_confidence']:.3f},",
        f"Visibility={candidate['visibility'] * 100:.1f}%"
    )

print("\n" + "=" * 65)
print("Candidate filtering test completed.")