
import cv2
import csv
import os
import numpy as np

from detection.vehicle_detection import detect_objects


def apply_streetlight_glow(frame, brightness, previous_glow=None):

    height, width = frame.shape[:2]

    glow_layer = np.zeros_like(frame)

    if brightness > 0:

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        upper_region = gray[:int(height * 0.75), :]

        _, mask = cv2.threshold(
            upper_region, 220, 255, cv2.THRESH_BINARY
        )

        kernel = np.ones((3, 3), np.uint8)

        mask = cv2.morphologyEx(
            mask, cv2.MORPH_OPEN, kernel
        )

        contours, _ = cv2.findContours(
            mask,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )

        for contour in contours:

            area = cv2.contourArea(contour)

            if area < 3 or area > 800:
                continue

            x, y, w, h = cv2.boundingRect(contour)

            if w > width * 0.12 or h > height * 0.12:
                continue

            center_x = x + w // 2
            center_y = y + h // 2

            radius = max(
                15,
                int(min(width, height) * 0.045)
            )

            cv2.circle(
                glow_layer,
                (center_x, center_y),
                radius,
                (80, 180, 255),
                -1
            )

        glow_layer = cv2.GaussianBlur(
            glow_layer,
            (0, 0),
            sigmaX=18,
            sigmaY=18
        )

        intensity = (brightness / 100) * 0.65

        glow_layer = np.clip(
            glow_layer.astype(np.float32) * intensity,
            0,
            255
        ).astype(np.uint8)

    if previous_glow is not None:

        glow_layer = cv2.addWeighted(
            previous_glow,
            0.85,
            glow_layer,
            0.15,
            0
        )

    result = cv2.add(frame, glow_layer)

    return result, glow_layer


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

    if not out.isOpened():
        cap.release()
        raise ValueError("Unable to create the output video.")

    previous_glow = None

    try:

        with open(
            csv_path,
            "w",
            newline="",
            encoding="utf-8"
        ) as csv_file:

            csv_writer = csv.writer(csv_file)

            csv_writer.writerow([
                "Frame Number",
                "Vehicle Count",
                "Pedestrian Count",
                "Traffic Density",
                "Streetlight Brightness"
            ])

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

                if total <= 2:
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

                traffic_info = {
                    "frame_number": frame_number,
                    "vehicle_count": vehicle_count,
                    "pedestrian_count": pedestrian_count,
                    "traffic_density": density,
                    "processed_frame": frame
                }

                callback_result = {}

                if on_frame is not None:
                    callback_result = on_frame(traffic_info) or {}

                brightness = float(
                    callback_result.get("brightness", 0)
                )

                brightness = max(0, min(100, brightness))

                # Print brightness diagnostics for first 10 frames
                if frame_number <= 10:
                    print(
                        f"Frame {frame_number}: "
                        f"Callback brightness = {brightness}%"
                    )

                # Save traffic and brightness information

                csv_writer.writerow([
                    frame_number,
                    vehicle_count,
                    pedestrian_count,
                    density,
                    brightness
                ])

                # Apply streetlight glow

                frame, previous_glow = apply_streetlight_glow(
                    frame,
                    brightness,
                    previous_glow
                )

                # Brightness information panel

                cv2.rectangle(
                    frame,
                    (width - 310, 10),
                    (width - 10, 65),
                    (30, 30, 30),
                    -1
                )

                cv2.putText(
                    frame,
                    f"Streetlight Brightness: {brightness:.1f}%",
                    (width - 300, 45),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 255, 255),
                    2
                )

                # Brightness bar

                bar_x = width - 300
                bar_y = 75
                bar_width = 280

                cv2.rectangle(
                    frame,
                    (bar_x, bar_y),
                    (bar_x + bar_width, bar_y + 12),
                    (100, 100, 100),
                    -1
                )

                filled_width = int(
                    bar_width * brightness / 100
                )

                if filled_width > 0:

                    cv2.rectangle(
                        frame,
                        (bar_x, bar_y),
                        (bar_x + filled_width, bar_y + 12),
                        (0, 255, 255),
                        -1
                    )

                out.write(frame)

    finally:

        cap.release()
        out.release()

    print("Video processing completed!")
    print("Output video:", output_path)
    print("Traffic report:", csv_path)

    return output_path
