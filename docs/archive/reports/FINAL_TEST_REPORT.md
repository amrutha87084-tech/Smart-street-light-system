# Final test report

**Overall status: Core functional regressions passed. Release validation remains open.** The working copy passed all seven requested modules and all 606 checks they reported. The broader validation found export and packaging defects, and browser interaction and field accuracy remain unverified.

## Scope and environment

Tested the local Windows working copy on branch `main` at `3f72cd5`, including the pre-existing local modifications and untracked daytime assets. The tested components were `app.py` (Streamlit), `detection/` (YOLO/OpenCV inference, calibration, scene tracking, faults and video export), `automation/` (brightness, simulated heartbeat and energy), `models/`, `input_videos/`, `data/streetlight_calibrations/` and `tests/`.

| Runtime | Version |
| --- | --- |
| Python | 3.11.9 |
| OpenCV | 4.13.0.92 |
| PyTorch | 2.16.0 |
| Ultralytics | 8.4.247 |
| Streamlit | 1.67.0 |
| NumPy / pandas | 2.4.6 / 2.2.2 |
| imageio-ffmpeg | 0.8.2 |

The repository has no dependency lockfile or install manifest. The README describes a shorter install command that omits the app's direct `imageio_ffmpeg` dependency. Tests used the locally installed environment and model weights.

Original calibrations and generated output were backed up before execution. Tests ran on copied sources and assets in temporary directories. SHA-256 verification matched the pre-test hashes for all 281 checked workspace files, including application code, model weights, calibrations and outputs. This report is the only added workspace deliverable.

## Required regression modules

Each module ran with `py -3.11 -m tests.<module>` from the isolated copy. Frame counts describe the workload in that module and may include the same clips used by other modules.

| Module | Expected | Actual |
| --- | --- | --- |
| `tests.test_streetlight_pipeline` | Calibrate and monitor six lamps across three scenes, reset baselines at cuts and preserve frames | **16/16 passed**, 617 frames, 3,702 brightness measurements |
| `tests.test_pipeline_day_mode` | Preserve six positions and disable nighttime visual monitoring when no manual daytime profile is provided | **12/12 passed**, 240 frames |
| `tests.test_pipeline_calibration_failure` | Suppress invalid visual reads and false faults while keeping communication monitoring available | **57/57 passed**, 720 frames in three scenarios |
| `tests.test_integrated_fault_pipeline` | Confirm fixture-specific faults and expected recoveries, including simultaneous faults and daytime heartbeat loss | **139/139 passed**, 2,777 frames across ten runs |
| `tests.test_six_light_energy` | Balance six-lamp consumption, full-power baseline, automation savings and fault-related energy reduction | **25/25 passed**, including 600 W rated total |
| `tests.test_video_annotations` | Render glow and fault states without modifying the source frames | **53/53 passed** across twelve scenarios |
| `tests.test_integrated_video_processor` | Process legacy, nighttime and daytime fixtures, preserving video properties and generating reports | **304/304 passed**, 2,537 frames across nine runs |

## Nighttime controls and calibration

| Check | Expected | Actual |
| --- | --- | --- |
| Empty road | 5% | **Pass**, 798 integrated nighttime CSV frames |
| Low traffic | 40% for 1–2 detected vehicles or people | **Pass**, 793 frames |
| Medium traffic | 70% for 3–5 detected vehicles or people | **Pass**, 177 frames |
| High traffic | 100% for at least 6 detected vehicles or people | **Pass**, 289 frames |
| Smooth transitions | Monotonic rise/fall without overshoot | **Pass**, independent 5↔100% checks at 24, 30 and 60 FPS. The largest adjacent normal command step in the 24 FPS integration exports was 5 percentage points. |
| Scene changes and automatic calibration | Recalibrate six lamp positions and reset baselines per camera scene | **Pass** for the nighttime multi-camera fixture. The pipeline found three scenes in 617 frames, calibrated all three and reset the baseline at both cuts. Nighttime scenes passed the repository-wide calibration sweep. |

The traffic target counts above come from 2,057 nighttime integration CSV rows. The check recomputed each target from the exported vehicle and pedestrian counts. It establishes controller behavior under YOLO's reported counts. The clips lack an independent per-frame count oracle.

## Faults and recoveries

