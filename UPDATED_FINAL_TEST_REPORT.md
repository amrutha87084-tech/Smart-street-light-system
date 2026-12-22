# Updated final test report

**Release candidate status: All requested functional checks passed in the release snapshot. Git inclusion is pending approval.**

The review started from [FINAL_TEST_REPORT.md](FINAL_TEST_REPORT.md) and the existing local changes on branch `main` at `3f72cd5`. This update addresses packaging, calibration fixture provenance, standalone detection, dimension validation, diagnostic exit codes, and installation instructions. No commit, push, or staging operation was performed.

## Release contents

The following files existed locally before this work and are required by the current Day implementation.

| Required untracked path | Purpose |
| --- | --- |
| `detection/daytime_light_detector.py` | Runtime detector imported by the streetlight pipeline |
| `data/streetlight_calibrations/day_traffic.json` | Default six-lamp fixed-camera profile used by both Day demos |
| `input_videos/day_traffic_lights_on_synthetic.mp4` | Built-in Day lights-ON demonstration used by the simulation toggle |

The tracked `input_videos/day_traffic.mp4` supplies the lights-OFF Day demo. Both YOLO weight files, the seven Night demos, and `data/streetlight_calibrations/scenes/low_traffic.json` are already tracked. The release also needs the current working-tree revisions of the already tracked `app.py`, `detection/combined_fault_manager.py`, `detection/streetlight_pipeline.py`, `detection/video_annotations.py`, and `detection/video_processor.py`. Those revisions include the existing Day implementation. This work added only the dimension guard to the last of those files.

The new `requirements.txt`, `tests/calibration_fixtures.py`, and `tests/test_video_dimensions.py` are part of the release change set. The latter two support the regressions. The draft video-generation script, its duplicate video, the other untracked daytime clips, and the backup directories are outside the runtime and test fixture requirements. This updated report is a QA deliverable.

The checkout-style verification started with a Git archive of the tracked runnable project at HEAD and overlaid the intended runtime changes and those three untracked Day assets. Testing used that release snapshot and separate copies for diagnostics and Streamlit. An initial test attempt started before dependency installation completed and hit import errors. All seven modules were run again from the start after installation completed, and only that completed run is counted below. A checkout of the currently published revision will receive these changes only after they are committed and published with approval.

## Repairs and evidence

| Previous issue | Change and expected behavior | Actual result |
| --- | --- | --- |
| Default Day mode required local assets | Include the existing detector, saved profile, and synthetic demonstration in the release snapshot | Both Day demos completed in a fresh Streamlit installation. The saved profile was available by default. |
| Legacy tests expected a missing flat `low_traffic.json` | Use the existing tracked scene fixture, verify its source and frame bounds, and validate the flat loader against the matching tracked automatic profile | `test_calibration_loader` and `test_brightness_classification` passed through both module and direct entry points. The classifier checked 18 expected outputs. |
| Standalone detector missed `low_traffic.mp4` | Preserve successful existing results. If the standalone selection fails, use the existing temporal scene calibration for a successfully calibrated single scene | All four standalone diagnostic clips passed. The low-traffic fallback found six lamps. The highest location difference from the tracked reference was 0.020 px. |
| Odd-sized video silently lost pixels | Reject odd width or height before calibration, output allocation, or file creation through the current MP4 writer | 641×360, 642×359, and 641×359 were rejected with the dimensions and even-size requirement in the error. Existing test output files survived byte-for-byte. A 642×360 clip at 30000/1001 FPS preserved all five frames, dimensions, and FPS to three decimal places. |
| Diagnostics could print failure and exit zero | Return nonzero for failed required checks, preserve diagnostic output, and make the automatic calibration diagnostics default to the shipped nighttime clips | All 36 additional unattended modules completed with exit 0. Both explicit daylight tests of the automatic calibration diagnostics and one injected legacy processing failure returned exit 1 as expected. |
| Missing tested dependency setup | Install the pinned runtime packages in an empty Python 3.11 venv and validate the release snapshot | `pip install -r requirements.txt` and `pip check` succeeded. The fresh environment loaded both weights, completed inference, and rendered the dashboard. Tested with Python 3.11.9, OpenCV 4.13.0.92, PyTorch 2.16.0, torchvision 0.29.2, Ultralytics 8.4.247, Streamlit 1.67.0, NumPy 2.4.6, pandas 2.2.2, and imageio-ffmpeg 0.8.2. |
| README lacked current setup and operation | Document Day/Night controls, six-point calibration, available demos, output constraints, and regression commands | README commands match the exercised Python installation, module entry points, and app startup. |

### Low-traffic camera verification

