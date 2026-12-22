
import cv2
import csv
import os
import math
import numpy as np

from detection.vehicle_detection import detect_objects
from detection.streetlight_pipeline import StreetlightPipeline
from detection.video_annotations import VideoAnnotator

from automation.light_simulation import StreetlightSimulation
from automation.energy_analysis import EnergyAnalyzer


LIGHT_IDS = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]


# ----------------------------------------
# BRIGHTNESS VALIDATION
# ----------------------------------------

def clamp_brightness(value):

    value = float(value)

    if not math.isfinite(value):

        raise ValueError(
            "Brightness must be a finite number."
        )

    return max(0.0, min(100.0, value))


# ----------------------------------------
# LEGACY GLOW FUNCTION
# Retained for existing dashboard support
# ----------------------------------------

def apply_streetlight_glow(
    frame,
    brightness,
    previous_glow=None
):

    height, width = frame.shape[:2]

    glow_layer = np.zeros_like(frame)

    if brightness > 0:

        gray = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2GRAY
        )

        upper_region = gray[
            :int(height * 0.75), :
        ]

        _, mask = cv2.threshold(
            upper_region,
            220,
            255,
            cv2.THRESH_BINARY
        )

        kernel = np.ones(
            (3, 3),
            np.uint8
        )

        mask = cv2.morphologyEx(
            mask,
            cv2.MORPH_OPEN,
            kernel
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

            x, y, w, h = cv2.boundingRect(
                contour
            )

            if (
                w > width * 0.12
                or h > height * 0.12
            ):

                continue

            center_x = x + w // 2

            center_y = y + h // 2

            radius = max(

                15,

                int(
                    min(width, height) * 0.045
                )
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

        intensity = (
            brightness / 100
        ) * 0.65

        glow_layer = np.clip(

            glow_layer.astype(np.float32)
            * intensity,

            0,

            255

        ).astype(np.uint8)

    if (
        previous_glow is not None
        and brightness > 0
    ):

        glow_layer = cv2.addWeighted(

            previous_glow,

            0.85,

            glow_layer,

            0.15,

            0
        )

    result = cv2.add(
        frame,
        glow_layer
    )

    return result, glow_layer


# ----------------------------------------
# TRAFFIC DENSITY
# ----------------------------------------

def calculate_traffic_density(
    vehicle_count,
    pedestrian_count
):

    total = vehicle_count + pedestrian_count

    if total <= 2:

        return "Low"

    elif total <= 5:

        return "Medium"

    return "High"


# ----------------------------------------
# VEHICLE AND PEDESTRIAN DETECTION
# ----------------------------------------

def process_traffic_frame(original_frame):

    frame = original_frame.copy()

    detections = detect_objects(
        original_frame.copy()
    )

    vehicle_count = 0

    pedestrian_count = 0

    for item in detections:

        label = item["label"]

        confidence = item["confidence"]

        x1, y1, x2, y2 = map(
            int,
            item["box"]
        )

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

            0.35,

            (0, 255, 0),

            1
        )

    density = calculate_traffic_density(

        vehicle_count,

        pedestrian_count
    )

    return {

        "vehicle_count": vehicle_count,

        "pedestrian_count": pedestrian_count,

        "traffic_density": density,

        "processed_frame": frame
    }


# ----------------------------------------
# INDIVIDUAL SIMULATED BRIGHTNESS
# ----------------------------------------

def calculate_individual_light_states(
    simulation_result,
    pipeline_result,
    is_day=False
):

    light_states = {}

    for light_id in LIGHT_IDS:

        simulation_light = simulation_result[
            "lights"
        ][light_id]

        normal_brightness = clamp_brightness(

            simulation_light["brightness"]
        )

        target_brightness = clamp_brightness(

            simulation_light["target_brightness"]
        )

        actual_brightness = normal_brightness

        fault_info = pipeline_result.get(

            "streetlights",

            {}
        ).get(light_id, {})

        visual_status = fault_info.get(

            "visual_status",

            "MONITORING"
        )

        communication_status = fault_info.get(

            "communication_status",

            "WAITING FOR HEARTBEAT"
        )

        visual_details = fault_info.get(

            "visual_details",

            {}
        )

        measured_brightness = visual_details.get(
            "measured_brightness"
        )

        baseline_brightness = visual_details.get(
            "baseline_brightness"
        )

        brightness_reduction = visual_details.get(
            "brightness_reduction"
        )

        # Daytime operation always takes priority.

        if is_day:

            actual_brightness = 0.0

            normal_brightness = 0.0

            target_brightness = 0.0

        elif visual_status == "COMPLETE LIGHT FAILURE":

            actual_brightness = 0.0

        elif visual_status in [

            "INSUFFICIENT BRIGHTNESS",

            "FLICKERING"

        ]:

            # Use relative image brightness only
            # as a simulation adjustment factor.
            # It is not an electrical measurement.

            if (

                measured_brightness is not None

                and baseline_brightness is not None

                and baseline_brightness > 0

            ):

                ratio = (

                    measured_brightness

                    / baseline_brightness
                )

                ratio = max(
                    0.0,
                    min(1.0, ratio)
                )

                actual_brightness = (

                    normal_brightness * ratio
                )

            elif visual_status == "INSUFFICIENT BRIGHTNESS":

                actual_brightness = (

                    normal_brightness * 0.5
                )

        # Communication failure is independent.
        # It does not automatically switch a light off.

        actual_brightness = clamp_brightness(
            actual_brightness
        )

        light_states[light_id] = {

            "light_id": light_id,

            "brightness": round(
                actual_brightness,
                2
            ),

            "normal_brightness": round(
                normal_brightness,
                2
            ),

            "target_brightness": round(
                target_brightness,
                2
            ),

            "status": (

                "ON"

                if actual_brightness > 0

                else "OFF"
            ),

            "visual_status": visual_status,

            "communication_status":
                communication_status,

            "severity": fault_info.get(

                "severity",

                "MONITORING"
            ),

            "active_faults": list(

                fault_info.get(
                    "active_faults",
                    []
                )
            ),

            "measured_brightness":
                measured_brightness,

            "baseline_brightness":
                baseline_brightness,

            "brightness_reduction":
                brightness_reduction,

            "flickering_frequency_hz":

                visual_details.get(
                    "flickering_frequency_hz"
                )
        }

    daytime = pipeline_result.get("daytime_result")

    if is_day and daytime is not None:

        for light_id, light in light_states.items():

            state = daytime["streetlights"][light_id]

            light.update({

                "observed_lamp_status":
                    state["observed_status"],

                "confirmed_lamp_status":
                    state["confirmed_status"],

                "daytime_on_fault":
                    state["daytime_fault"]
            })

    return light_states


# ----------------------------------------
# LEGACY INFORMATION PANEL
# ----------------------------------------

def draw_legacy_panel(
    frame,
    traffic_info,
    brightness
):

    height, width = frame.shape[:2]

    cv2.putText(

        frame,

        (
            f"Vehicles: "
            f'{traffic_info["vehicle_count"]} | '
            f"People: "
            f'{traffic_info["pedestrian_count"]}'
        ),

        (10, 30),

        cv2.FONT_HERSHEY_SIMPLEX,

        0.6,

        (255, 255, 255),

        2
    )

    panel_x = max(
        0,
        width - 310
    )

    cv2.rectangle(

        frame,

        (panel_x, 10),

        (width - 5, 65),

        (30, 30, 30),

        -1
    )

    cv2.putText(

        frame,

        f"Brightness: {brightness:.1f}%",

        (panel_x + 8, 42),

        cv2.FONT_HERSHEY_SIMPLEX,

        0.6,

        (0, 255, 255),

        2
    )

    bar_x = panel_x + 8

    bar_y = 75

    bar_width = max(

        0,

        width - bar_x - 10
    )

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

            (
                bar_x + filled_width,
                bar_y + 12
            ),

            (0, 255, 255),

            -1
        )

    return frame


