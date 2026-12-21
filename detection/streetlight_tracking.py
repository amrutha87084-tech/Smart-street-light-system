import cv2
import math

from detection.streetlight_detection import (
    detect_candidates
)


def calculate_distance(point1, point2):

    return math.hypot(
        point1["x"] - point2["x"],
        point1["y"] - point2["y"]
    )


def track_streetlight_candidates(
    video_path,
    sample_interval=0.5,
    max_duration=5,
    distance_threshold=0.006,
    confidence=0.20,
    start_frame=0,
    end_frame=None,
    min_samples=10
):

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise ValueError("Unable to open video.")

    fps = cap.get(cv2.CAP_PROP_FPS)

    if fps <= 0:
        fps = 25

    total_frames = int(
        cap.get(cv2.CAP_PROP_FRAME_COUNT)
    )

    start_frame = max(0, int(start_frame))

    if end_frame is None:
        end_frame = total_frames - 1

    end_frame = min(
        int(end_frame),
        total_frames - 1
    )

    if start_frame > end_frame:

        cap.release()

        raise ValueError(
            "Invalid scene frame range."
        )

    scene_length = (
        end_frame - start_frame + 1
    )

    analysis_frames = min(
        scene_length,
        max(1, int(fps * max_duration))
    )

    analysis_end = (
        start_frame + analysis_frames - 1
    )

    normal_step = max(
        1,
        int(fps * sample_interval)
    )

    adaptive_step = max(
        1,
        analysis_frames // max(1, min_samples)
    )

    frame_step = min(
        normal_step,
        adaptive_step
    )

    cap.set(
        cv2.CAP_PROP_POS_FRAMES,
        start_frame
    )

    tracks = []

    frame_number = start_frame

    sampled_frames = 0

    try:

        while frame_number <= analysis_end:

            ret, frame = cap.read()

            if not ret:
                break

            relative_frame = (
                frame_number - start_frame
            )

            if relative_frame % frame_step == 0:

                sampled_frames += 1

                candidates = detect_candidates(
                    frame,
                    conf=confidence
                )

                candidates.sort(
                    key=lambda item: item["confidence"],
                    reverse=True
                )

                matched_tracks = set()

                for candidate in candidates:

                    best_index = None

                    best_distance = (
                        distance_threshold
                    )

                    for index, track in enumerate(
                        tracks
                    ):

                        if index in matched_tracks:
                            continue

                        distance = calculate_distance(
                            candidate,
                            track
                        )

                        if distance < best_distance:

                            best_distance = distance

                            best_index = index

                    if best_index is not None:

                        track = tracks[best_index]

                        count = track["observations"]

                        track["x"] = (
                            track["x"] * count
                            + candidate["x"]
                        ) / (count + 1)

                        track["y"] = (
                            track["y"] * count
                            + candidate["y"]
                        ) / (count + 1)

                        track["confidence_sum"] += (
                            candidate["confidence"]
                        )

                        track["observations"] += 1

                        track["last_frame"] = (
                            relative_frame
                        )

                        track["last_absolute_frame"] = (
                            frame_number
                        )

                        matched_tracks.add(
                            best_index
                        )

                    else:

                        tracks.append({

                            "x": candidate["x"],

                            "y": candidate["y"],

                            "confidence_sum":
                                candidate["confidence"],

                            "observations": 1,

                            "first_frame":
                                relative_frame,

                            "last_frame":
                                relative_frame,

                            "first_absolute_frame":
                                frame_number,

                            "last_absolute_frame":
                                frame_number

                        })

                        matched_tracks.add(
                            len(tracks) - 1
                        )

            frame_number += 1

    finally:

        cap.release()

    for track in tracks:

        track["average_confidence"] = (
            track["confidence_sum"]
            / track["observations"]
        )

        track["visibility"] = (
            track["observations"]
            / max(1, sampled_frames)
        )

    tracks.sort(
        key=lambda item: item["x"]
    )

    return {

        "sampled_frames": sampled_frames,

        "total_tracks": len(tracks),

        "tracks": tracks,

        "start_frame": start_frame,

        "end_frame": end_frame,

        "analysis_end_frame": analysis_end,

        "scene_length": scene_length,

        "frame_step": frame_step,

        "fps": fps

    }