# Smart Streetlight Automation and Fault Detection System

The system uses YOLOv8 and OpenCV to analyze road video, simulate brightness control for six streetlights, track lamp and communication faults, and estimate energy use. The Streamlit dashboard displays live monitoring, processed video, and reports.

Brightness commands, heartbeat traffic, and energy use are simulated. The demo footage exercises the software under controlled conditions. Field accuracy and physical electricity savings require separate measurements.

## Key features

- YOLOv8 vehicle, pedestrian and custom streetlight detection.
- Six-lamp adaptive brightness simulation with gradual transitions.
- Automatic nighttime scene calibration and streetlight tracking.
- Visual detection of complete light failure, insufficient brightness and flickering.
- Simulated heartbeat-based communication fault monitoring.
- Daytime light-on fault monitoring with matching calibration.
- Interactive monitoring, analytics, fault and recovery reports, and downloadable results.

## Technology stack

Python 3.11, YOLOv8 (Ultralytics), OpenCV, PyTorch, NumPy, Pandas, Streamlit, Altair, HTML/CSS/JavaScript and imageio-ffmpeg.

## Install and run

Use 64-bit Python 3.11. The tested setup is Windows with the CPU-capable PyTorch installation from the requirements file. Run the app and tests from the repository root so the model, video, and calibration paths resolve.

