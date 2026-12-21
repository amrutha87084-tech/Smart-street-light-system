import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from detection.calibration_manager import load_calibration

CALIBRATION_FILE = "data/streetlight_calibrations/low_traffic.json"

lights = load_calibration(CALIBRATION_FILE)

print("\nCALIBRATION LOADED SUCCESSFULLY")

for light_id, position in lights.items():
    print(
        light_id,
        "X:", position["x"],
        "Y:", position["y"]
    )

print("\nTOTAL MONITORED LIGHTS:", len(lights))