| Fault | Expected | Actual |
| --- | --- | --- |
| Complete Light Failure | Confirm the sustained loss on SL1 in the supplied failure clip | **Pass**, frame 74 at 3.083 s. That clip ends with the fault active. The synthetic detector transition test separately confirmed exit from complete failure and eventual recovery. |
| Insufficient Brightness | Confirm dimming on SR2 and recover after normal brightness | **Pass**, fault at frame 81, recovery at 169 |
| Flickering | Confirm repeated brightness changes on SL2 and clear after stabilization | **Pass**, fault at frame 85, recovery at 191 |
| Communication Failure | Confirm missed simulated heartbeats and clear after return | **Pass**, SR1 fault at frame 72, recovery at 180 in the standard simulation |
| Daytime Light ON | Confirm sustained visible lamps under 0% command, then recover after observed OFF | **Pass**, six faults at frame 59 and six recoveries at frame 131 in the constructed OFF→ON→OFF sequence |

The simultaneous nighttime fixture also retained separate flickering and communication states on SL2. In the constructed daytime sequence, SR1 communication remained faulty after all six lamps recovered at frame 131 and recovered independently at frame 156 (6.5 s).

## Daytime controls

| Check | Expected | Actual |
| --- | --- | --- |
| Manual six-point calibration | Assign SL1–SL3 and SR1–SR3 to distinct, normalized points | **Pass**, six injected mouse clicks on the daytime frame reproduced the saved coordinates. The pipeline loaded the profile and rejected missing IDs, duplicate points and an out-of-range coordinate. Injected Escape cancelled the selector. |
| Lights OFF fixture | Six lamps observed OFF, zero daytime faults | **Pass**, all six lamps read OFF on all 240 frames of `day_traffic.mp4`, with no fault events |
| Synthetic lights ON fixture | Six confirmed daytime faults under 0% command | **Pass**, six lamps read ON on all 240 frames and confirmed at frame 11 (0.458 s, zero-indexed). All 1,440 lamp CSV rows retained 0% simulated and target brightness, with zero simulated energy. |
| Confirmation and recovery | Require sustained observations in each direction | **Pass**, synthetic ON began at frame 48 and OFF resumed at frame 120. Six confirmations and six recoveries followed on the twelfth consecutive frame of each state. |
| Daytime without a profile | Suppress visual measurements and retain simulated communication | **Pass** in the older protection regression and integration test |
| Independent communication | Continue checking heartbeats during daylight even with a simultaneous visual fault | **Pass**, both statuses coexisted during the injected daytime outage |

## Annotations and output files

| Item | Expected | Actual |
| --- | --- | --- |
| Label placement and separation | Six labels near their lamps with no inter-label overlap | **Pass** for inspected nighttime scenes and the synthetic daytime preview. Instrumented 1280×720 renders put each label rectangle 31 px from its associated lamp center at the nearest edge. The rectangles did not intersect. A 320×180 clustered stress case also retained all six labels. |
| Label backgrounds, lamp cores and glow | Unfilled lamp labels, readable cores and glow | **Pass**. Instrumented lamp labels drew no opaque rectangles and the sampled core pixels remained intact. Reviewed nighttime previews showed glow. The renderer disabled artificial glow in Day mode. The bottom information panel uses its own dark backing. |
| Status colours | Green healthy, amber warning, red critical, grey monitoring | **Pass** in the annotation regression and visual samples. The full daytime synthetic export used amber for confirmed DAY ON. |
| Processed MP4 | Decodable and preserves source dimensions, frame rate and frame count | **Pass** for the nine regression runs and the Streamlit Day run. The latter's source, processed MP4 and H.264 browser copy were all 1280×720 at 24 FPS with 240 decodable frames. **Fail** for a decodable 641×359 MP4. The direct processor wrote 640×358, retained all five frames and reported 29.97 FPS versus the source's 30000/1001 FPS. |
| Traffic CSV | One synchronized record per processed frame | **Pass**, 240 rows for the dashboard run, including counts, frame/time, scene and targets |
| Individual streetlight CSV | Six records per processed frame with individual fields | **Pass**, 1,440 rows in the dashboard run, 240 per lamp. Daytime observed state, confirmed state, fault flag and energy basis were present. |
| Energy | Reconcile 6 × 100 W × runtime against consumption and savings | **Pass**. Ten seconds at full power gives 0.00166667 kWh. The dashboard reported that baseline, 0 kWh simulated consumption, 0.00166667 kWh potential automation reduction and 0 kWh fault reduction. Physical consumption of lit lamps is unknown. |
| Fault and recovery records | Retain ID, lamp, category, event, source, time and status | **Pass** in the integration runs. Streamlit displayed event records. Its downloads provide the MP4, traffic CSV and per-frame lamp CSV. A dedicated event-history export is absent. |

## Streamlit dashboard