The existing calibration identifies `low_traffic.mp4`, scene 1, frames 0–239 at 24 FPS. The six points were overlaid on decoded source frames 0, 120, and 239. The marks aligned with lamp heads on both sides of the road. A fresh calibration reproduced the saved points within 0.020 pixels. The flat `auto_low_traffic.json` profile used by the existing loader also matched six IDs, with normalized position offsets below 0.001.

At the inspected frames the standalone selector's fixed image-midpoint split produced seven candidates on the left and two on the right. The road center in that camera view lies left of the image midpoint and the inner right lamp, SR3, is at normalized x ≈ 0.478. The existing adaptive horizontal grouping in scene calibration handles this placement. The integrated implementation and both original profiles were preserved.

The interactive calibration writer now derives the output basename from the selected video and writes into `output/streetlight_tests/manual_calibration/`. Injected selections verified that it writes the supplied points and source-derived name. It refuses to overwrite a saved profile and returns nonzero when selection is cancelled. A physical HighGUI mouse session remains unverified in this round.

## Core regressions

Ran with the clean requirements environment, with local weights and the release snapshot. Exit 0 indicates a passing module.

| Module under `tests` | Checks passed | Exit | Seconds |
| --- | ---: | ---: | ---: |
| `test_streetlight_pipeline` | 16/16 | 0 | 7.2 |
| `test_pipeline_day_mode` | 12/12 | 0 | 5 |
| `test_pipeline_calibration_failure` | 57/57 | 0 | 4.7 |
| `test_integrated_fault_pipeline` | 139/139 | 0 | 19.1 |
| `test_six_light_energy` | 25/25 | 0 | 0.1 |
| `test_video_annotations` | 53/53 | 0 | 1 |
| `test_integrated_video_processor` | 304/304 | 0 | 349 |
| **Total** | **606/606** | | |

## Additional diagnostics

All 36 additional module runs completed with exit 0. This includes all previously failing modules, the new dimensions regression, and the modified assertion-bearing diagnostics. The full module names, elapsed times, and exit codes are in [diagnostics.csv](C:/Users/beast/AppData/Local/Temp/streetlight-release-qa-20261221-222413/diagnostics.csv). Each of the following negative checks returned exit 1.

| Negative check | Observed reason |
| --- | --- |
| `tests.test_all_scene_calibrations input_videos/day_traffic.mp4` | No successful automatic calibration in the daylight scene |
| `tests.test_all_video_calibrations input_videos/day_traffic.mp4` | Automatic selection failed on the daylight clip |
| `tests.test_video` with an injected processing error | Printed the failure as a nonzero process exit |

The seven shipped nighttime videos passed scene calibration for all nine scenes. The provisional selection diagnostic produced seven of seven previews. An explicitly selected daylight clip was used to verify failure handling for the two automatic-night calibration diagnostics. This does not replace the supported manual Day calibration path.

## Streamlit and export verification

On the package-clean release snapshot, the headless Streamlit server returned HTTP 200 at the root and health endpoint. AppTest exercised Night and Day buttons, the seven Night selections, the default Day profile, the synthetic selection and source override, report controls, and processing on both Day demos.

| Day demo | Confirmed daytime faults | Frames | Traffic CSV rows | Lamp CSV rows |
| --- | ---: | ---: | ---: | ---: |
| Lights OFF | 0 | 240 | 240 | 1,440 |
| Lights ON (Synthetic) | 6 | 240 | 240 | 1,440 |

Both raw and browser-compatible outputs decoded at 1280×720 and 24 FPS. Each per-lamp export retained a 0% target. The app exposed the video component and all three download widgets. This round verified their payloads and server behavior. Browser playback, native upload and download interactions, and field accuracy remain separate checks. Streamlit still reports the existing `use_container_width` deprecation. The dashboard layout was preserved.

## Preservation and evidence

Backups were created before any edits. SHA-256 verification matched 215 original model, input, calibration, and output files. The pre-existing dashboard, Day detector, annotation, integrated calibration, and fault/brightness logic matched their pre-edit backups. No model was trained or modified. No processing-speed changes were made.

Evidence is in [the local release QA folder](C:/Users/beast/AppData/Local/Temp/streetlight-release-qa-20261221-222413). `backup/` contains pre-edit sources, calibrations, and generated output. `core-final.csv`, `diagnostics.csv`, and `negative.csv` record exit codes. `logs/` contains the clean dependency install, per-module console output, and app evidence. `dashboard-artifacts/` contains the two Day browser MP4s and both CSV payloads per demo. The three `low_traffic_verified_*.jpg` files contain the calibration overlays.

