"""Streamlit entry point for Smart Streetlight."""

from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory, mkdtemp

import cv2
import imageio_ffmpeg
import streamlit as st

from dashboard_ui import (
    ASSETS, LIGHTING_STYLES, dashboard_shell, demo_preview, downloads, energy_report, event_links,
    fault_report, header, lighting_control, monitor_title, show_lamps, show_metrics, show_preview,
    sidebar_section, snapshot, source_details, startup_screen, update_live_feed, uploaded_preview,
)
from detection.video_processor import process_video

DEFAULT_CALIBRATION = Path("data/streetlight_calibrations/day_traffic.json")
DEMOS = {
    "Night": {
        "Low Traffic": "low_traffic.mp4",
        "Empty Road": "empty_road.mp4",
        "High to Medium Traffic": "high_to_medium_traffic.mp4",
        "Multiple Camera Scenes": "cctv_road.mp4",
        "Complete Light Failure": "Complete_light_failure.mp4",
        "Insufficient Brightness": "Insufficient_brightness.mp4",
        "Flickering": "Flickering.mp4",
    },
    "Day": {
        "Daytime - Lights OFF": "day_traffic.mp4",
        "Daytime - Lights ON (Synthetic)": "day_traffic_lights_on_synthetic.mp4",
    },
}
SAVED = "Use Saved Daytime Calibration"
UPLOAD_PROFILE = "Upload Calibration JSON"
NO_VISUAL = "Day Mode Without Visual Monitoring"
BUILT_IN = "Built-in Demonstration"
UPLOAD = "Upload Video"
SYNTHETIC_DEMO = "Daytime - Lights ON (Synthetic)"


def source_label(source):
    return "Built-in demo" if source == BUILT_IN else "Upload video"

st.set_page_config(page_title="Smart Streetlight", layout="wide")
st.html(ASSETS / "dashboard.css")
dashboard_shell(key="streetlight_navigation")
startup_screen(key="streetlight_startup")

state = st.session_state
state.setdefault("lighting_mode", "Night")
state.setdefault("processing", False)
state.setdefault("completed_run", None)
state.setdefault("run_error", None)


def copy_preference(name, widget):
    state[name] = state[widget]


def preference(widget, label, name, default, **kwargs):
    """Persist user selections while the associated widget is hidden."""
    key = f"_control_{name}"
    state.setdefault(name, default)
    state.setdefault(key, state[name])
    return widget(label, key=key, on_change=copy_preference, args=(name, key), **kwargs)


def set_lighting():
    selection = state.lighting_selector.mode
    if not state.processing and selection in DEMOS:
        state.lighting_mode = selection


def start_processing():
    state.processing = True
    state.run_error = None


