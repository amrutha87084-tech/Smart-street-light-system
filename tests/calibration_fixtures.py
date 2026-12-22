import argparse
import json
from pathlib import Path


LOW_TRAFFIC_VIDEO = Path("input_videos/low_traffic.mp4")
LOW_TRAFFIC_PROFILE = Path("data/streetlight_calibrations/scenes/low_traffic.json")
LIGHT_IDS = {"SL1", "SL2", "SL3", "SR1", "SR2", "SR3"}
NIGHTTIME_VIDEOS = tuple(Path("input_videos") / name for name in (
    "cctv_road.mp4",
    "Complete_light_failure.mp4",
    "empty_road.mp4",
    "Flickering.mp4",
    "high_to_medium_traffic.mp4",
    "Insufficient_brightness.mp4",
    "low_traffic.mp4",
))


def load_low_traffic_lights():
    profile = json.loads(LOW_TRAFFIC_PROFILE.read_text(encoding="utf-8"))
    if profile["video_name"] != LOW_TRAFFIC_VIDEO.name or len(profile["scenes"]) != 1:
        raise ValueError("Expected the single-scene calibration for low_traffic.mp4.")

    scene = profile["scenes"][0]
    if (scene["scene_id"] != 1 or not scene["calibration_success"]
            or scene["start_frame"] != 0
            or scene["end_frame"] != profile["total_frames"] - 1):
        raise ValueError("Expected a successful calibration covering all of low_traffic.mp4.")

    lights = scene["lights"]
    if lights.keys() != LIGHT_IDS:
        raise ValueError("Expected six streetlight IDs in the low-traffic calibration.")
    points = {(position["x"], position["y"]) for position in lights.values()}
    if len(points) != len(LIGHT_IDS) or not all(0 <= x < 1 and 0 <= y < 1 for x, y in points):
        raise ValueError("Expected six distinct normalized low-traffic lamp positions.")
    return lights


def calibration_videos():
    parser = argparse.ArgumentParser(description="Check automatic calibration of the selected videos.")
    parser.add_argument("videos", type=Path, nargs="*", help="Defaults to the bundled nighttime videos.")
    return parser.parse_args().videos or NIGHTTIME_VIDEOS
