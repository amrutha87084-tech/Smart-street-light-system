from detection.scene_calibration import (
    calibrate_video_scenes,
    get_scene_for_frame
)


VIDEO_PATH = "input_videos/cctv_road.mp4"


print("\nAUTOMATIC SCENE CALIBRATION TEST")
print("=" * 65)


result = calibrate_video_scenes(
    video_path=VIDEO_PATH,
    output_name="cctv_road"
)


print("\nVideo:", result["video_name"])
print("Total frames:", result["total_frames"])
print("Total scenes:", result["total_scenes"])
print("Successful scenes:", result["successful_scenes"])
print("Failed scenes:", result["failed_scenes"])


for scene in result["scenes"]:

    print("\n" + "=" * 65)
    print("SCENE:", scene["scene_id"])
    print("=" * 65)

    print("Start frame:", scene["start_frame"])
    print("End frame:", scene["end_frame"])

    print(
        "Calibration success:",
        scene["calibration_success"]
    )

    print("Status:", scene["validation_status"])

    print("Total selected lights:", len(scene["lights"]))

    for light_id, light in scene["lights"].items():

        print(
            f"{light_id}: "
            f"X={light['x']:.4f}, "
            f"Y={light['y']:.4f}, "
            f"Confidence={light['confidence']:.3f}"
        )


print("\nFRAME LOOKUP VALIDATION")
print("=" * 65)


expected_scenes = {
    0: 1,
    29: 1,
    30: 2,
    316: 2,
    317: 3,
    616: 3,
    617: None
}


lookup_ok = True
for frame_number, expected in expected_scenes.items():

    scene = get_scene_for_frame(
        result,
        frame_number
    )

    actual = (
        scene["scene_id"]
        if scene is not None
        else None
    )

    lookup_ok &= actual == expected
    status = "PASS" if actual == expected else "FAIL"

    print(
        f"Frame {frame_number}: "
        f"Scene={actual}, "
        f"Expected={expected}, "
        f"{status}"
    )


print("\nJSON FILE")
print("=" * 65)

print("Saved:", result.get("saved_path"))

print("\nAutomatic scene calibration test completed.")

if not lookup_ok or result["successful_scenes"] != 3 or result["failed_scenes"]:
    raise SystemExit(1)