def display_controls(panel, mode, busy):
    with panel:
        sidebar_section("Operating mode")
        lighting_control(
            data={"mode": mode, "busy": busy, "style": LIGHTING_STYLES}, default={"mode": "Night"},
            on_mode_change=set_lighting, key="lighting_selector",
        )
        simulate = mode == "Day" and preference(
            st.checkbox, "Simulate Daytime Light ON", "daytime_fault_simulation", False, disabled=busy
        )
        st.divider()
        sidebar_section("Video source")
        if simulate:
            source_type = st.selectbox(
                "Video source", [BUILT_IN], format_func=source_label, disabled=True,
                key="synthetic_source", label_visibility="collapsed",
            )
        else:
            source_type = preference(
                st.selectbox, "Video source", "video_source", BUILT_IN,
                options=[BUILT_IN, UPLOAD], format_func=source_label,
                disabled=busy, label_visibility="collapsed",
            )

        upload = None
        video_path = None
        if source_type == UPLOAD:
            picked = st.file_uploader(
                "Upload road traffic video", type=["mp4", "avi", "mov"], key="_video_upload",
                disabled=busy, on_change=copy_preference, args=("retained_video", "_video_upload"),
            )
            upload = picked or state.get("retained_video")
            if picked is None and upload is not None:
                st.caption(f"Retained video: {upload.name}")
                if st.button("Clear retained video", disabled=busy):
                    state.pop("retained_video", None)
                    st.rerun()
        else:
            st.divider()
            sidebar_section("Demonstration")
            if simulate:
                selected = st.selectbox(
                    "Demonstration", [SYNTHETIC_DEMO], disabled=True,
                    key="synthetic_demo", label_visibility="collapsed",
                )
            else:
                selected = preference(
                    st.selectbox, "Demonstration", f"demo_{mode}", next(iter(DEMOS[mode])),
                    options=list(DEMOS[mode]), disabled=busy, label_visibility="collapsed",
                    format_func=lambda demo: "Low traffic" if demo == "Low Traffic" else demo,
                )
            video_path = Path("input_videos") / DEMOS[mode][selected]

        st.divider()
        sidebar_section("Streetlight calibration")
        profile_mode, profile, confirmed = None, None, True
        if mode == "Night":
            st.selectbox(
                "Streetlight calibration", ["Automatic"], disabled=True,
                key="night_calibration", label_visibility="collapsed",
                help="Night mode automatically calibrates the streetlights in each camera scene.",
            )
        else:
            profile_mode = preference(
                st.selectbox, "Streetlight calibration", "day_calibration", SAVED,
                options=[SAVED, UPLOAD_PROFILE, NO_VISUAL], disabled=busy, label_visibility="collapsed",
                format_func=lambda choice: {
                    SAVED: "Saved daytime profile", NO_VISUAL: "Without visual monitoring",
                }.get(choice, choice),
            )
            if profile_mode == UPLOAD_PROFILE:
                profile = st.file_uploader(
                    "Upload calibration JSON", type=["json"], key="_calibration_upload", disabled=busy,
                    on_change=copy_preference, args=("calibration_upload", "_calibration_upload"),
                )
                if profile is None:
                    profile = state.get("calibration_upload")
                    if profile is not None:
                        st.caption(f"Retained calibration: {profile.name}")
            elif profile_mode == SAVED:
                st.caption("Saved profile: day_traffic.json")
            else:
                st.caption("Visual monitoring is disabled. Heartbeat monitoring stays active.")

            if profile_mode != NO_VISUAL and (source_type == UPLOAD or profile_mode == UPLOAD_PROFILE):
                source_id = upload.file_id if upload is not None else str(video_path)
                profile_id = profile.file_id if profile is not None else profile_mode
                signature = (source_id, profile_id)
                if state.get("confirmed_camera") != signature:
                    state["camera_matches"] = False
                    state["_control_camera_matches"] = False
                    state["confirmed_camera"] = signature
                waiting_for_files = (source_type == UPLOAD and upload is None) or (
                    profile_mode == UPLOAD_PROFILE and profile is None
                )
                confirmed = preference(
                    st.checkbox, "Calibration matches the selected camera view", "camera_matches", False,
                    disabled=busy or waiting_for_files,
                )

    return upload, video_path, profile_mode, profile, confirmed


def selected_preview(upload, path):
    if upload is None and path is None:
        return None, None
    try:
        if upload is not None:
            preview = uploaded_preview(upload.name, upload.getvalue())
        elif not path.is_file():
            return None, "The selected demonstration file is missing."
        else:
            preview = demo_preview(str(path), path.stat().st_mtime_ns)
    except (OSError, ValueError, cv2.error) as error:
        return None, str(error)

    width, height = preview.resolution
    if width % 2 or height % 2:
        return preview, f"The video is {width} × {height}. MP4 export requires even width and height."
    return preview, None


def prepare_browser_video(output, temp_dir):
    browser_path = temp_dir / "browser_video.mp4"
    try:
        subprocess.run(
            [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-i", str(output), "-c:v", "libx264",
             "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", str(browser_path)],
            check=True, capture_output=True,
        )
        return browser_path.read_bytes(), None
    except (OSError, subprocess.SubprocessError, RuntimeError):
        return output.read_bytes(), "Browser conversion failed. Download the processed video if playback is unavailable."