# ----------------------------------------
# MAIN VIDEO PROCESSOR
# ----------------------------------------

def process_video(
    video_path,
    on_frame=None,
    integrated_mode=False,
    is_day=False,
    communication_failures=None,
    on_processed_frame=None,
    return_details=False,
    manual_calibration_path=None,
    output_dir="output",
):

    manual_daytime = manual_calibration_path is not None

    if manual_daytime and not (integrated_mode and is_day):

        raise ValueError(
            "Manual daytime calibration requires integrated day mode."
        )

    video_path = str(video_path)

    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():

        cap.release()

        raise ValueError(
            "Unable to open the uploaded video."
        )

    fps = cap.get(
        cv2.CAP_PROP_FPS
    )

    if not math.isfinite(fps) or fps <= 0:

        fps = 25.0

    width = int(

        cap.get(
            cv2.CAP_PROP_FRAME_WIDTH
        )
    )

    height = int(

        cap.get(
            cv2.CAP_PROP_FRAME_HEIGHT
        )
    )

    if width <= 0 or height <= 0:

        cap.release()

        raise ValueError(
            "Invalid video resolution."
        )

    if width % 2 or height % 2:
        cap.release()
        raise ValueError(
            f"Input video is {width}×{height}. MP4 export requires an even "
            "width and height to preserve the frame dimensions. "
            "Use a video with even dimensions."
        )

    total_frames = int(

        cap.get(
            cv2.CAP_PROP_FRAME_COUNT
        )
    )

    delta_time = 1.0 / fps

    frame_duration_hours = (

        delta_time / 3600
    )

    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "processed_traffic.mp4")
    csv_path = os.path.join(output_dir, "traffic_results.csv")
    streetlight_csv_path = os.path.join(output_dir, "streetlight_results.csv")

    pipeline = None

    simulation = None

    energy_analyzer = None

    annotator = None

    initialization = None

    previous_glow = None

    frame_number = 0

    out = None

    streetlight_file = None

    streetlight_writer = None

    latest_result = None

    try:

        # --------------------------------
        # INITIALIZE INTEGRATED MODULES
        # --------------------------------

        if integrated_mode:

            print(
                "\nStarting integrated video processing..."
            )

            pipeline = StreetlightPipeline(

                video_path=video_path,

                is_day=is_day,

                communication_failures=
                    communication_failures,

                manual_calibration_path=
                    manual_calibration_path
            )

            initialization = pipeline.initialize()

            simulation = StreetlightSimulation()

            energy_analyzer = EnergyAnalyzer(

                rated_power=100
            )

            annotator = VideoAnnotator()

        else:

            print(
                "\nStarting legacy video processing..."
            )

        # --------------------------------
        # CREATE OUTPUT VIDEO
        # --------------------------------

        fourcc = cv2.VideoWriter_fourcc(
            *"mp4v"
        )

        out = cv2.VideoWriter(

            output_path,

            fourcc,

            fps,

            (width, height)
        )

        if not out.isOpened():

            raise ValueError(
                "Unable to create the output video."
            )

        # --------------------------------
        # INDIVIDUAL STREETLIGHT CSV
        # --------------------------------

        if integrated_mode:

            streetlight_file = open(

                streetlight_csv_path,

                "w",

                newline="",

                encoding="utf-8"
            )

            streetlight_writer = csv.writer(

                streetlight_file
            )

            streetlight_writer.writerow([

                "Frame Number",

                "Frame Index",

                "Time Seconds",

                "Scene ID",

                "Streetlight ID",

                "Lighting Condition",

                "Calibration Successful",

                "Simulated Brightness Percent",

                "Normal Brightness Percent",

                "Target Brightness Percent",

                "Simulated Light Status",

                "Measured Image Brightness",

                "Baseline Image Brightness",

                "Image Brightness Reduction Percent",

                "Visual Status",

                "Communication Status",

                "Severity",

                "Active Faults",

                "Flickering Frequency Hz",

                "Energy Consumed kWh"
            ] + ([
                "Observed Lamp Status",
                "Confirmed Lamp Status",
                "Daytime ON Fault",
                "Energy Reporting Basis"
            ] if manual_daytime else []))

        # --------------------------------
        # TRAFFIC CSV
        # --------------------------------

        with open(

            csv_path,

            "w",

            newline="",

            encoding="utf-8"

        ) as csv_file:

            csv_writer = csv.writer(
                csv_file
            )

            traffic_header = [

                "Frame Number",

                "Vehicle Count",

                "Pedestrian Count",

                "Traffic Density",

                "Streetlight Brightness"
            ]

            if integrated_mode:

                traffic_header.extend([

                    "Frame Index",

                    "Time Seconds",

                    "Scene ID",

                    "Target Brightness",

                    "Healthy Streetlights",

                    "Faulty Streetlights",

                    "Monitoring Streetlights",

                    "Active Faults",

                    "Calibration Successful",

                    "Monitoring Status"
                ])

            csv_writer.writerow(
                traffic_header
            )

            # --------------------------------
            # PROCESS VIDEO FRAME BY FRAME
            # --------------------------------

            while True:

                ret, original_frame = cap.read()

                if not ret:

                    break

                frame_index = frame_number

                frame_number += 1

                # Preserve the original frame.
                # Frame index is zero-based.

                pipeline_result = None

                if integrated_mode:

                    pipeline_result = pipeline.process_frame(

                        original_frame=original_frame,

                        frame_number=frame_index
                    )

                traffic_info = process_traffic_frame(

                    original_frame
                )

                traffic_info.update({

                    "frame_number": frame_number,

                    "frame_index": frame_index,

                    "time_seconds": round(

                        frame_index / fps,

                        3
                    ),

                    "fps": fps,

                    "total_frames": total_frames,

                    "original_frame":
                        original_frame.copy()
                })

                frame = traffic_info[
                    "processed_frame"
                ]

                # --------------------------------
                # INTEGRATED PROCESSING
                # --------------------------------

                if integrated_mode:

                    simulation_result = simulation.simulate(

                        is_day=is_day,

                        vehicle_count=traffic_info[
                            "vehicle_count"
                        ],

                        pedestrian_count=traffic_info[
                            "pedestrian_count"
                        ],

                        traffic_density=traffic_info[
                            "traffic_density"
                        ],

                        delta_time=delta_time
                    )

                    light_states = calculate_individual_light_states(

                        simulation_result,

                        pipeline_result,

                        is_day=is_day
                    )

                    target_brightness = float(

                        simulation_result[
                            "target_brightness"
                        ]
                    )

                    brightness = round(

                        sum(

                            light["brightness"]

                            for light in
                            light_states.values()

                        ) / len(LIGHT_IDS),

                        2
                    )

                    if manual_daytime:
                        target_brightness = 0.0

                    # Calculate energy for each
                    # individual logical streetlight.

                    for light_id in LIGHT_IDS:

                        light = light_states[
                            light_id
                        ]

                        energy_result = energy_analyzer.calculate_energy(

                            light_id=light_id,

                            brightness=light[
                                "brightness"
                            ],

                            duration_hours=
                                frame_duration_hours,

                            normal_brightness=light[
                                "normal_brightness"
                            ]
                        )

                        light["energy"] = (
                            energy_result
                        )

                        streetlight_writer.writerow([

                            frame_number,

                            frame_index,

                            traffic_info[
                                "time_seconds"
                            ],

                            pipeline_result[
                                "scene_id"
                            ],

                            light_id,

                            "Day" if is_day else "Night",

                            pipeline_result[
                                "calibration_success"
                            ],

                            light["brightness"],

                            light["normal_brightness"],

                            light["target_brightness"],

                            light["status"],

                            light["measured_brightness"],

                            light["baseline_brightness"],

                            light["brightness_reduction"],

                            light["visual_status"],

                            light["communication_status"],

                            light["severity"],

                            " | ".join(
                                light["active_faults"]
                            ),

                            light[
                                "flickering_frequency_hz"
                            ],

                            energy_result[
                                "energy_consumed_kwh"
                            ]
                        ] + ([
                            light.get(
                                "observed_lamp_status",
                                "UNKNOWN"
                            ),

                            light.get(
                                "confirmed_lamp_status",
                                "UNKNOWN"
                            ),

                            light.get("daytime_on_fault"),

                            "SIMULATED CONTROLLED OUTPUT"

                        ] if manual_daytime else []))

                    # Generate fully annotated frame.

                    frame = annotator.annotate_frame(

                        frame=frame,

                        traffic_info=traffic_info,

                        pipeline_result=pipeline_result,

                        light_states=light_states,

                        target_brightness=
                            target_brightness,

                        is_day=is_day,

                        delta_time=delta_time
                    )

                    fault_summary = pipeline_result[
                        "fault_summary"
                    ]

                    energy_summary = (
                        energy_analyzer.get_summary()
                    )

                    traffic_info.update({

                        "processed_frame": frame,

                        "brightness": brightness,

                        "target_brightness":
                            target_brightness,

                        "light_states": light_states,

                        "pipeline_result":
                            pipeline_result,

                        "simulation_result":
                            simulation_result,

                        "fault_summary":
                            fault_summary,

                        "new_events":
                            pipeline_result["new_events"],

                        "fault_events":
                            pipeline_result["fault_events"],

                        "energy_summary":
                            energy_summary,

                        "is_day": is_day,

                        "integrated_mode": True
                    })

                    csv_writer.writerow([

                        frame_number,

                        traffic_info[
                            "vehicle_count"
                        ],

                        traffic_info[
                            "pedestrian_count"
                        ],

                        traffic_info[
                            "traffic_density"
                        ],

                        brightness,

                        frame_index,

                        traffic_info[
                            "time_seconds"
                        ],

                        pipeline_result[
                            "scene_id"
                        ],

                        target_brightness,

                        fault_summary[
                            "healthy_count"
                        ],

                        fault_summary[
                            "faulty_count"
                        ],

                        fault_summary[
                            "monitoring_count"
                        ],

                        fault_summary[
                            "total_active_faults"
                        ],

                        pipeline_result[
                            "calibration_success"
                        ],

                        pipeline_result[
                            "monitoring_status"
                        ]
                    ])

                    if manual_daytime:

                        traffic_info["daytime_result"] = (
                            pipeline_result.get(
                                "daytime_result"
                            )
                        )

                        traffic_info["energy_reporting_basis"] = (
                            "SIMULATED CONTROLLED OUTPUT"
                        )

                    for event in pipeline_result[
                        "new_events"
                    ]:

                        print(

                            f'Frame {event["frame_number"]} | '

                            f'{event["time_seconds"]:.3f}s | '

                            f'{event["light_id"]} | '

                            f'{event["event_type"]} | '

                            f'{event["status"]}'
                        )

                    # In integrated mode, on_frame
                    # receives the finished result.
                    # Callback brightness overrides
                    # are deliberately ignored.

                    if on_frame is not None:

                        callback_info = traffic_info.copy()

                        callback_info["processed_frame"] = (
                            frame.copy()
                        )

                        on_frame(callback_info)

                # --------------------------------
                # LEGACY PROCESSING
                # --------------------------------

                else:

                    callback_result = {}

                    if on_frame is not None:

                        callback_result = (

                            on_frame(traffic_info)

                            or {}
                        )

                    brightness = clamp_brightness(

                        callback_result.get(

                            "brightness",

                            0
                        )
                    )

                    if is_day:

                        brightness = 0.0

                    frame, previous_glow = apply_streetlight_glow(

                        frame,

                        brightness,

                        previous_glow
                    )

                    frame = draw_legacy_panel(

                        frame,

                        traffic_info,

                        brightness
                    )

                    traffic_info.update({

                        "processed_frame": frame,

                        "brightness": brightness,

                        "integrated_mode": False
                    })

                    csv_writer.writerow([

                        frame_number,

                        traffic_info[
                            "vehicle_count"
                        ],

                        traffic_info[
                            "pedestrian_count"
                        ],

                        traffic_info[
                            "traffic_density"
                        ],

                        brightness
                    ])

                # --------------------------------
                # WRITE FINAL VIDEO FRAME
                # --------------------------------

                out.write(frame)

                latest_result = traffic_info

                # Fully processed preview callback.

                if on_processed_frame is not None:

                    preview_info = traffic_info.copy()

                    preview_info["processed_frame"] = (
                        frame.copy()
                    )

                    on_processed_frame(preview_info)

                if frame_number <= 10:

                    print(

                        f"Frame {frame_number}: "

                        f"Brightness = {brightness:.2f}%"
                    )

                elif frame_number % 50 == 0:

                    print(

                        f"Processed {frame_number} "

                        f"of {total_frames} frames"
                    )

        if frame_number == 0:

            raise ValueError(
                "No video frames were processed."
            )

    finally:

        cap.release()

        if out is not None:

            out.release()

        if streetlight_file is not None:

            streetlight_file.close()

    # ----------------------------------------
    # FINAL PROCESSING SUMMARY
    # ----------------------------------------

    print("\nVideo processing completed!")

    print(
        "Processed frames:",
        frame_number
    )

    print(
        "Output video:",
        output_path
    )

    print(
        "Traffic report:",
        csv_path
    )

    if integrated_mode:

        print(

            "Individual streetlight report:",

            streetlight_csv_path
        )

    if return_details:

        details = {

            "output_path": output_path,

            "csv_path": csv_path,

            "streetlight_csv_path": (

                streetlight_csv_path

                if integrated_mode

                else None
            ),

            "processed_frames": frame_number,

            "fps": fps,

            "width": width,

            "height": height,

            "integrated_mode": integrated_mode,

            "is_day": is_day,

            "initialization": initialization,

            "pipeline_summary": (

                pipeline.get_summary()

                if pipeline is not None

                else None
            ),

            "energy_summary": (

                energy_analyzer.get_summary()

                if energy_analyzer is not None

                else None
            ),

            "fault_records": (

                pipeline.get_fault_records()

                if pipeline is not None

                else []
            ),

            "final_light_states": (

                latest_result.get(
                    "light_states",
                    {}
                )

                if latest_result is not None

                else {}
            )
        }

        if manual_daytime:

            details["manual_calibration_path"] = str(
                manual_calibration_path
            )

            details["energy_reporting_basis"] = (
                "SIMULATED CONTROLLED OUTPUT"
            )

        return details

    # Preserve existing dashboard return type.

    return output_path
