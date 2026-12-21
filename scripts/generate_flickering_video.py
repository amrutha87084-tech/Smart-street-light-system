import cv2
import json
import numpy as np
from pathlib import Path


INPUT_VIDEO = Path("input_videos/low_traffic.mp4")

OUTPUT_VIDEO = Path("input_videos/Flickering.mp4")

CALIBRATION_PATH = Path(
    "data/streetlight_calibrations/scenes/low_traffic.json"
)

TARGET_LIGHT = "SL2"

MIN_BRIGHTNESS = 0.20

FLICKER_FREQUENCY = 2.0

FLICKER_START = 2.0

FLICKER_END = 7.0


# Load existing streetlight calibration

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


# Locate SL2

center_x = int(position["x"] * width)
center_y = int(position["y"] * height)

radius_x = max(8, int(width * 0.025))
radius_y = max(8, int(height * 0.025))


# Create smooth elliptical mask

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


# Preserve a small amount of lamp-head illumination

lamp_distance = (
    ((xx - center_x) / 4.0) ** 2
    +
    ((yy - center_y) / 3.0) ** 2
)

lamp_core = np.exp(
    -0.5 * lamp_distance
).astype(np.float32)

mask = mask * (1.0 - 0.20 * lamp_core)

mask = mask[:, :, np.newaxis]


# Define flickering behaviour

def get_brightness_factor(time_seconds):

    # Normal operation before flickering

    if time_seconds < FLICKER_START:
        return 1.0

    # Normal operation after recovery

    if time_seconds >= FLICKER_END:
        return 1.0

    # Repeated brightness fluctuations

    elapsed = time_seconds - FLICKER_START

    phase = (
        elapsed * FLICKER_FREQUENCY
    ) % 1.0

    if phase < 0.5:
        return 1.0

    return MIN_BRIGHTNESS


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

bright_frames = 0

dim_frames = 0

brightness_transitions = 0

previous_factor = None


print("\nGENERATING FLICKERING STREETLIGHT VIDEO")
print("=" * 70)

print("Input:", INPUT_VIDEO)
print("Output:", OUTPUT_VIDEO)
print("Target streetlight:", TARGET_LIGHT)
print("FPS:", fps)
print("Resolution:", width, "x", height)
print("Streetlight center:", center_x, center_y)
print("Flickering frequency:", FLICKER_FREQUENCY, "Hz")
print("Flickering start:", FLICKER_START, "seconds")
print("Flickering end:", FLICKER_END, "seconds")


# Process video frames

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
                1.0 - mask * (1.0 - brightness_factor)
            )

            modified_frame = (
                frame.astype(np.float32) * adjustment
            )

            modified_frame = np.clip(
                modified_frame,
                0,
                255
            ).astype(np.uint8)

            dim_frames += 1

        else:

            modified_frame = frame

            bright_frames += 1


        # Record brightness transitions

        if (
            previous_factor is not None
            and brightness_factor != previous_factor
        ):

            brightness_transitions += 1

            print(
                f"Time={time_seconds:.3f}s | "
                f"Frame={frame_number} | "
                f"{TARGET_LIGHT} brightness="
                f"{brightness_factor * 100:.1f}%"
            )

        previous_factor = brightness_factor

        writer.write(modified_frame)

        frame_number += 1

finally:

    cap.release()
    writer.release()


# Final generation summary

print("\n" + "=" * 70)
print("FLICKERING VIDEO GENERATION COMPLETED")
print("=" * 70)

print("Target streetlight:", TARGET_LIGHT)
print("Total frames:", frame_number)

print(
    "Duration:",
    round(frame_number / fps, 2),
    "seconds"
)

print("Normal brightness frames:", bright_frames)
print("Reduced brightness frames:", dim_frames)
print("Brightness transitions:", brightness_transitions)
print("Saved video:", OUTPUT_VIDEO)
