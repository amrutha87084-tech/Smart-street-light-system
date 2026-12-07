
from detection.video_processor import process_video

VIDEO_PATH = "input_videos/road_traffic.mp4"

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
    print("Error:", error)