def run_analysis(
    upload, path, profile_mode, profile, confirmed, mode, source_name,
    preview, source_signature, stage, frame_slot, progress, live_feed,
):
    last_snapshot = None

    def update_dashboard(info):
        nonlocal last_snapshot
        frame = info["frame_number"]
        total = info.get("total_frames") or 0
        if frame != 1 and frame % 5 != 0 and frame != total:
            return
        last_snapshot = snapshot(info)
        status = info["pipeline_result"]["monitoring_status"]
        stage.caption(f"{status} · Frame {frame:,}" + (f" / {total:,}" if total > 0 else ""))
        if total > 0:
            progress.progress(min(1.0, frame / total))
        frame_slot.image(cv2.cvtColor(info["processed_frame"], cv2.COLOR_BGR2RGB), width="stretch")
        update_live_feed(live_feed, last_snapshot)

    with TemporaryDirectory() as temporary_dir:
        temp_dir = Path(temporary_dir)
        if upload is not None:
            path = temp_dir / ("input" + Path(upload.name).suffix.lower())
            path.write_bytes(upload.getvalue())

        calibration_path = None
        if mode == "Day":
            if not confirmed:
                raise ValueError("Confirm that the calibration matches the selected camera view.")
            if profile_mode == SAVED:
                if not DEFAULT_CALIBRATION.is_file():
                    raise FileNotFoundError("Saved daytime calibration is missing.")
                calibration_path = str(DEFAULT_CALIBRATION)
            elif profile_mode == UPLOAD_PROFILE:
                if profile is None:
                    raise ValueError("Upload a calibration JSON file.")
                calibration_file = temp_dir / "calibration.json"
                calibration_file.write_bytes(profile.getvalue())
                calibration_path = str(calibration_file)

        stage.caption("Initializing the video and calibration pipeline")
        output_root = Path("output/dashboard_runs")
        output_root.mkdir(parents=True, exist_ok=True)
        run_folder = mkdtemp(prefix="run-", dir=output_root)
        result = process_video(
            str(path), on_frame=update_dashboard, integrated_mode=True,
            is_day=mode == "Day", communication_failures=[],
            manual_calibration_path=calibration_path, return_details=True, output_dir=run_folder,
        )
        progress.progress(1.0)
        stage.caption("Preparing processed video playback")
        video, warning = prepare_browser_video(Path(result["output_path"]), temp_dir)
        state.completed_run = {
            "result": result, "snapshot": last_snapshot, "source_name": source_name,
            "lighting": mode, "video_bytes": video, "conversion_warning": warning,
            "preview": preview, "source_signature": source_signature,
            "traffic_csv": Path(result["csv_path"]).read_bytes(),
            "streetlight_csv": Path(result["streetlight_csv_path"]).read_bytes(),
        }


mode, busy = state.lighting_mode, state.processing
controls, content = st.columns([1, 3.3], gap=None)
with controls:
    controls_panel = st.container(key="monitor_controls")
upload, video_path, profile_mode, profile, confirmed = display_controls(controls_panel, mode, busy)
source_name = upload.name if upload is not None else video_path.name if video_path else None
preview, source_error = selected_preview(upload, video_path)
source_signature = (
    mode, upload.file_id if upload is not None else str(video_path),
    profile_mode, profile.file_id if profile is not None else confirmed,
)
completed = state.completed_run
display_run = completed if not busy and completed and completed["source_signature"] == source_signature else None
status = "Processing" if busy else "Analysis interrupted" if state.run_error else (
    "Analysis complete" if display_run else "Ready for analysis" if preview and not source_error else "Awaiting source"
)
run_result = completed["result"] if completed else None
records = run_result["fault_records"] if run_result else []
can_watch = bool(completed and not busy and not completed["conversion_warning"])
event_fps = run_result["fps"] if run_result else None
with controls_panel:
    if source_error:
        st.error(source_error)
    missing_profile = (profile_mode == SAVED and not DEFAULT_CALIBRATION.is_file()) or (
        profile_mode == UPLOAD_PROFILE and profile is None
    )
    if missing_profile:
        st.caption("Select or upload a valid calibration profile.")
    elif not confirmed:
        st.caption("Confirm the calibration matches this camera view to continue.")
    st.divider()
    st.button(
        "Start analysis", type="primary", icon=":material/play_arrow:", width="stretch", on_click=start_processing,
        disabled=busy or preview is None or bool(source_error) or missing_profile or not confirmed,
    )
    with st.expander("Video details"):
        source_details(source_name, preview, mode, display_run["result"]["processed_frames"] if display_run else None)

