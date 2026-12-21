import cv2
import json
import numpy as np
from pathlib import Path


INPUT_VIDEO = Path("input_videos/low_traffic.mp4")

OUTPUT_VIDEO = Path(
    "input_videos/Insufficient_brightness.mp4"
)

CALIBRATION_PATH = Path(
    "data/streetlight_calibrations/scenes/low_traffic.json"
)

TARGET_LIGHT = "SR2"

MIN_BRIGHTNESS = 0.50


# Load streetlight calibration

with open(CALIBRATION_PATH, "r", encoding="utf-8") as file:
    calibration = json.load(file)

position = calibration["scenes"][0]["lights"][TARGET_LIGHT]


# Open original video

cap = cv2.VideoCapture(str(INPUT_VIDEO))

if not cap.isOpened():
    raise ValueError("Unable to open input video.")

fps = cap.get(cv2.CAP_PROP_FPS)

if fps <= 0:
    fps = 25

width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))


# Locate SR2

center_x = int(position["x"] * width)
center_y = int(position["y"] * height)

radius_x = max(8, int(width * 0.025))
radius_y = max(8, int(height * 0.025))


# Create smooth elliptical dimming mask

yy, xx = np.ogrid[:height, :width]

distance = np.sqrt(
    ((xx - center_x) / (radius_x * 1.5)) ** 2
    +
    ((yy - center_y) / (radius_y * 1.5)) ** 2
)

mask = np.clip(
    (1.0 - distance) / 0.40,
    0.0,
    1.0
).astype(np.float32)

mask = cv2.GaussianBlur(
    mask,
    (5, 5),
    0
)


# Preserve visible lamp head

lamp_distance = (
    ((xx - center_x) / 4.0) ** 2
    +
    ((yy - center_y) / 3.0) ** 2
)

lamp_core = np.exp(
    -0.5 * lamp_distance
).astype(np.float32)

mask = mask * (1.0 - 0.35 * lamp_core)

mask = mask[:, :, np.newaxis]


# Define smooth brightness transitions

def get_brightness_factor(time_seconds):

    if time_seconds < 2.0:

        return 1.0

    elif time_seconds < 2.5:

        progress = (time_seconds - 2.0) / 0.5

        return 1.0 - (
            (1.0 - MIN_BRIGHTNESS) * progress
        )

    elif time_seconds < 6.5:

        return MIN_BRIGHTNESS

    elif time_seconds < 7.0:

        progress = (time_seconds - 6.5) / 0.5

        return MIN_BRIGHTNESS + (
            (1.0 - MIN_BRIGHTNESS) * progress
        )

    else:

        return 1.0


# Create output video

fourcc = cv2.VideoWriter_fourcc(*"mp4v")

writer = cv2.VideoWriter(
    str(OUTPUT_VIDEO),
    fourcc,
    fps,
    (width, height)
)

if not writer.isOpened():

    cap.release()

    raise ValueError("Unable to create output video.")


frame_number = 0

print("\nGENERATING CORRECTED DIMMING VIDEO")
print("=" * 65)

print("Target streetlight:", TARGET_LIGHT)
print("FPS:", fps)
print("Resolution:", width, "x", height)
print("Streetlight center:", center_x, center_y)


# Process frames

try:

    while True:

        ret, frame = cap.read()

        if not ret:
            break

        time_seconds = frame_number / fps

        brightness_factor = get_brightness_factor(
            time_seconds
        )

        if brightness_factor < 1.0:

            adjustment = (
                1.0
                - mask * (1.0 - brightness_factor)
            )

            modified_frame = (
                frame.astype(np.float32)
                * adjustment
            )

            modified_frame = np.clip(
                modified_frame,
                0,
                255
            ).astype(np.uint8)

        else:

            modified_frame = frame

        writer.write(modified_frame)

        if frame_number % max(1, int(fps)) == 0:

            print(
                f"Time={time_seconds:.2f}s, "
                f"{TARGET_LIGHT} target brightness="
                f"{brightness_factor * 100:.1f}%"
            )

        frame_number += 1

finally:

    cap.release()
    writer.release()


print("\n" + "=" * 65)
print("CORRECTED VIDEO GENERATION COMPLETED")
print("=" * 65)

print("Target streetlight:", TARGET_LIGHT)
print("Total frames:", frame_number)

print(
    "Duration:",
    round(frame_number / fps, 2),
    "seconds"
)

print("Saved video:", OUTPUT_VIDEO)