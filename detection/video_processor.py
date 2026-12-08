
import cv2
import csv
import os

from detection.vehicle_detection import detect_objects


def process_video(video_path, on_frame=None):

    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        raise ValueError("Unable to open the uploaded video.")

    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    if fps <= 0:
        fps = 25

    os.makedirs("output", exist_ok=True)

    frame_number = 0

    output_path = "output/processed_traffic.mp4"
    csv_path = "output/traffic_results.csv"

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")

    out = cv2.VideoWriter(
        output_path,
        fourcc,
        fps,
        (width, height)
    )

    csv_file = open(
        csv_path,
        "w",
        newline="",
        encoding="utf-8"
    )

    csv_writer = csv.writer(csv_file)

    csv_writer.writerow([
        "Frame Number",
        "Vehicle Count",
        "Pedestrian Count",
        "Traffic Density"
    ])

    try:

        while True:

            ret, frame = cap.read()

            if not ret:
                break

            frame_number += 1

            detections = detect_objects(frame)

            vehicle_count = 0
            pedestrian_count = 0

            for item in detections:

                label = item["label"]
                confidence = item["confidence"]

                x1, y1, x2, y2 = item["box"]

                if label == "person":
                    pedestrian_count += 1
                else:
                    vehicle_count += 1

                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (0, 255, 0),
                    2
                )

                cv2.putText(
                    frame,
                    f"{label} {confidence:.2f}",
                    (x1, max(y1 - 10, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 255, 0),
                    2
                )

            total = vehicle_count + pedestrian_count

            if total == 0:
                density = "Low"
            elif total <= 5:
                density = "Medium"
            else:
                density = "High"

            cv2.putText(
                frame,
                f"Vehicles: {vehicle_count} | People: {pedestrian_count}",
                (20, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2
            )

            out.write(frame)

            traffic_info = {
                "frame_number": frame_number,
                "vehicle_count": vehicle_count,
                "pedestrian_count": pedestrian_count,
                "traffic_density": density,
                "processed_frame": frame
            }

            csv_writer.writerow([
                frame_number,
                vehicle_count,
                pedestrian_count,
                density
            ])

            if on_frame is not None:
                on_frame(traffic_info)

    finally:

        cap.release()
        out.release()
        csv_file.close()

    print("Video processing completed!")
    print("Output video:", output_path)
    print("Traffic report:", csv_path)

    return output_path
