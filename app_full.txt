
import streamlit as st
import cv2
import os
import tempfile
import subprocess
import imageio_ffmpeg

from detection.video_processor import process_video
from automation.light_simulation import StreetlightSimulation
from automation.fault_detection import FaultDetector
from automation.energy_analysis import EnergyAnalyzer


# PAGE CONFIGURATION

st.set_page_config(
    page_title="Smart Streetlight System",
    page_icon="💡",
    layout="wide"
)

st.title("Smart Streetlight Automation and Fault Detection System")
st.subheader("AI Traffic Monitoring Dashboard")

st.write(
    "Upload a road traffic video to detect vehicles and pedestrians "
    "and simulate intelligent streetlight operation."
)


# SIMULATION SETTINGS

st.sidebar.header("Simulation Settings")

lighting = st.sidebar.radio(
    "Lighting Condition",
    ["Night", "Day"],
    index=0,
    key="lighting_condition"
)

st.sidebar.subheader("Fault Simulation")

failure = st.sidebar.checkbox(
    "Simulate complete light failure",
    value=False,
    key="fault_failure"
)

low_brightness = st.sidebar.checkbox(
    "Simulate insufficient brightness",
    value=False,
    key="fault_low_brightness"
)

flickering = st.sidebar.checkbox(
    "Simulate flickering",
    value=False,
    key="fault_flickering"
)

communication = st.sidebar.checkbox(
    "Simulate communication failure",
    value=False,
    key="fault_communication"
)

is_day = lighting == "Day"


# VIDEO UPLOAD

uploaded_file = st.file_uploader(
    "Upload road traffic video",
    type=["mp4", "avi", "mov"]
)


