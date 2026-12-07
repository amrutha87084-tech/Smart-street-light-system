
import streamlit as st
import cv2
import tempfile
import os
from detection.video_processor import process_video

st.set_page_config(
    page_title="AI Traffic Monitoring",
    page_icon="🚦",
    layout="wide"
)

st.title("🚦 AI-Based Smart Streetlight System")
st.subheader("AI Traffic Monitoring Dashboard")

st.write("Upload a road traffic video to start AI-powered vehicle and pedestrian detection.")

uploaded_file = st.file_uploader(
    "Upload a road traffic video",
    type=["mp4", "avi", "mov"]
)

if uploaded_file is not None:

    st.success("Video uploaded successfully!")

    file_extension = os.path.splitext(uploaded_file.name)[1]

    with tempfile.NamedTemporaryFile(
        delete=False,
        suffix=file_extension
    ) as temp:
        temp.write(uploaded_file.getvalue())
        video_path = temp.name

    if st.button("Start AI Detection", type="primary"):

        st.subheader("Live Traffic Monitoring")

        col1, col2, col3 = st.columns(3)

        vehicle_display = col1.empty()
        pedestrian_display = col2.empty()
        density_display = col3.empty()

        frame_display = st.empty()
        status_display = st.empty()

        def update_dashboard(info):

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

            frame = cv2.cvtColor(
                info["processed_frame"],
                cv2.COLOR_BGR2RGB
            )

            if info["frame_number"] % 5 == 0:
                frame_display.image(
                    frame,
                    caption=f"Frame {info['frame_number']}",
                    use_container_width=True
                )

        try:
            status_display.info("AI is processing the uploaded video...")

            output_path = process_video(
                video_path,
                on_frame=update_dashboard
            )

            status_display.success("Video processing completed!")

            st.subheader("Processed Traffic Video")

            if os.path.exists(output_path):

         with open(output_path, "rb") as video_file:
        video_bytes = video_file.read()

    st.video(video_bytes, format="video/mp4")

    st.success("Processed video loaded successfully!")
        finally:
            if os.path.exists(video_path):
                os.remove(video_path)
