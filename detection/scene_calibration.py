import json

from pathlib import Path

from detection.scene_segmentation import (
    segment_video
)

from detection.streetlight_tracking import (
    track_streetlight_candidates
)

from detection.streetlight_selection import (
    filter_streetlight_candidates,
    select_six_streetlights
)


def calibrate_video_scenes(
    video_path,
    output_name=None
):

    segmentation = segment_video(video_path)

    calibrated_scenes = []

    successful_scenes = 0

    for scene in segmentation["scenes"]:

        tracking = track_streetlight_candidates(
            video_path=video_path,
            start_frame=scene["start_frame"],
            end_frame=scene["end_frame"],
            sample_interval=0.5,
            max_duration=5,
            min_samples=10,
            confidence=0.20
        )

        filtered = filter_streetlight_candidates(
            tracking["tracks"]
        )

        selection = select_six_streetlights(
            filtered["accepted"],
            min_confidence=0.50
        )

        lights = {}

        if selection["success"]:

            for light_id, light in (
                selection["lights"].items()
            ):

                lights[light_id] = {

                    "x": float(light["x"]),

                    "y": float(light["y"]),

                    "confidence": float(
                        light["average_confidence"]
                    ),

                    "visibility": float(
                        light["visibility"]
                    ),

                    "observations": int(
                        light["observations"]
                    ),

                    "selection_status":
                        light["selection_status"]

                }

            successful_scenes += 1

        scene_result = {

            **scene,

            "calibration_success":
                selection["success"],

            "calibration_message":
                selection["message"],

            "validation_status":
                "VISUAL VALIDATION REQUIRED"
                if selection["success"]
                else "MANUAL CALIBRATION REQUIRED",

            "sampled_frames":
                tracking["sampled_frames"],

            "total_tracks":
                tracking["total_tracks"],

            "accepted_candidates":
                filtered["accepted_count"],

            "rejected_candidates":
                filtered["rejected_count"],

            "lights": lights

        }

        calibrated_scenes.append(scene_result)

    result = {

        "video_name": Path(video_path).name,

        "fps": segmentation["fps"],

        "total_frames":
            segmentation["total_frames"],

        "duration":
            segmentation["duration"],

        "total_scenes":
            segmentation["total_scenes"],

        "successful_scenes":
            successful_scenes,

        "failed_scenes":
            segmentation["total_scenes"]
            - successful_scenes,

        "scenes": calibrated_scenes

    }

    if output_name is not None:

        output_dir = Path(
            "data/streetlight_calibrations/scenes"
        )

        output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        filename = Path(output_name).stem

        output_path = (
            output_dir / f"{filename}.json"
        )

        with open(
            output_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                result,
                file,
                indent=4
            )

        result["saved_path"] = str(output_path)

    return result


def get_scene_for_frame(
    calibration,
    frame_number
):

    for scene in calibration["scenes"]:

        if (
            scene["start_frame"]
            <= frame_number
            <= scene["end_frame"]
        ):

            return scene

    return None