import math
import sys
from pathlib import Path

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from detection.calibration_manager import load_calibration
from tests.calibration_fixtures import LOW_TRAFFIC_PROFILE, load_low_traffic_lights


flat_profile = LOW_TRAFFIC_PROFILE.parent.parent / "auto_low_traffic.json"
lights = load_calibration(flat_profile)
scene_lights = load_low_traffic_lights()
if lights.keys() != scene_lights.keys():
    raise SystemExit("The low-traffic calibration profiles contain different streetlight IDs.")

print(f"Loaded {flat_profile} and compared it with {LOW_TRAFFIC_PROFILE}.")
for light_id, position in lights.items():
    expected = scene_lights[light_id]
    distance = math.hypot(position["x"] - expected["x"], position["y"] - expected["y"])
    if not distance <= 0.004:
        raise SystemExit(f"{light_id} does not line up with the low-traffic scene profile.")
    print(f"{light_id}: normalized offset {distance:.5f}")
print(f"Total calibrated lights: {len(lights)}")
