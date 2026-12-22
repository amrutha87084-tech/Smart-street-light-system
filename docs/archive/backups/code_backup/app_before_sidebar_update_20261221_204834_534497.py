
import streamlit as st
import cv2
import tempfile
import subprocess
import imageio_ffmpeg

from pathlib import Path

from detection.video_processor import process_video


LIGHT_IDS = [
    "SL1", "SL2", "SL3",
    "SR1", "SR2", "SR3"
]

DEFAULT_CALIBRATION = Path(
    "data/streetlight_calibrations/day_traffic.json"
)


# PAGE CONFIGURATION

st.set_page_config(
    page_title="Smart Streetlight System",
    page_icon="??",
    layout="wide"
)

st.title(
    "Smart Streetlight Automation and Fault Detection System"
)

st.caption(
    "AI-powered traffic monitoring and six-streetlight "
    "software simulation"
)


# HELPER: INDIVIDUAL STREETLIGHT TABLE

def create_light_table(light_states):

    rows = []

    for light_id in LIGHT_IDS:

        state = light_states.get(light_id, {})

        rows.append({

            "Streetlight": light_id,

            "Observed Lamp":
                state.get(
                    "observed_lamp_status",
                    "N/A"
                ),

            "Simulated Status":
                state.get(
                    "status",
                    "N/A"
                ),

            "Simulated Brightness (%)":
                state.get("brightness"),

            "Target Brightness (%)":
                state.get("target_brightness"),

            "Visual Status":
                state.get(
                    "visual_status",
                    "MONITORING"
                ),

            "Communication":
                state.get(
                    "communication_status",
                    "UNKNOWN"
                ),

            "Severity":
                state.get(
                    "severity",
                    "MONITORING"
                ),

            "Active Faults":
                ", ".join(
                    state.get("active_faults", [])
                ) or "None"
        })

    return rows


# HELPER: FAULT EVENT TABLE

def create_fault_table(records):

    return [

        {
            "Event ID": event.get("event_id"),
            "Time (s)": event.get("time_seconds"),
            "Frame": event.get("frame_number"),
            "Streetlight": event.get("light_id"),
            "Category": event.get("category"),
            "Event": event.get("event_type"),
            "Status": event.get("status"),
            "Previous Status": event.get("previous_status"),
            "Source": event.get("source")
        }

        for event in records
    ]


# SIDEBAR SETTINGS

st.sidebar.header("Monitoring Settings")

lighting = st.sidebar.radio(
    "Lighting Condition",
    ["Night", "Day"]
)

is_day = lighting == "Day"


# VIDEO SOURCE

st.sidebar.subheader("Visual Fault Simulation")

simulate_failure = st.sidebar.checkbox(
    "Simulate Complete Light Failure",
    value=False,
    disabled=is_day
)

simulate_low_brightness = st.sidebar.checkbox(
    "Simulate Insufficient Brightness",
    value=False,
    disabled=is_day
)

simulate_flickering = st.sidebar.checkbox(
    "Simulate Flickering",
    value=False,
    disabled=is_day
)

simulate_daytime_on = st.sidebar.checkbox(
    "Simulate Daytime Light ON",
    value=False,
    disabled=not is_day
)

selected_visual_faults = []

if not is_day:

    if simulate_failure:
        selected_visual_faults.append(
            "Complete Light Failure"
        )

    if simulate_low_brightness:
        selected_visual_faults.append(
            "Insufficient Brightness"
        )

    if simulate_flickering:
        selected_visual_faults.append(
            "Flickering"
        )

elif simulate_daytime_on:

    selected_visual_faults.append(
        "Daytime - Lights ON (Synthetic)"
    )

visual_conflict = len(selected_visual_faults) > 1

selected_visual_demo = (
    selected_visual_faults[0]
    if len(selected_visual_faults) == 1
    else None
)

if visual_conflict:

    st.sidebar.error(
        "Select only one visual fault demonstration."
    )

if selected_visual_demo is not None:

    source_type = "Built-in Demonstration"

    st.sidebar.info(
        "Using fault demonstration video: "
        + selected_visual_demo
    )

else:

    source_type = st.sidebar.radio(
        "Video Source",
        [
            "Upload Video",
            "Built-in Demonstration"
        ]
    )

uploaded_file = None
selected_demo = None
demo_path = None


