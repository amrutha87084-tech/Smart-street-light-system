# Frontend redesign report

## Delivery

The Streamlit app now opens a dark, video-first monitoring console. The layout groups lighting, video selection and calibration in the sidebar, with compact traffic metrics, a source or processed video, six separate lamp panels, and tabbed results. The initial view opens on the bundled Low Traffic nighttime demo so there is a real preview immediately. Upload remains available from the same source selector.

The interface uses the existing `streamlit==1.67.0` installation and its existing Altair dependency. The lighting control and telemetry use Streamlit Components v2. Styles, SVGs and scripts ship locally. [Streamlit component mounting reference](https://docs.streamlit.io/develop/concepts/custom-components/components-v2/mount)

## Changed files

| File | Purpose |
| --- | --- |
| `app.py` | Sidebar and session setup, live callback presentation, video source and result layout, and existing processing integration |
| `dashboard_ui.py` | Source previews, component bindings, display data, fault history, charts and download views |
| `.streamlit/config.toml` | Dark theme for native controls |
| `dashboard_assets/dashboard.css` | Layout, native widget treatments, spacing and responsive styling |
| `dashboard_assets/lighting.css` | Lighting switch presentation, motion and reduced-motion rules |
| `dashboard_assets/lighting.js` | Lighting switch interaction, roving keyboard focus and Streamlit state binding |
| `dashboard_assets/components.css` | Responsive telemetry, streetlight cards and brightness styling |
| `dashboard_assets/telemetry.js` | Persistent metrics and six SVG lamps updated from the actual live callback |
| `FRONTEND_REDESIGN_REPORT.md` | Implementation, verification and evidence |

No dependency, test, detector, model, calibration, annotation, glow, brightness, event, or report-schema file was changed. Tests and browser processing ran in isolated copies. The timestamped backup includes the uncommitted working tree and untracked assets. Hash verification matched 290 of 293 baseline files, including every backend source, model, test, input video and calibration checked. Three generated workspace outputs changed during the task: output/processed_traffic.mp4, output/streetlight_results.csv and output/traffic_results.csv. Their timestamps differ from the artifacts produced in the isolated QA copies. The pre-task versions are backed up, and the newer workspace outputs were left in place. No Git stage, commit or push was performed.

## Interactions and data

- The Day/Night switch updates Streamlit lighting state. Its active track, rising sun, rotating rays, crescent and fading stars transition over 450 ms. A selected radio receives focus, and arrows, Home, End, Space and Enter work through the radio-group or native button handling. Changing the mode does not start analysis.
- The first-frame preview displays the real selected clip and shows its filename, dimensions, FPS and duration where available. Upload errors are shown near Start. The processed player and three downloads use the existing media and CSV payloads.
- Live frames and metrics share the callback's processed frame number. The app shows pipeline status when the callback reports it. Sidebar inputs and Start are disabled while analysis runs. Metrics tween numeric values over 220 ms and the lamp brightness bar and illumination over 320 ms. Fault and recovery changes use a brief outline transition. Lamp flicker is applied only when the per-lamp fault list contains Flickering. Communication faults do not change the supplied brightness.
- Each lamp distinguishes the target, simulated brightness, observed state, visual condition, communication and severity. Daytime Light ON is shown as an observed fault while the simulated and target readings remain 0%. The energy view labels simulated output, keeps existing totals and heartbeat statistics, and plots brightness and traffic density from the traffic report. The fault history retains event, recovery and source fields and can be filtered by lamp.
- Motion is removed or shortened through `prefers-reduced-motion`. Native controls preserve focus indicators. There are no perpetual idle animations in the custom interface. Fault-specific flicker is the only sustained custom animation. No formal CPU benchmark was performed.

## Verification

### Backend

| Module | Passing checks |
| --- | ---: |
| `tests.test_streetlight_pipeline` | 16/16 |
| `tests.test_pipeline_day_mode` | 12/12 |
| `tests.test_pipeline_calibration_failure` | 57/57 |
| `tests.test_integrated_fault_pipeline` | 139/139 |
| `tests.test_six_light_energy` | 25/25 |
| `tests.test_video_annotations` | 53/53 |
| `tests.test_integrated_video_processor` | 304/304 |
| **Total** | **606/606** |

All seven modules returned exit code 0 on the final regression run.

### Edge browser

- Streamlit started in a fresh process against the pinned environment. Headless Edge showed all seven Night and both Day demos and all six lamp IDs. The selection changed through pointer and keyboard interactions. The animated switch reported a 450 ms transition in normal mode and zero duration with reduced motion.
- A full 240-frame Night demo rendered actual live annotated frames, non-placeholder metrics, the disabled Start state during analysis, the final player and the energy charts. Browser playback advanced. Both CSV download actions and the MP4 download completed. CSV headers were checked on the downloaded files.
- The full synthetic Day demo produced six confirmed daytime alerts. All six panels displayed 0% target and simulated brightness with observed warnings. Toggling the simulation changed the selected input to the synthetic demo.
- Edge rejected an invalid video. An actual video upload with manual JSON calibration required camera confirmation before Start, then processed the 240-frame Day lights-OFF clip with zero recorded events. Switching lighting modes retained the uploaded source and confirmed matching calibration.
- The idle desktop, laptop, tablet and phone layouts were inspected at 1440, 1280, 768 and 390 pixels. Edge reported no horizontal overflow in the main viewport. The final check verified the heading below the fixed header, the decoded sidebar icon, and the readable saved profile caption. Final assets passed Python and JavaScript syntax checks.

The browser screenshots show real source frames and real processing results. The browser laptop and mobile checks used headless Edge. Exact visual appearance on other browser engines and long-duration video performance were outside this run. Synthetic daylight cases establish the observed behavior of the supplied clips. Field detection accuracy and physical electricity usage require separate validation.

## Screenshots and evidence

- [Before · original Streamlit dashboard](C:/Users/beast/AppData/Local/Temp/streetlight-frontend-20261221-225356/before-desktop.png)
- [After · desktop Night console](C:/Users/beast/AppData/Local/Temp/streetlight-frontend-20261221-225356/after-desktop.png)
- [After · laptop Day mode](C:/Users/beast/AppData/Local/Temp/streetlight-frontend-20261221-225356/after-day.png)
- [After · live analysis](C:/Users/beast/AppData/Local/Temp/streetlight-frontend-20261221-225356/after-live.png)
- [After · synthetic Day faults](C:/Users/beast/AppData/Local/Temp/streetlight-frontend-20261221-225356/after-faults.png)
- [After · energy charts](C:/Users/beast/AppData/Local/Temp/streetlight-frontend-20261221-225356/after-energy.png)
- [After · tablet](C:/Users/beast/AppData/Local/Temp/streetlight-frontend-20261221-225356/after-768.png)
- [After · phone](C:/Users/beast/AppData/Local/Temp/streetlight-frontend-20261221-225356/after-390.png)

Backup and detailed logs are in [the local frontend QA directory](C:/Users/beast/AppData/Local/Temp/streetlight-frontend-20261221-225356).

## Start the dashboard

Run from the repository root using the installed requirements.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

