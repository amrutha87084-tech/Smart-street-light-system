Smart Streetlight Automation and Fault Detection System

An AI-powered smart streetlight system that uses YOLOv8, Python, OpenCV, and Streamlit to detect road traffic, automatically adjust virtual streetlight brightness, identify faults, and monitor estimated energy consumption.

Project Overview

Traditional streetlights often operate at full brightness regardless of road activity, which can result in unnecessary energy consumption.

This project presents a software-based smart streetlight automation system that uses real-time traffic information from video input to control simulated streetlight brightness.

The system detects vehicles and pedestrians, analyzes traffic density, adjusts brightness accordingly, identifies possible streetlight faults, and displays monitoring information through an interactive dashboard.

Note: This project implements software-based simulation. It does not use physical streetlights, IoT devices, or hardware sensors.

Objectives

- Detect vehicles and pedestrians using YOLOv8.
- Analyze traffic density from video input.
- Automatically adjust simulated streetlight brightness.
- Simulate day and night operating conditions.
- Detect different streetlight fault conditions.
- Estimate energy consumption and energy savings.
- Display system information through a Streamlit dashboard.

Technologies Used

| Technology | Purpose                          |
| ---------- | -------------------------------- |
| Python     | Core programming language        |
| YOLOv8     | Object detection                 |
| OpenCV     | Video and frame processing       |
| Streamlit  | Interactive monitoring dashboard |
| Pandas     | Traffic data handling            |
| CSV        | Storing traffic analysis results |

Key Features

1. AI-Based Traffic Detection

- Processes uploaded MP4 traffic videos.
- Detects cars, buses, trucks, motorcycles, and pedestrians.
- Displays bounding boxes around detected objects.
- Calculates vehicle and pedestrian counts.
- Determines traffic density.

2. Automatic Brightness Control

- Simulates day and night conditions.
- Switches virtual streetlights OFF during daytime.
- Maintains 5% brightness when the road is empty at night.
- Adjusts brightness according to traffic density.
- Uses gradual brightness transitions.

3. Fault Detection

The system simulates and detects four fault conditions:

- Complete Light Failure
- Insufficient Brightness
- Streetlight Flickering
- Communication Failure

Fault information is recorded with timestamps.

4. Energy Analysis

- Calculates estimated energy consumption.
- Compares consumption with normal full-brightness operation.
- Estimates energy savings.
- Displays energy-saving percentages.

Energy calculations use an assumed streetlight rated power of 100 W. These are simulated estimates, not physical measurements.

5. Streamlit Dashboard

The interactive dashboard provides:

- Day/night selection.
- Traffic video upload and processing.
- Vehicle and pedestrian counts.
- Traffic density information.
- Streetlight status and brightness.
- Fault simulation and detection.
- Energy consumption and savings.
- Processed video and fault records.

## Project Structure

```text
Smart-street-light-system/
│
├── automation/
│   ├── brightness_control.py
│   ├── energy_analysis.py
│   ├── fault_detection.py
│   └── light_simulation.py
│
├── detection/
│   ├── __init__.py
│   ├── automatic_calibration.py
│   ├── calibration_manager.py
│   ├── streetlight_detection.py
│   ├── streetlight_monitor.py
│   ├── streetlight_selector.py
│   ├── test_yolo.py
│   ├── vehicle_detection.py
│   └── video_processor.py
│
├── models/
│   ├── streetlight_best.pt
│   └── yolov8n.pt
│
├── data/
│   ├── dataset/
│   │   └── streetlight/
│   │       └── images/
│   ├── streetlight_calibrations/
│   │   ├── auto_complete_failure.json
│   │   ├── auto_low_traffic.json
│   │   └── complete_light_failure.json
│   └── streetlight_dataset/
│       ├── data.yaml
│       ├── train/
│       ├── valid/
│       └── test/
│
├── scripts/
│   ├── prepare_streetlight_dataset.py
│   └── train_streetlight.py
│
├── tests/
│   ├── test_all_detection_boxes.py
│   ├── test_automatic_calibration.py
│   ├── test_brightness_classification.py
│   ├── test_calibration_loader.py
│   ├── test_calibration_visual.py
│   ├── test_custom_streetlight.py
│   ├── test_detection_multiple_frames.py
│   ├── test_streetlight_detection.py
│   ├── test_streetlight_monitor.py
│   ├── test_streetlight_selector.py
│   └── test_video.py
│
├── runs/
│   └── detect/
│       └── YOLO training and prediction outputs
│
├── input_videos/
│   ├── empty_road.mp4
│   ├── low_traffic.mp4
│   ├── high_to_medium_traffic.mp4
│   ├── cctv_road.mp4
│   └── Complete_light_failure.mp4
│
├── output/
│   ├── previews/
│   │   └── test preview images (.jpg)
│   ├── streetlight_tests/
│   │   └── streetlight detection test images (.jpg)
│   ├── processed_traffic.mp4
│   ├── processed_traffic_browser.mp4
│   └── traffic_results.csv
│
├── app.py
├── README.md
└── .gitignore

Installation and Setup

Prerequisites

- Python installed on your system.
- Visual Studio Code or another Python IDE.
- Internet connection for installing dependencies.

Step 1: Clone the Repository

git clone https://github.com/amrutha87084-tech/Smart-street-light-system.git

Step 2: Open the Project Folder

cd Smart-street-light-system

Step 3: Install Dependencies

pip install streamlit opencv-python ultralytics pandas

Step 4: Run the Application

python -m streamlit run app.py

The Streamlit dashboard will open in your browser.

Testing

The system was tested using a sample traffic video under the following scenarios:

1. Normal streetlight operation.
2. Complete light failure.
3. Insufficient brightness.
4. Streetlight flickering.
5. Communication failure.

The simulated fault conditions were successfully detected during testing.

Team Contributions

Member 1 – AI-Based Traffic Detection

- Python environment setup.
- YOLOv8 integration.
- Vehicle and pedestrian detection.
- OpenCV video processing.
- Traffic density analysis.
- Processed video and traffic data generation.

Member 2 – Streetlight Automation and Fault Detection

- Automatic brightness control.
- Day/night simulation.
- Streetlight fault detection.
- Energy consumption analysis.
- Streamlit dashboard development.
- System integration and testing.

Future Enhancements

- Integration with physical streetlight infrastructure.
- Real-time camera-based traffic monitoring.
- Advanced predictive fault detection.
- Improved energy optimization techniques.
- Cloud-based monitoring and reporting.

Conclusion

The Smart Streetlight Automation and Fault Detection System demonstrates how artificial intelligence and computer vision can be used to develop an intelligent streetlight management solution. By analyzing traffic conditions, adjusting simulated brightness, detecting faults, and estimating energy savings, the system provides a software-based approach to improving streetlight efficiency and monitoring.

---

Project: Smart Streetlight Automation and Fault Detection System
Repository: "GitHub Repository" (https://github.com/amrutha87084-tech/Smart-street-light-system)
```
