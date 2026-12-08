import streamlit as st
import cv2
import os
import tempfile

from detection.video_processor import process_video
from automation.light_simulation import StreetlightSimulation
from automation.fault_detection import FaultDetector
from automation.energy_analysis import EnergyAnalyzer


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

st.sidebar.header("Simulation Settings")

lighting = st.sidebar.radio(
    "Lighting Condition",
    ["Night", "Day"]
)

failure = st.sidebar.checkbox("Simulate complete light failure")
low_brightness = st.sidebar.checkbox("Simulate insufficient brightness")
flickering = st.sidebar.checkbox("Simulate flickering")
communication = st.sidebar.checkbox("Simulate communication failure")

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

            capture = cv2.VideoCapture(video_path)
            fps = capture.get(cv2.CAP_PROP_FPS)
            capture.release()

            if fps <= 0:
                fps = 25

            frame_duration = 1 / (fps * 3600)

            simulation = StreetlightSimulation()
            detector = FaultDetector()
            energy = EnergyAnalyzer(rated_power=100)

            brightness_history = []
            is_day = lighting == "Day"

            st.subheader("Live Traffic and Streetlight Monitoring")

            col1, col2, col3 = st.columns(3)

            vehicle_display = col1.empty()
            pedestrian_display = col2.empty()
            density_display = col3.empty()

            col4, col5, col6 = st.columns(3)

            status_display = col4.empty()
            brightness_display = col5.empty()
            energy_display = col6.empty()

            frame_display = st.empty()
            fault_display = st.empty()

            def update_dashboard(info):

                result = simulation.simulate(
                    is_day,
                    info["vehicle_count"],
                    info["pedestrian_count"],
                    info["traffic_density"]
                )

                target = result["target_brightness"]
                actual = result["brightness"]

                # Software-based fault simulation
                if failure and target > 0:
                    actual = 0

                elif low_brightness and target > 0:
                    actual = target * 0.5

                if flickering and target > 0:
                    actual = (
                        min(100, target + 20)
                        if info["frame_number"] % 2 == 0
                        else max(1, target - 20)
                    )

                brightness_history.append(actual)

                faults = detector.detect_faults(
                    actual,
                    target,
                    communication_ok=not communication,
                    brightness_history=brightness_history[-10:]
                )

                energy_result = energy.calculate_energy(
                    actual,
                    frame_duration
                )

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

                status_display.metric(
                    "Streetlight Status",
                    "ON" if actual > 0 else "OFF"
                )

                brightness_display.metric(
                    "Brightness",
                    f"{actual:.1f}%"
                )

                energy_display.metric(
                    "Energy Consumed",
                    f"{energy_result['energy_consumed_kwh']:.6f} kWh"
                )

                if faults:
                    fault_display.warning(
                        "Detected Faults: " + ", ".join(faults)
                    )
                elif info["frame_number"] % 5 == 0:
                    fault_display.success("No faults detected.")

                frame = cv2.cvtColor(
                    info["processed_frame"],
                    cv2.COLOR_BGR2RGB
                )

                if info["frame_number"] % 5 == 0:
                    frame_display.image(
                        frame,
                        caption=f"Processed Frame {info['frame_number']}",
                        use_container_width=True
                    )

            st.info("Processing video. Please wait...")

            output_path = process_video(
                video_path,
                on_frame=update_dashboard
            )

            st.success("Video processing completed!")

            st.subheader("Processed Traffic Video")

            if os.path.exists(output_path):
                st.video(output_path)
            else:
                st.warning("Processed video was not found.")

            st.subheader("Energy Analysis")

            summary = energy.get_summary()

            a, b, c = st.columns(3)

            a.metric(
                "Energy Consumption",
                f"{summary['total_energy_kwh']:.6f} kWh"
            )

            b.metric(
                "Estimated Energy Saved",
                f"{summary['total_energy_saved_kwh']:.6f} kWh"
            )

            c.metric(
                "Energy Savings",
                f"{summary['savings_percentage']:.2f}%"
            )

            st.subheader("Fault Records")

            records = detector.get_fault_records()

            if records:
                st.dataframe(records, use_container_width=True)
            else:
                st.success("No faults detected during simulation.")

        except Exception as error:
            st.error(f"Error: {error}")

        finally:
            if video_path and os.path.exists(video_path):
                os.remove(video_path)