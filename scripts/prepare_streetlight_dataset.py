
import cv2
import os

VIDEO_FOLDER = "input_videos"
OUTPUT_FOLDER = "data/dataset/streetlight/images"

VIDEOS = [
    "empty_road.mp4",
    "high_to_medium_traffic.mp4",
    "low_traffic.mp4",
    "cctv_road.mp4"
]

SAMPLE_INTERVAL = 0.5

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

total_saved = 0

for video_name in VIDEOS:

    video_path = os.path.join(VIDEO_FOLDER, video_name)

    print("\nProcessing:", video_name)

    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        print("ERROR: Could not open video.")
        continue

    fps = cap.get(cv2.CAP_PROP_FPS)

    if fps <= 0:
        fps = 24

    frame_step = max(1, int(fps * SAMPLE_INTERVAL))

    frame_number = 0
    saved = 0

    while True:

        ret, frame = cap.read()

        if not ret:
            break

        if frame_number % frame_step == 0:

            filename = (
                os.path.splitext(video_name)[0]
                + "_"
                + str(frame_number).zfill(5)
                + ".jpg"
            )

            output_path = os.path.join(
                OUTPUT_FOLDER,
                filename
            )

            cv2.imwrite(output_path, frame)

            saved += 1
            total_saved += 1

        frame_number += 1

    cap.release()

    print("Frames extracted:", saved)

print("\nDataset preparation completed.")
print("Total images:", total_saved)
print("Saved inside:", OUTPUT_FOLDER)

