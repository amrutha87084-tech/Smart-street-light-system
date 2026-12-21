import cv2

from detection.scene_change_detection import (
    SceneChangeDetector
)


def segment_video(
    video_path,
    threshold=0.05,
    cooldown_frames=15
):

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise ValueError("Unable to open video.")

    fps = cap.get(cv2.CAP_PROP_FPS)

    if fps <= 0:
        fps = 25

    detector = SceneChangeDetector(
        threshold=threshold,
        cooldown_frames=cooldown_frames
    )

    scenes = []

    frame_number = 0
    scene_start = 0
    scene_id = 1

    def create_scene(
        scene_id,
        start_frame,
        end_frame
    ):

        total_frames = (
            end_frame - start_frame + 1
        )

        return {
            "scene_id": scene_id,
            "start_frame": start_frame,
            "end_frame": end_frame,
            "total_frames": total_frames,
            "start_time": start_frame / fps,
            "end_time": (end_frame + 1) / fps,
            "duration": total_frames / fps
        }

    try:

        while True:

            ret, frame = cap.read()

            if not ret:
                break

            result = detector.detect(
                frame,
                frame_number
            )

            if result["scene_changed"]:

                scenes.append(
                    create_scene(
                        scene_id,
                        scene_start,
                        frame_number - 1
                    )
                )

                scene_id += 1

                scene_start = frame_number

            frame_number += 1

        if frame_number > scene_start:

            scenes.append(
                create_scene(
                    scene_id,
                    scene_start,
                    frame_number - 1
                )
            )

    finally:

        cap.release()

    return {
        "video_path": str(video_path),
        "fps": fps,
        "total_frames": frame_number,
        "duration": frame_number / fps,
        "total_scenes": len(scenes),
        "scenes": scenes
    }