from detection.streetlight_tracking import (
    track_streetlight_candidates
)


VIDEO_PATH = "input_videos/Complete_light_failure.mp4"

result = track_streetlight_candidates(
    video_path=VIDEO_PATH,
    sample_interval=0.5,
    max_duration=5,
    distance_threshold=0.006,
    confidence=0.20
)

print("\nMULTI-FRAME STREETLIGHT TRACKING TEST")
print("=" * 65)

print("Sampled frames:", result["sampled_frames"])
print("Total tracked candidates:", result["total_tracks"])

print("-" * 65)

for i, track in enumerate(result["tracks"], start=1):

    print(f"\nTRACK {i}")

    print("X:", round(track["x"], 3))
    print("Y:", round(track["y"], 3))

    print(
        "Average confidence:",
        round(track["average_confidence"], 3)
    )

    print("Observations:", track["observations"])

    print(
        "Visibility:",
        round(track["visibility"] * 100, 2),
        "%"
    )

    print("First frame:", track["first_frame"])
    print("Last frame:", track["last_frame"])

print("\n" + "=" * 65)
print("Tracking test completed successfully.")