if source_type == "Built-in Demonstration":

    if is_day:

        demos = {

            "Daytime - Lights OFF":
                "day_traffic.mp4",

            "Daytime - Lights ON (Synthetic)":
                "day_traffic_lights_on_synthetic.mp4"
        }

    else:

        demos = {

            "Empty Road":
                "empty_road.mp4",

            "Low Traffic":
                "low_traffic.mp4",

            "High to Medium Traffic":
                "high_to_medium_traffic.mp4",

            "Multiple Camera Scenes":
                "cctv_road.mp4",

            "Complete Light Failure":
                "Complete_light_failure.mp4",

            "Insufficient Brightness":
                "Insufficient_brightness.mp4",

            "Flickering":
                "Flickering.mp4"
        }

    if selected_visual_demo is not None:

        selected_demo = selected_visual_demo

        st.info(
            f"Selected fault demonstration: {selected_demo}"
        )

    else:

        selected_demo = st.selectbox(
            "Select Demonstration",
            list(demos.keys())
        )

    demo_path = Path(
        "input_videos"
    ) / demos[selected_demo]

    if demo_path.exists():

        st.caption(
            f"Selected video: {demo_path.name}"
        )

    else:

        st.warning(
            f"Video not found: {demo_path}"
        )

else:

    uploaded_file = st.file_uploader(
        "Upload road traffic video",
        type=["mp4", "avi", "mov"]
    )


# CALIBRATION SETTINGS

calibration_mode = None
calibration_upload = None
calibration_confirmed = True

st.sidebar.subheader("Streetlight Calibration")

if is_day:

    calibration_mode = st.sidebar.selectbox(

        "Daytime Calibration",

        [
            "Use Saved Daytime Calibration",
            "Upload Calibration JSON",
            "Day Mode Without Visual Monitoring"
        ]
    )

    if calibration_mode == "Upload Calibration JSON":

        calibration_upload = st.sidebar.file_uploader(
            "Upload calibration JSON",
            type=["json"]
        )

    if calibration_mode == "Use Saved Daytime Calibration":

        st.sidebar.caption(
            "Profile: day_traffic.json"
        )

        if not DEFAULT_CALIBRATION.exists():

            st.sidebar.error(
                "Saved daytime calibration not found."
            )

    if calibration_mode != (
        "Day Mode Without Visual Monitoring"
    ):

        if (
            source_type == "Upload Video"
            or calibration_mode == "Upload Calibration JSON"
        ):

            calibration_confirmed = st.sidebar.checkbox(
                "Calibration matches the selected camera view",
                value=False
            )

    else:

        st.sidebar.warning(
            "Daytime visual fault monitoring will be disabled."
        )

else:

    st.sidebar.success(
        "Automatic YOLO calibration enabled"
    )


# COMMUNICATION FAILURE SIMULATION

st.sidebar.subheader("Fault Demonstration")

st.sidebar.caption(
    "Visual faults are detected from the selected video."
)

simulate_communication = st.sidebar.checkbox(
    "Simulate Communication Failure",
    value=False
)

communication_lights = []

start_time = 2.0
end_time = 7.0

if simulate_communication:

    communication_lights = st.sidebar.multiselect(
        "Affected Streetlights",
        LIGHT_IDS,
        default=["SL1"]
    )

    start_time = st.sidebar.number_input(
        "Failure Start (seconds)",
        min_value=0.0,
        value=2.0,
        step=0.5
    )

    end_time = st.sidebar.number_input(
        "Failure End (seconds)",
        min_value=0.5,
        value=7.0,
        step=0.5
    )


# SESSION STATE

if "completed_run" not in st.session_state:

    st.session_state["completed_run"] = None


# START PROCESSING

source_available = (

    uploaded_file is not None

    if source_type == "Upload Video"

    else demo_path is not None and demo_path.exists()
)

start = st.button(
    "Start AI Detection",
    type="primary",
    disabled=(
        not source_available
        or visual_conflict
    )
)


