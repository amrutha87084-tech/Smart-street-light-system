import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from detection.calibration_manager import load_calibration
from detection.streetlight_monitor import StreetlightMonitor

calibration = load_calibration(
    "data/streetlight_calibrations/low_traffic.json"
)

monitor = StreetlightMonitor(calibration)

baseline = {
    "SL1": 165,
    "SL2": 53,
    "SL3": 63,
    "SR1": 162,
    "SR2": 56,
    "SR3": 30
}

scenarios = {
    "NORMAL": 0.95,
    "DIMMING": 0.50,
    "FAILURE": 0.05
}

for scenario, factor in scenarios.items():

    print(f"\n{scenario} TEST")
    print("-" * 40)

    for light_id, normal in baseline.items():

        current = normal * factor

        status = monitor.classify_brightness(
            light_id, normal, current
        )

        print(f"{light_id}: {status}")