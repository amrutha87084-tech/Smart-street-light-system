import json
import math

from detection.streetlight_tracking import (
    track_streetlight_candidates
)

from detection.streetlight_selection import (
    filter_streetlight_candidates,
    select_six_streetlights
)


VIDEO_PATH = "input_videos/Complete_light_failure.mp4"

CALIBRATION_PATH = (
    "data/streetlight_calibrations/"
    "complete_light_failure.json"
)


tracking_result = track_streetlight_candidates(
    video_path=VIDEO_PATH,
    sample_interval=0.5,
    max_duration=5,
    distance_threshold=0.006,
    confidence=0.20
)


filtered_result = filter_streetlight_candidates(
    tracking_result["tracks"]
)


selection_result = select_six_streetlights(
    filtered_result["accepted"],
    road_center=0.5,
    min_confidence=0.60,
    edge_margin=0.05
)


print("\nAUTOMATIC SIX STREETLIGHT SELECTION")
print("=" * 65)

print("Success:", selection_result["success"])
print("Message:", selection_result["message"])

if not selection_result["success"]:
    raise SystemExit(1)


with open(CALIBRATION_PATH, "r") as file:
    manual_calibration = json.load(file)


print("\nSELECTED STREETLIGHTS")
print("-" * 65)

passed = 0

LIGHT_IDS = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]

for light_id in LIGHT_IDS:

    automatic = selection_result["lights"][light_id]
    manual = manual_calibration[light_id]

    error = math.hypot(
        automatic["x"] - manual["x"],
        automatic["y"] - manual["y"]
    )

    status = "PASS" if error <= 0.01 else "FAIL"

    if status == "PASS":
        passed += 1

    print(f"\n{light_id}")

    print(
        f"Automatic: X={automatic['x']:.4f}, "
        f"Y={automatic['y']:.4f}"
    )

    print(
        f"Manual:    X={manual['x']:.4f}, "
        f"Y={manual['y']:.4f}"
    )

    print(f"Confidence: {automatic['average_confidence']:.3f}")

    print(f"Position error: {error:.4f}")

    print("Validation:", status)


print("\n" + "=" * 65)

print(f"Correctly matched streetlights: {passed}/6")

if passed == 6:
    print("ALL SIX STREETLIGHTS PASSED POSITION VALIDATION")
else:
    print("SELECTION ALGORITHM NEEDS IMPROVEMENT")

if passed != len(LIGHT_IDS):
    raise SystemExit(1)