if start:

    st.session_state["completed_run"] = None

    try:

        with tempfile.TemporaryDirectory() as temporary_dir:

            temp_dir = Path(temporary_dir)

            # PREPARE SELECTED VIDEO

            if source_type == "Upload Video":

                suffix = Path(
                    uploaded_file.name
                ).suffix

                video_path = temp_dir / (
                    "input_video" + suffix
                )

                video_path.write_bytes(
                    uploaded_file.getvalue()
                )

                source_name = uploaded_file.name

            else:

                video_path = demo_path
                source_name = demo_path.name


            # PREPARE CALIBRATION FILE

            manual_calibration_path = None

            if is_day:

                if not calibration_confirmed:

                    raise ValueError(
                        "Confirm that the calibration matches "
                        "the selected camera view."
                    )

                if calibration_mode == (
                    "Use Saved Daytime Calibration"
                ):

                    if not DEFAULT_CALIBRATION.exists():

                        raise FileNotFoundError(
                            DEFAULT_CALIBRATION
                        )

                    manual_calibration_path = str(
                        DEFAULT_CALIBRATION
                    )

                elif calibration_mode == (
                    "Upload Calibration JSON"
                ):

                    if calibration_upload is None:

                        raise ValueError(
                            "Upload a calibration JSON file."
                        )

                    calibration_file = (
                        temp_dir / "calibration.json"
                    )

                    calibration_file.write_bytes(
                        calibration_upload.getvalue()
                    )

                    manual_calibration_path = str(
                        calibration_file
                    )


            # VALIDATE VIDEO

            capture = cv2.VideoCapture(
                str(video_path)
            )

            try:

                if not capture.isOpened():

                    raise ValueError(
                        "Unable to open selected video."
                    )

                fps = capture.get(cv2.CAP_PROP_FPS)

                frame_count = int(
                    capture.get(
                        cv2.CAP_PROP_FRAME_COUNT
                    )
                )

            finally:

                capture.release()

            if fps <= 0:
                fps = 25.0

            duration = frame_count / fps


            # CONFIGURE COMMUNICATION FAILURE

            communication_failures = []

            if simulate_communication:

                if not communication_lights:

                    raise ValueError(
                        "Select at least one streetlight."
                    )

                if end_time <= start_time:

                    raise ValueError(
                        "Failure end must be after start."
                    )

                if duration > 0 and end_time > duration:

                    raise ValueError(
                        f"Failure interval exceeds video "
                        f"duration of {duration:.2f} seconds."
                    )

                for light_id in communication_lights:

                    communication_failures.append({

                        "light_id": light_id,

                        "start_time": start_time,

                        "end_time": end_time
                    })


            # LIVE DASHBOARD

            st.subheader("Live Monitoring")

            if is_day:

                st.info(
                    "Day mode: commanded brightness is 0%. "
                    "Observed illuminated lamps are reported "
                    "as daytime ON faults when manual "
                    "calibration is enabled."
                )

            else:

                st.info(
                    "Night mode: brightness adapts to "
                    "detected traffic and visual faults."
                )

            a, b, c, d = st.columns(4)

            vehicle_display = a.empty()
            pedestrian_display = b.empty()
            density_display = c.empty()
            target_display = d.empty()

            e, f, g, h = st.columns(4)

            brightness_display = e.empty()
            healthy_display = f.empty()
            faulty_display = g.empty()
            energy_display = h.empty()

            progress_display = st.progress(0.0)

            frame_display = st.empty()

            fault_display = st.empty()

            st.subheader("Individual Streetlight Monitoring")

            light_table_display = st.empty()


            # LIVE CALLBACK

            def update_dashboard(info):

                frame_number = info["frame_number"]

                total_frames = info.get(
                    "total_frames",
                    0
                )

                if total_frames > 0:

                    progress_display.progress(
                        min(
                            1.0,
                            frame_number / total_frames
                        )
                    )

                # Limit UI refreshes for performance.

                if (
                    frame_number != 1
                    and frame_number % 5 != 0
                    and frame_number != total_frames
                ):

                    return

                summary = info["fault_summary"]

                energy_total = info[
                    "energy_summary"
                ]["total"]

                vehicle_display.metric(
                    "Vehicles",
                    info["vehicle_count"]
                )

                pedestrian_display.metric(
                    "Pedestrians",
                    info["pedestrian_count"]
                )

                density_display.metric(
                    "Traffic Density",
                    info["traffic_density"]
                )

                target_display.metric(
                    "Target Brightness",
                    f"{info['target_brightness']:.1f}%"
                )

                brightness_display.metric(
                    "Average Simulated Brightness",
                    f"{info['brightness']:.1f}%"
                )

                healthy_display.metric(
                    "Healthy Lights",
                    summary["healthy_count"]
                )

                faulty_display.metric(
                    "Faulty Lights",
                    summary["faulty_count"]
                )

                energy_display.metric(
                    "Simulated Energy",
                    f"{energy_total['total_energy_kwh']:.8f} kWh"
                )

                if summary["critical_count"] > 0:

                    fault_display.error(
                        f"{summary['critical_count']} "
                        "streetlight(s) with critical faults."
                    )

                elif summary["warning_count"] > 0:

                    fault_display.warning(
                        f"{summary['warning_count']} "
                        "streetlight(s) with warnings."
                    )

                elif summary["monitoring_count"] > 0:

                    fault_display.info(
                        info["pipeline_result"][
                            "monitoring_status"
                        ]
                    )

                else:

                    fault_display.success(
                        "All streetlights healthy."
                    )

                frame = cv2.cvtColor(
                    info["processed_frame"],
                    cv2.COLOR_BGR2RGB
                )

                frame_display.image(
                    frame,
                    caption=f"Processed frame {frame_number}",
                    use_container_width=True
                )

                light_table_display.dataframe(
                    create_light_table(
                        info["light_states"]
                    ),
                    use_container_width=True,
                    hide_index=True
                )


            # INTEGRATED VIDEO PROCESSING

            with st.spinner(
                "Processing video using integrated AI pipeline..."
            ):

                result = process_video(

                    video_path=str(video_path),

                    on_frame=update_dashboard,

                    integrated_mode=True,

                    is_day=is_day,

                    communication_failures=(
                        communication_failures
                    ),

                    manual_calibration_path=(
                        manual_calibration_path
                    ),

                    return_details=True
                )

            progress_display.progress(1.0)


            # PREPARE BROWSER VIDEO PLAYBACK

            output_path = Path(
                result["output_path"]
            )

            browser_path = (
                temp_dir / "browser_video.mp4"
            )

            conversion_warning = None

            try:

                ffmpeg_exe = (
                    imageio_ffmpeg.get_ffmpeg_exe()
                )

                subprocess.run(

                    [
                        ffmpeg_exe,
                        "-y",
                        "-i", str(output_path),
                        "-c:v", "libx264",
                        "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart",
                        "-an",
                        str(browser_path)
                    ],

                    check=True,

                    capture_output=True,

                    text=True
                )

                video_bytes = (
                    browser_path.read_bytes()
                )

            except Exception:

                video_bytes = (
                    output_path.read_bytes()
                )

                conversion_warning = (
                    "Browser video conversion was unsuccessful. "
                    "Download the processed video if playback "
                    "does not work."
                )


            # STORE RESULTS FOR STREAMLIT RERUNS

            st.session_state["completed_run"] = {

                "result": result,

                "source_name": source_name,

                "lighting": lighting,

                "video_bytes": video_bytes,

                "traffic_csv": Path(
                    result["csv_path"]
                ).read_bytes(),

                "streetlight_csv": Path(
                    result["streetlight_csv_path"]
                ).read_bytes(),

                "conversion_warning":
                    conversion_warning
            }


    except Exception as error:

        st.error(
            f"Processing failed: {error}"
        )