Streamlit AppTest exercised the existing UI with a full built-in synthetic daytime run using the installed model. It verified both Day/Night buttons, the upload picker and disabled Start guard with no video, nighttime demo selection, saved calibration, JSON calibration option, the camera-match guard, the no-visual-monitoring option, and the simulation override that selects and locks the synthetic source. It also verified the completed report survives a mode rerun, the video component and all three download buttons exist, and the payload contains a decodable H.264 video and valid CSV bytes. The dashboard warned that physical consumption and realized savings are unknown.

A localhost server returned HTTP 200 at both the root and health endpoint. The browser automation could not start because Windows denied registration of its sandbox runtime. Browser playback controls, actual file uploads and clicked downloads remain manual checks. Streamlit emitted a deprecation warning for the current `use_container_width` calls during the run.

## Identified issues and recommended fixes

| Priority | Finding | Recommended fix after approval |
| --- | --- | --- |
| High | **Default daytime setup depends on locally untracked files.** The no-profile AppTest reproduced “Saved daytime calibration not found.” `day_traffic.json`, `day_traffic_lights_on_synthetic.mp4` and `detection/daytime_light_detector.py` were all untracked, and the modified pipeline imports the detector. The working copy succeeded with those files present. | Include the detector and appropriate demo/profile assets in the release, or document reproducible fixture generation and make the unavailable options explicit in a fresh checkout. Validate the resulting clean install. |
| Medium | **Odd MP4 dimensions are silently changed.** A 641×359 input becomes 640×358 in `detection/video_processor.py`. | Use an encoding path that preserves odd dimensions, or surface an explicit unsupported-size error if exact preservation is unavailable. Add an odd-dimension and fractional-FPS regression. |
| Medium | **Legacy tests depend on missing calibration fixtures.** A number of scripts expect `data/streetlight_calibrations/low_traffic.json`. The skipped click-selector runner opens `Complete_light_failure.mp4` and would write to that low-traffic filename. | Point the affected tests at the matching checked-in fixture and make the selector writer derive or explicitly validate the filename from the source clip. |
| Medium | **The standalone six-lamp detector missed `low_traffic.mp4`.** Its diagnostic reported `Success: False` for that clip. The integrated scene calibration succeeded on the same input. | Trace the discrepancy between `identify_eight_lights` and the integrated calibration path. Cover the standalone entry point with an asserted low-traffic fixture if it remains supported. |
| Low | **Diagnostic exit status can hide check failures.** The all-video scene calibration script exits successfully even when individual calibrations fail, and the legacy smoke script catches processing errors and prints them without a nonzero exit. | Have assertion-based runners exit nonzero on failed expectations. Mark exploratory preview scripts as diagnostics and report unsupported input separately. |
| Low | **Setup metadata and README lag the implementation.** The direct browser conversion dependency and current daytime functionality are missing from the setup documentation. | Add a tested dependency manifest and document Day calibration setup and the synthetic demo. |
| Low | **Streamlit reports a widget-width deprecation.** The current environment still renders the calls. | Replace deprecated parameters on a subsequent maintenance change and check the existing layout in the browser. |

## Limitations and manual verification

- The synthetic daytime clip overlays bright cores and glow at the same six coordinates used for calibration. It validates the ROI measurement, confirmation timing and end-to-end handling of that fixture. It provides no field estimate of false positives or missed detections under sun glare, reflections, changing exposure or unknown lamp geometry.
- The automatic scene-calibration diagnostic succeeded on 10 of 14 scenes across 11 clips. All four unsuccessful scenes were from daytime inputs. The intended daytime monitoring path uses a manual six-point profile for a fixed camera, and the included mixed daytime clip was segmented into two scenes. Provisional automatic coincidence with a lamp location still warrants review.
- Visual nighttime results come from repository fixtures with expected test behavior. The heartbeat is software-simulated, brightness is inferred from image intensity, and energy is modeled from rated power. Independent labeled feeds, physical telemetry and measured power are needed to establish field accuracy and savings.
- In a browser, upload a real video plus matching calibration JSON, confirm the source-camera check, play and seek through the resulting video, then click and open each downloaded file. Also check the six-click HighGUI interaction with a real mouse and confirm each lamp point before saving.
- Review full-motion annotation legibility at native resolution on each target camera. Sampled labels avoided one another and their lamp cores. Existing camera overlays and dense traffic annotations can still affect readability.
- There is no dedicated fault/recovery CSV export. If an auditable event download is required, add one based on the unified event list.

## Additional repository checks

The repository contains 50 `tests/test_*.py` scripts. All 49 unattended modules were executed. Forty-seven returned exit 0 and two returned exit 1 because a legacy fixture was missing. The table lists all 42 modules beyond the seven required regressions. A zero exit records script completion. Preview-only scripts and diagnostics can require visual judgment or report individual failures without changing their exit code.

