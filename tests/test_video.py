import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from detection.video_processor import process_video

VIDEO_PATH = "input_videos/low_traffic.mp4"

def show_traffic(info):
    print(
        f"Frame: {info['frame_number']} | "
        f"Vehicles: {info['vehicle_count']} | "
        f"Pedestrians: {info['pedestrian_count']} | "
        f"Density: {info['traffic_density']}"
    )

try:
    output = process_video(VIDEO_PATH, on_frame=show_traffic)
    print("\nVideo processed successfully!")
    print("Output video:", output)

except Exception as error:
    raise SystemExit(f"Video processing failed: {error}") from error
