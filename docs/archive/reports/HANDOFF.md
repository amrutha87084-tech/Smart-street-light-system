# Smart Streetlight dashboard handoff

The redesigned dashboard runs from [app.py](../../../app.py). The local instance is listening on [localhost:8779](http://localhost:8779/). The separate [design preview](../../../premium_prototype/app.py) uses recorded examples for visual review.

## Run locally

Use 64-bit Python 3.11 from the repository root so model, video, and calibration paths resolve.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8779
```

If the local server is already running, open or refresh its existing URL.

## How the dashboard works

- **Monitor** contains the Day/Night cards, the source and demonstration dropdowns, calibration, and **Start analysis**. Night uses automatic scene calibration. Day supports a saved profile, JSON upload with camera-view confirmation, and an option to run without visual monitoring. The synthetic Day lights-ON toggle selects its matching demo. The player preserves the entire source frame, and selecting a streetlight opens its detail card below the road.
- **Analytics** shows brightness, traffic, and simulated energy, with clickable event markers. **Reports** shows fault and recovery history, heartbeat counts, final lamp readings, and MP4 and CSV downloads. **Watch fault** and **Watch recovery** open the processed clip at the recorded event.
- The appearance toggle is independent of Day/Night operation. The header lamp glows in dark appearance. The dashboard uses a shared font stack and reference-style tabs with bold white text on the selected blue tab. The expandable raw trend grid uses Streamlit's configured theme.
- On a full load or refresh, three startup lamps light over two seconds, hold for two more seconds, then fade into the dashboard. Reduced-motion mode displays the three lit lamps for two seconds.

## Where to make changes

| File | Responsibility |
| --- | --- |
| [app.py](../../../app.py) | Controls, run state, processing callbacks, and the three dashboard views |
| [dashboard_ui.py](../../../dashboard_ui.py) | Preview, metrics, charts, reports, and component registration |
| [dashboard_assets/](../../../dashboard_assets/) | Appearance, typography, navigation, startup, lamp inspection, and video seeks |
| [detection/video_processor.py](../../../detection/video_processor.py) | Processing entry point and export paths. Dashboard runs use individual folders under `output/dashboard_runs/`. Command-line runs default to `output/`. |

## Verification

- The integration passed **606 of 606 checks** across the seven core regression modules, plus both video-dimension tests. [Test commands](../../../README.md) · [Integration results](PREMIUM_FRONTEND_REDESIGN_REPORT.md)
- Edge verified Night processing, an SL2 recovery seek at **7.958 s**, and the synthetic Day run with a **0%** command. The Day run exported **240 traffic rows** and **1,440 lamp rows**. Browser checks also covered uploads, camera confirmation, all three downloads, mobile navigation, and the final typography and tab changes in both appearances.
- The Day lights-ON result uses a synthetic demo. These checks validate the software workflow. Field detection accuracy and physical energy consumption require separate measurements.

## Repository handoff

The tested version is in the working tree. Nothing was committed or pushed during the dashboard work. A fresh checkout still needs the approved tracked changes and the currently untracked runtime files: `.streamlit/config.toml`, `dashboard_ui.py`, `dashboard_assets/`, `requirements.txt`, `detection/daytime_light_detector.py`, `data/streetlight_calibrations/day_traffic.json`, and `input_videos/day_traffic_lights_on_synthetic.mp4`. Include `tests/calibration_fixtures.py` and `tests/test_video_dimensions.py` to reproduce the diagnostic checks. The two model weights and the low-traffic scene profile are already tracked.

Review the working-tree changes before packaging and verify the assembled release in an isolated checkout using the README commands. Keep generated outputs and local backup folders out of the release. Preserve the existing models and calibration coordinates.