# FINAL DASHBOARD RESULTS

completed = st.session_state.get(
    "completed_run"
)

if completed is not None:

    result = completed["result"]

    pipeline_summary = result["pipeline_summary"]

    summary = pipeline_summary["fault_summary"]

    total_energy = result[
        "energy_summary"
    ]["total"]

    st.divider()

    st.subheader("Processing Summary")

    st.success(
        f"Completed: {completed['source_name']} "
        f"| {completed['lighting']} mode"
    )

    a, b, c, d = st.columns(4)

    a.metric(
        "Processed Frames",
        result["processed_frames"]
    )

    b.metric(
        "Monitored Streetlights",
        summary["total_streetlights"]
    )

    c.metric(
        "Active Faults",
        summary["total_active_faults"]
    )

    d.metric(
        "Recorded Events",
        len(result["fault_records"])
    )


    # PROCESSED VIDEO

    st.subheader("Processed Traffic Video")

    if completed["conversion_warning"]:

        st.warning(
            completed["conversion_warning"]
        )

    st.video(
        completed["video_bytes"],
        format="video/mp4"
    )


    # FINAL STREETLIGHT TABLE

    st.subheader("Final Streetlight Status")

    st.dataframe(
        create_light_table(
            result["final_light_states"]
        ),

        use_container_width=True,

        hide_index=True
    )


    # FAULT SUMMARY

    st.subheader("Fault Summary")

    fault_columns = st.columns(5)

    fault_types = [

        "COMPLETE LIGHT FAILURE",

        "INSUFFICIENT BRIGHTNESS",

        "FLICKERING",

        "COMMUNICATION FAILURE",

        "DAYTIME LIGHT ON"
    ]

    fault_counts = summary.get(
        "fault_counts",
        {}
    )

    for column, fault_type in zip(
        fault_columns,
        fault_types
    ):

        column.metric(
            fault_type.title(),
            fault_counts.get(fault_type, 0)
        )


    # ENERGY ANALYSIS

    st.subheader("Energy Analysis")

    st.caption(
        "Software simulation based on six 100 W lamps. "
        "Actual electrical consumption is not measured."
    )

    p, q, r = st.columns(3)

    p.metric(
        "Full-Power Baseline",
        f"{total_energy['baseline_energy_kwh']:.8f} kWh"
    )

    q.metric(
        "Simulated Energy Consumed",
        f"{total_energy['total_energy_kwh']:.8f} kWh"
    )

    r.metric(
        "Potential Automation Savings",
        f"{total_energy['automation_savings_percentage']:.2f}%"
    )

    x, y = st.columns(2)

    x.metric(
        "Automation Energy Reduction",
        f"{total_energy['total_automation_saved_kwh']:.8f} kWh"
    )

    y.metric(
        "Fault-Related Energy Reduction",
        f"{total_energy['total_fault_reduction_kwh']:.8f} kWh"
    )

    if result["is_day"] and fault_counts.get(
        "DAYTIME LIGHT ON",
        0
    ) > 0:

        st.warning(
            "Some lamps are visibly ON despite a zero "
            "brightness command. Actual electricity "
            "consumption and realized savings are unknown."
        )


    # INDIVIDUAL ENERGY REPORT

    with st.expander(
        "Individual Streetlight Energy Analysis"
    ):

        energy_rows = []

        for light_id in LIGHT_IDS:

            values = result[
                "energy_summary"
            ].get(light_id, {})

            energy_rows.append({

                "Streetlight": light_id,

                "Simulated Consumption (kWh)":
                    values.get("energy_consumed_kwh"),

                "Baseline (kWh)":
                    values.get("baseline_energy_kwh"),

                "Automation Savings (kWh)":
                    values.get("automation_saved_kwh"),

                "Fault Reduction (kWh)":
                    values.get("fault_reduction_kwh")
            })

        st.dataframe(
            energy_rows,
            use_container_width=True,
            hide_index=True
        )


    # HEARTBEAT STATISTICS

    st.subheader("Communication Monitoring")

    heartbeat = pipeline_summary[
        "heartbeat_statistics"
    ]

    h1, h2 = st.columns(2)

    h1.metric(
        "Transmitted Heartbeats",
        heartbeat["total_sent"]
    )

    h2.metric(
        "Missed Heartbeats",
        heartbeat["total_missed"]
    )


    # FAULT AND RECOVERY RECORDS

    st.subheader("Fault and Recovery Records")

    records = result["fault_records"]

    if records:

        st.dataframe(

            create_fault_table(records),

            use_container_width=True,

            hide_index=True
        )

    else:

        st.success(
            "No confirmed fault events recorded."
        )


    # DOWNLOAD REPORTS

    st.subheader("Download Results")

    d1, d2, d3 = st.columns(3)

    d1.download_button(

        "Download Processed Video",

        data=completed["video_bytes"],

        file_name="processed_traffic.mp4",

        mime="video/mp4"
    )

    d2.download_button(

        "Download Traffic Report",

        data=completed["traffic_csv"],

        file_name="traffic_results.csv",

        mime="text/csv"
    )

    d3.download_button(

        "Download Streetlight Report",

        data=completed["streetlight_csv"],

        file_name="streetlight_results.csv",

        mime="text/csv"
    )
