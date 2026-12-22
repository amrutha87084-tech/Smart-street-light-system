@'
import cv2
import numpy as np
from pathlib import Path

from detection.calibration_manager import load_calibration

# Input and output paths

input_path = Path("input_videos/day_traffic.mp4")

output_path = Path(
    "input_videos/day_traffic_lights_on_synthetic.mp4"
)

calibration_path = (
    "data/streetlight_calibrations/day_traffic.json"
)

# Load all six calibrated streetlight positions

positions = load_calibration(calibration_path)

LIGHTS_ON = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]

if not input_path.exists():
    raise FileNotFoundError(input_path)

cap = cv2.VideoCapture(str(input_path))

if not cap.isOpened():
    raise ValueError("Unable to open daytime video.")

fps = cap.get(cv2.CAP_PROP_FPS)

if fps <= 0:
    fps = 24

width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

fourcc = cv2.VideoWriter_fourcc(*"mp4v")

out = cv2.VideoWriter(
    str(output_path),
    fourcc,
    fps,
    (width, height)
)

if not out.isOpened():
    cap.release()
    raise ValueError("Unable to create output video.")

print("=" * 70)
print("GENERATING DAYTIME STREETLIGHTS ON VIDEO")
print("=" * 70)

print("Resolution:", width, "x", height)
print("FPS:", fps)
print("Total frames:", total_frames)
print("Lights illuminated:", LIGHTS_ON)

frame_number = 0

try:

    while True:

        ret, frame = cap.read()

        if not ret:
            break

        result = frame.copy()

        glow_layer = np.zeros_like(frame)

        for light_id in LIGHTS_ON:

            position = positions[light_id]

            x = round(position["x"] * width)
            y = round(position["y"] * height)

            lamp_number = int(light_id[-1])

            base_radius = {
                1: 7,
                2: 5,
                3: 3
            }[lamp_number]

            radius = max(
                2,
                round(base_radius * width / 1280)
            )

            # Soft warm glow around the lamp head

            cv2.circle(
                glow_layer,
                (x, y),
                radius * 2,
                (110, 190, 255),
                -1
            )

        # Blur the glow for a softer appearance

        glow_layer = cv2.GaussianBlur(
            glow_layer,
            (0, 0),
            sigmaX=5,
            sigmaY=5
        )

        result = cv2.addWeighted(
            result,
            1.0,
            glow_layer,
            0.40,
            0
        )

        # Create the illuminated lamp cores

        for light_id in LIGHTS_ON:

            position = positions[light_id]

            x = round(position["x"] * width)
            y = round(position["y"] * height)

            lamp_number = int(light_id[-1])

            base_radius = {
                1: 7,
                2: 5,
                3: 3
            }[lamp_number]

            radius = max(
                2,
                round(base_radius * width / 1280)
            )

            cv2.circle(
                result,
                (x, y),
                radius,
                (235, 250, 255),
                -1,
                cv2.LINE_AA
            )

        out.write(result)

        frame_number += 1

        if frame_number % 24 == 0:

            print(
                f"Processed {frame_number} "
                f"of {total_frames} frames"
            )

finally:

    cap.release()
    out.release()

print("\n" + "=" * 70)
print("VIDEO GENERATION COMPLETED")
print("=" * 70)

print("Processed frames:", frame_number)
print("Illuminated streetlights:", len(LIGHTS_ON))
print("Video duration:", round(frame_number / fps, 2), "seconds")
print("Output video:", output_path)
print("Original video preserved: Yes")

'@ | python -