with content, st.container(key="monitor_view"):
    header("Road monitor", status)
    if busy:
        st.html('<span hidden class="ss-busy"></span>')
    values = display_run["snapshot"] if display_run else None
    show_metrics(values, live=busy)
    monitor_title(
        "Live analysis" if busy else "Processed video" if display_run else "Source preview",
        f"{mode} operation",
    )
    frame_slot = st.empty()
    if display_run:
        if display_run["conversion_warning"]:
            st.warning(display_run["conversion_warning"])
        with frame_slot.container():
            with st.container(key="run_video"):
                st.video(display_run["video_bytes"], format="video/mp4")
    else:
        with frame_slot.container():
            show_preview(preview)
    stage = st.empty()
    if busy:
        progress = st.progress(0.0)
    if state.run_error:
        st.error(state.run_error)
    if completed and not display_run and not busy:
        with st.expander(f"Play previous processed video · {completed['source_name']}"):
            if completed["conversion_warning"]:
                st.warning(completed["conversion_warning"])
            with st.container(key="run_video"):
                st.video(completed["video_bytes"], format="video/mp4")
    show_lamps(values["lights"] if values else None, live=busy,
               events=records if display_run and can_watch else [], fps=event_fps)
    streetlights, monitor_energy, monitor_faults = st.tabs(["Streetlight status", "Energy", "Fault history"])
    with streetlights:
        show_lamps(values["lights"] if values else None, live=busy, key="monitor_lamp_table", table=True)
    with monitor_energy:
        if run_result:
            st.caption(f"{completed['source_name']} · {completed['lighting']}")
            st.metric("Simulated energy", f"{run_result['energy_summary']['total']['total_energy_kwh']:.8f} kWh")
        else:
            st.caption("Analyze a video to see simulated energy use.")
    with monitor_faults:
        if can_watch:
            event_links(records, event_fps)
        elif records:
            st.caption("Full fault and recovery history is available in Reports.")
        else:
            st.caption("No fault or recovery events to review.")
    live_feed = st.empty() if busy else None

with content, st.container(key="analytics_view"):
    header("Analytics")
    if completed:
        st.caption(f"{completed['source_name']} · {completed['lighting']}")
        energy_report(run_result, completed["traffic_csv"], records if can_watch else [], event_fps)
    else:
        st.info("Analyze a video to see brightness trends and simulated energy use.")

with content, st.container(key="reports_view"):
    header("Reports")
    if completed:
        summary = run_result["pipeline_summary"]["fault_summary"]
        st.caption(
            f"{completed['source_name']} · {completed['lighting']} · {run_result['processed_frames']:,} frames · "
            f"{summary['total_streetlights']} monitored lamps · {len(records)} recorded events"
        )
        faults_tab, lamps_tab, exports_tab = st.tabs(["Fault history", "Streetlight results", "Downloads"])
        with faults_tab:
            fault_report(run_result, can_watch, event_fps)
        with lamps_tab:
            final = completed["snapshot"]
            show_lamps(final["lights"] if final else None, key="report_lamps", table=True)
        with exports_tab:
            downloads(completed)
    else:
        st.info("Analyze a video to see fault records and download the results.")

if busy:
    try:
        if preview is None or source_error:
            raise ValueError(source_error or "Select an available video first.")
        run_analysis(
            upload, video_path, profile_mode, profile, confirmed, mode, source_name,
            preview, source_signature, stage, frame_slot, progress, live_feed,
        )
    except Exception as error:
        state.run_error = f"Analysis failed: {error}"
    finally:
        state.processing = False
    st.rerun()