```powershell
git clone https://github.com/amrutha87084-tech/Smart-street-light-system.git
cd Smart-street-light-system
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local address printed by Streamlit. The repository supplies `models/yolov8n.pt` and `models/streetlight_best.pt`. The application loads both weights for inference. The Python `imageio-ffmpeg` package supplies the executable used to generate browser-compatible MP4 video.

The dashboard opens on **Monitor**, where you select the lighting mode, source and calibration, then select **Start analysis**. The road illustration opens a detail card for each lamp. **Analytics** shows energy and traffic trends. **Reports** shows the fault history, heartbeat counts, final lamp readings and downloads. Use **Watch fault** or **Watch recovery** to open the processed video at the recorded event. The appearance button works independently of Day and Night operation.

Each dashboard analysis writes its video and CSVs to a separate folder under `output/dashboard_runs/`. The current run's downloads are available in **Reports**. Command-line runs use the original `output/` paths.

## Night operation

Select **Night**, then choose **Built-in demo** or **Upload video**. Select **Start analysis** to process it. Automatic calibration runs for each detected camera scene. If calibration fails for a scene, the dashboard reports limited visual monitoring and continues to track simulated communication.

| Total detected vehicles and pedestrians | Target brightness |
| ---: | ---: |
| 0 | 5% |
| 1–2 | 40% |
| 3–5 | 70% |
| 6 or more | 100% |

Brightness transitions gradually. Night visual monitoring covers complete failure, insufficient brightness, and flickering. Simulated heartbeat monitoring runs independently.

## Day operation and manual calibration

Select **Day**. The brightness command is 0%. With a matching manual profile, the detector tracks lamps that remain visibly illuminated and records **Daytime Light ON** faults and recoveries. The saved `data/streetlight_calibrations/day_traffic.json` profile belongs to the fixed view shared by both built-in daytime videos.

- Choose **Built-in Demonstration** and **Daytime - Lights OFF** to use the reference daylight clip. Choose **Daytime - Lights ON (Synthetic)** or turn on **Simulate Daytime Light ON** to exercise the synthetic fault.
- For your own fixed-camera daytime video, create a matching profile. In the OpenCV selector, click SL1, SL2, SL3, SR1, SR2, and SR3 in that order, then press Enter. Escape cancels. The profile contains six distinct normalized coordinates in the range [0, 1). Use the same view, crop, and framing when processing the video.

```powershell
.\.venv\Scripts\python.exe -m tests.test_streetlight_selector "C:\videos\my_daytime_camera.mp4"
```

The selector writes `output/streetlight_tests/manual_calibration/my_daytime_camera.json`. It refuses to overwrite an existing profile. In Streamlit, select **Upload Calibration JSON**, upload the generated file, and confirm that it matches the selected camera view. Select **Day Mode Without Visual Monitoring** when no matching profile is available. The 0% command and simulated heartbeat monitoring still run.

## Demonstration videos

| Mode | Dashboard selection | File in `input_videos/` |
| --- | --- | --- |
| Night | Empty Road | `empty_road.mp4` |
| Night | Low Traffic | `low_traffic.mp4` |
| Night | High to Medium Traffic | `high_to_medium_traffic.mp4` |
| Night | Multiple Camera Scenes | `cctv_road.mp4` |
| Night | Complete Light Failure | `Complete_light_failure.mp4` |
| Night | Insufficient Brightness | `Insufficient_brightness.mp4` |
| Night | Flickering | `Flickering.mp4` |
| Day | Daytime - Lights OFF | `day_traffic.mp4` |
| Day | Daytime - Lights ON (Synthetic) | `day_traffic_lights_on_synthetic.mp4` |

The app accepts MP4, AVI, and MOV inputs supported by the local OpenCV decoder. The current MP4 export requires even input width and height to prevent cropping. Back up existing results before a new processing run if you need to keep them. The dashboard offers downloads of the processed video, traffic CSV, and per-lamp CSV. It displays fault and recovery history separately. The energy calculation assumes a rated 100 W per lamp.

## Project structure

```text
Smart-street-light-system/
├── .streamlit/
├── docs/
│   └── archive/
│       ├── backups/
│       └── reports/
├── automation/
├── dashboard_assets/
├── data/
│   └── streetlight_calibrations/
├── dataset/
├── detection/
├── input_videos/
├── models/
├── output/                  # Generated during analysis
├── premium_prototype/       # Separate design preview
├── runs/                    # YOLO training and prediction artifacts
├── scripts/
├── tests/
├── app.py
├── dashboard_ui.py
├── requirements.txt
└── README.md
```

Archived reports, backups, and source snapshots are grouped under `docs/archive/`; they are not required to run the dashboard.

## Tests

Run the core modules from the repository root. The video processor regression runs full inference over multiple clips and can take several minutes on a CPU. Use a separate test copy if you need to preserve an active dashboard's outputs or calibration files.

```powershell
$python = ".\.venv\Scripts\python.exe"
$modules = @(
    "test_streetlight_pipeline", "test_pipeline_day_mode",
    "test_pipeline_calibration_failure", "test_integrated_fault_pipeline",
    "test_six_light_energy", "test_video_annotations", "test_integrated_video_processor"
)
foreach ($module in $modules) {
    & $python -m "tests.$module"
    if ($LASTEXITCODE -ne 0) { throw "$module failed with exit code $LASTEXITCODE" }
}
```

```powershell
.\.venv\Scripts\python.exe -m tests.test_calibration_loader
.\.venv\Scripts\python.exe -m tests.test_brightness_classification
.\.venv\Scripts\python.exe -m tests.test_streetlight_detection
.\.venv\Scripts\python.exe -m tests.test_video_dimensions
.\.venv\Scripts\python.exe -m tests.test_all_scene_calibrations
.\.venv\Scripts\python.exe -m tests.test_all_video_calibrations
```

The two automatic calibration diagnostics default to the provided nighttime clips. Supply video paths as arguments to check other inputs explicitly. They return a nonzero exit code for required calibration or preview failures. Daytime operation uses the manual calibration workflow above. The low-traffic regression uses `data/streetlight_calibrations/scenes/low_traffic.json`, which records the source clip and frame boundaries.

## Future enhancements

- Integration with physical streetlight infrastructure.
- Real-time camera-based traffic monitoring.
- Advanced predictive fault detection.
- Improved energy optimization techniques.
- Cloud-based monitoring and reporting.