The OpenCV mouse-driven `tests.test_streetlight_selector` runner was excluded from the unattended batch. The supplemental selector check injected six clicks and Escape without invoking the runner's calibration writer. `py -3.11 -m pip check` found no broken requirements, and `py -3.11 -m detection.test_yolo` loaded the local YOLOv8 model and listed all five expected traffic classes.

The supplemental controller, pipeline and annotation checks passed 26/26. Dashboard smoke checks passed 14/14 and independent CSV checks passed 3/3. Edge checks passed 5/7. The two failed expectations were availability of the default Day profile with no local copy and exact odd-frame-size retention.

| Module under `tests` | Exit | Seconds | Observation |
| --- | ---: | ---: | --- |
| `test_all_detection_boxes` | 0 | 5.5 | Preview generated |
| `test_all_scene_calibrations` | 0 | 41.1 | 10/14 scenes calibrated. Four daytime scene failures reported despite zero exit |
| `test_all_scene_changes` | 0 | 19.6 | 11 clips scanned. Three scene boundaries total |
| `test_all_video_calibrations` | 0 | 23 | 8/11 provisional selections. Three daytime input selections failed |
| `test_automatic_calibration` | 0 | 8.2 | Completed |
| `test_automatic_communication_failure` | 0 | 9.8 | Completed |
| `test_automatic_flickering` | 0 | 8.9 | Completed |
| `test_automatic_insufficient_brightness` | 0 | 7 | Completed |
| `test_automatic_light_failure` | 0 | 7 | SL1 confirmed. No unexpected lamp failures |
| `test_automatic_selection_visual` | 0 | 9.4 | Visual preview |
| `test_brightness_classification` | 1 | 0.9 | Blocked before execution by missing low_traffic.json |
| `test_calibration_loader` | 1 | 0.3 | Blocked before execution by missing low_traffic.json |
| `test_calibration_visual` | 0 | 7 | Visual preview |
| `test_cctv_detection_alignment` | 0 | 8 | Alignment preview |
| `test_combined_fault_manager` | 0 | 0.3 | Completed |
| `test_communication_false_fault_prevention` | 0 | 13.9 | Completed |
| `test_communication_reliability` | 0 | 0.3 | Completed |
| `test_custom_streetlight` | 0 | 8.4 | Completed |
| `test_detection_multiple_frames` | 0 | 8.9 | Completed |
| `test_detector_fault_transitions` | 0 | 0.3 | Completed |
| `test_different_camera_angle` | 0 | 7.8 | Completed |
| `test_false_fault_prevention` | 0 | 10.3 | Completed |
| `test_fault_confirmation` | 0 | 6.9 | Completed |
| `test_fault_transitions` | 0 | 0.3 | Completed |
| `test_flickering_brightness_analysis` | 0 | 7.2 | Completed |
| `test_flickering_calibration` | 0 | 8 | Completed |
| `test_flickering_false_fault_prevention` | 0 | 11.7 | Completed |
| `test_insufficient_brightness_calibration` | 0 | 6.8 | Completed |
| `test_scene_brightness_monitor` | 0 | 6.2 | Completed |
| `test_scene_calibration` | 0 | 8.5 | Completed |
| `test_scene_change_detection` | 0 | 2.5 | Completed |
| `test_scene_segmentation` | 0 | 14.3 | Completed |
| `test_scene_streetlight_selection` | 0 | 10 | Completed |
| `test_scene_streetlight_tracking` | 0 | 9.5 | Completed |
| `test_six_light_simulation` | 0 | 0.2 | Completed |
| `test_six_streetlight_selection` | 0 | 5.6 | Completed |
| `test_streetlight_detection` | 0 | 11.3 | Three of four clips succeeded. Standalone six-lamp detection failed on low_traffic.mp4 despite zero exit |
| `test_streetlight_monitor` | 0 | 1 | Completed |
| `test_streetlight_selection` | 0 | 5.4 | Completed |
| `test_streetlight_tracking` | 0 | 6 | Completed |
| `test_video_combined_faults` | 0 | 5.6 | Completed |
| `test_video` | 0 | 53.5 | Completed and emitted 240 frames |

## Evidence

QA root on this machine is `C:/Users/beast/AppData/Local/Temp/streetlight-final-qa-20261221-215711`. `backup/` stores the original output and calibration copies. `logs/` contains each module's console output. `regressions.csv` records exit status and elapsed seconds. The `supplemental.json`, `edge.json`, `dashboard.json` and `csv.json` files retain independent checks and their actual results. `run/output/streetlight_tests/` contains regression reports and generated previews. `dashboard/output/` contains the Day run's original MP4 and both CSV files, and `dashboard_browser_test.mp4` is its browser-format export.