if uploaded_file is not None:

    st.success("Video uploaded successfully!")

    if st.button("Start AI Detection", type="primary"):

        video_path = None

        try:

            extension = os.path.splitext(uploaded_file.name)[1]

            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=extension
            ) as temp:

                temp.write(uploaded_file.getvalue())
                video_path = temp.name

            # VIDEO FPS

            capture = cv2.VideoCapture(video_path)

            fps = capture.get(cv2.CAP_PROP_FPS)

            capture.release()

            if fps <= 0:
                fps = 25

            frame_duration = 1 / (fps * 3600)

            # INITIALIZE MODULES

            simulation = StreetlightSimulation()
            detector = FaultDetector()
            energy = EnergyAnalyzer(rated_power=100)

            brightness_history = []

            # DASHBOARD

            st.subheader("Live Traffic and Streetlight Monitoring")

            col1, col2, col3 = st.columns(3)

            vehicle_display = col1.empty()
            pedestrian_display = col2.empty()
            density_display = col3.empty()

            col4, col5, col6, col7 = st.columns(4)

            status_display = col4.empty()
            brightness_display = col5.empty()
            target_display = col6.empty()
            energy_display = col7.empty()

            frame_display = st.empty()
            fault_display = st.empty()

            if is_day:
                st.info("Day mode: Streetlights are switched OFF.")
            else:
                st.info("Night mode: Intelligent streetlight operation is enabled.")

            # FRAME UPDATE FUNCTION

            def update_dashboard(info):

                # NORMAL BRIGHTNESS SIMULATION

                result = simulation.simulate(
                    is_day,
                    info["vehicle_count"],
                    info["pedestrian_count"],
                    info["traffic_density"],
                    delta_time=1 / fps
                )

                target = float(result["target_brightness"])

                # IMPORTANT:
                # In normal operation, actual brightness comes
                # directly from the simulation.

                actual = float(result["brightness"])

                simulated_faults = []

                # DAY MODE

                if is_day:

                    actual = 0

                # COMPLETE LIGHT FAILURE

                elif failure and target > 0:

                    actual = 0

                    simulated_faults.append(
                        "Complete Light Failure"
                    )

                # INSUFFICIENT BRIGHTNESS

                elif low_brightness and target > 0:

                    actual = target * 0.5

                    simulated_faults.append(
                        "Insufficient Brightness"
                    )

                # FLICKERING

                elif flickering and target > 0:

                    if info["frame_number"] % 2 == 0:
                        actual = min(100, target + 20)
                    else:
                        actual = max(0, target - 20)

                    simulated_faults.append(
                        "Streetlight Flickering"
                    )

                # COMMUNICATION FAILURE

                if communication and not is_day:

                    simulated_faults.append(
                        "Communication Failure"
                    )

                actual = max(0.0, min(100.0, actual))

                # BRIGHTNESS HISTORY

                brightness_history.append(actual)

                # FAULT DETECTION

                faults = detector.detect_faults(
                    "SL-001",
                    actual,
                    target,
                    communication_ok=not (communication and not is_day),
                    brightness_history=brightness_history[-10:],
                    simulated_faults=simulated_faults
                )

                # ENERGY CALCULATION

                energy.calculate_energy(
                    "SL1",
                    actual,
                    frame_duration
                )

                energy_summary = energy.get_summary()

                # TRAFFIC METRICS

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

                # STREETLIGHT METRICS

                status_display.metric(
                    "Streetlight Status",
                    "ON" if actual > 0 else "OFF"
                )

                brightness_display.metric(
                    "Actual Brightness",
                    f"{actual:.1f}%"
                )

                target_display.metric(
                    "Target Brightness",
                    f"{target:.1f}%"
                )

                energy_display.metric(
                    "Energy Consumed",
                    f"{energy_summary['total']['total_energy_kwh']:.8f} kWh"
                )

                # FAULT MESSAGE

                if faults:

                    fault_display.warning(
                        "Detected Faults: " + ", ".join(faults)
                    )

                else:

                    fault_display.success(
                        "No faults detected."
                    )

                # LIVE PROCESSED FRAME

                if info["frame_number"] % 5 == 0:

                    frame = cv2.cvtColor(
                        info["processed_frame"],
                        cv2.COLOR_BGR2RGB
                    )

                    frame_display.image(
                        frame,
                        caption=f"Processed Frame {info['frame_number']}",
                        use_container_width=True
                    )

                # RETURN ACTUAL BRIGHTNESS

                return {
                    "brightness": actual
                }

            # PROCESS VIDEO

            st.info("Processing video. Please wait...")

            output_path = process_video(
                video_path,
                on_frame=update_dashboard
            )

            st.success("Video processing completed!")

            # H.264 CONVERSION

            st.info("Preparing video for dashboard playback...")

            ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

            os.makedirs("output", exist_ok=True)

            browser_output_path = os.path.join(
                "output",
                "processed_traffic_browser.mp4"
            )

            subprocess.run(
                [
                    ffmpeg_exe,
                    "-y",
                    "-i", output_path,
                    "-c:v", "libx264",
                    "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart",
                    "-an",
                    browser_output_path
                ],
                check=True,
                capture_output=True,
                text=True
            )

            st.success("Video is ready for dashboard playback!")

            # PROCESSED VIDEO

            st.subheader("🎬 Processed Traffic Video")

            if os.path.exists(browser_output_path):

                with open(browser_output_path, "rb") as video_file:
                    video_bytes = video_file.read()

                st.video(
                    video_bytes,
                    format="video/mp4"
                )

            # ENERGY ANALYSIS

            st.subheader("⚡ Energy Analysis")

            summary = energy.get_summary()
            total_summary = summary["total"]

            a, b, c = st.columns(3)

            a.metric(
                "Total Energy Consumption",
                f"{total_summary['total_energy_kwh']:.8f} kWh"
            )

            b.metric(
                "Estimated Energy Saved",
                f"{total_summary['total_energy_saved_kwh']:.8f} kWh"
            )

            c.metric(
                "Energy Savings",
                f"{total_summary['savings_percentage']:.2f}%"
            )

            # FAULT RECORDS

            st.subheader("🚨 Fault Records")

            records = detector.get_fault_records()

            if records:

                st.dataframe(
                    records,
                    use_container_width=True
                )

            else:

                st.success(
                    "No faults detected during simulation."
                )

        except subprocess.CalledProcessError as error:

            st.error("FFmpeg video conversion failed.")

            if error.stderr:
                st.code(error.stderr)

        except Exception as error:

            st.error(f"Error: {error}")

        finally:

            if video_path and os.path.exists(video_path):
                os.remove(video_path)
