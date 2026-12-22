import sys
from pathlib import Path

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from detection.streetlight_monitor import StreetlightMonitor
from tests.calibration_fixtures import load_low_traffic_lights


monitor = StreetlightMonitor(load_low_traffic_lights())
baseline = {
    "SL1": 165,
    "SL2": 53,
    "SL3": 63,
    "SR1": 162,
    "SR2": 56,
    "SR3": 30,
}
scenarios = {
    "NORMAL": 0.95,
    "POSSIBLE DIMMING": 0.50,
    "POSSIBLE LIGHT FAILURE": 0.05,
}

failed = False
for expected, factor in scenarios.items():
    for light_id, normal in baseline.items():
        status = monitor.classify_brightness(light_id, normal, normal * factor)
        print(f"{light_id}: expected {expected}, observed {status}")
        if status != expected:
            failed = True

if failed:
    raise SystemExit(1)
