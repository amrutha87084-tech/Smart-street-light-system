# Premium frontend redesign report

## Review status

The startup animation and the approved Monitor, Analytics, and Reports design are integrated into `app.py`. The main dashboard uses the existing processing pipeline and actual run data. The isolated prototype remains available for visual review.

## Main dashboard integration

- Monitor combines the landscape Day/Night control, native demo and upload controls, calibration, full-frame video, live metrics, and inspectable lamps. Analytics includes brightness and traffic trends, energy totals, and clickable event markers. Reports includes fault and recovery history, heartbeat counts, final lamp states, and the three original downloads.
- The browser stores the appearance preference. Appearance and section switches work during analysis without starting a Streamlit rerun. While processing, Monitor stays visible even when another section is open.
- Dashboard runs write to separate folders under `output/dashboard_runs/`. This preserves prior videos and CSVs. The command-line processor continues to use `output/` by default.
- On Windows, all seven core regression modules passed **606 of 606 checks**. The two additional video-dimension tests passed. [Regression exit codes](C:/Users/beast/AppData/Local/Temp/streetlight-integration-20261222-055840/final-core-results.json)
- Edge verified live Night processing, theme and navigation during a run, and the SL2 flickering recovery jump in the previous processed video at **7.958 s**. The synthetic Day lights-ON demo produced **240 traffic rows** and **1,440 lamp rows** with target brightness at **0%**. Edge verified the Analytics marker, filtered fault seek, video and CSV downloads, video and JSON uploads, camera confirmation, the daytime option without visual monitoring, and navigation at a 390 px viewport. These are software and demonstration checks. Field detection accuracy and physical energy consumption require separate measurements.
- The working files were copied before editing. The two YOLO weights and checked Day and low-traffic calibration profiles matched the pre-edit copies by SHA-256. No files were staged, committed, or pushed. [Integration backup](C:/Users/beast/AppData/Local/Temp/streetlight-integration-20261222-055840/backup)

## Backup

The [pre-change working-tree backup](C:/Users/beast/AppData/Local/Temp/streetlight-premium-backup-20261222-050537/working-tree) includes the existing uncommitted files and untracked runtime assets. SHA-256 matched 111 source, test, asset, model, input, and calibration files against the workspace copies. The [initial Git status](C:/Users/beast/AppData/Local/Temp/streetlight-premium-backup-20261222-050537/git-status.txt) records the pre-existing changes. Phase 1 added this report. Phase 2 added the separate prototype listed below.

## Before-and-after feature inventory

The current application was compared with the [previous frontend backup](C:/Users/beast/AppData/Local/Temp/streetlight-frontend-20261221-225356/backup/app.py). The destination column describes the integration plan and is an acceptance checklist.

| Area | Working baseline and earlier UI | Destination after approval |
| --- | --- | --- |
| Operating mode | Independent Day/Night backend mode. Day-only lights-ON simulation. automatic Night calibration. Day saved profile, JSON upload, camera-view confirmation, and Day without visual monitoring | Monitor controls. Add a landscape selector bound to the same operating state. Keep the removed fault injection switches outside the UI. |
| Video source | Video upload, seven Night demos, two Day demos, filename, first-frame preview, duration, dimensions, FPS, frame count, source validation, and Start gate | Monitor source controls, with the same options and validation. |
| Analysis and playback | Live annotated frames, pipeline status, processed and total frame counts when available, progress, restart action, processed video player, and previous-run playback when the source changes | Monitor video and controls. Keep the video visible during navigation and appearance changes. |
| Live metrics | Vehicles, pedestrians, traffic density, target brightness, average simulated brightness, healthy streetlights, active faults, simulated energy. The earlier UI also displayed faulty-light count separately from active-fault count. | Monitor metrics. Retain both fault counts because one lamp can have multiple faults. |
| Lamp details | Six cards show simulated and target brightness, observed and visual states, communication, severity and active faults. The older live and final tables also included the explicit Simulated Status column. | Monitor road illustration and inspectable lamp details, with the full live and final tables available alongside it. Reports will also expose the final result table. |
| Faults and recovery | All five fault types, summary counts, fault and recovery history, streetlight filter, communication totals, and no-event states | Active summary visible in Monitor. Full history and recoveries in Reports. |
| Communication | Independent status per lamp, transmitted and missed totals, historical communication states in the streetlight CSV, communication events, and per-lamp heartbeat counts available from the backend | Link state remains visible in Monitor. Reports expose totals and recorded per-lamp or per-frame data where available. |
| Energy | Simulated consumption, full-power baseline, potential automation savings percentage, automation reduction, fault-related reduction, and the warning about unknown physical consumption during a Daytime Light ON fault | Analytics, with existing units and interpretation. |
| Trends | Interactive simulated versus target brightness, categorical traffic-density chart, and the underlying readings | Analytics, with the same series, readings, tooltips and time axis. |
| Results and downloads | Run counts, full MP4, traffic CSV, streetlight CSV, and conversion warning when applicable | Reports, with original export payloads, filenames and schemas. |
| Appearance | Static dark theme, separate Day/Night operating control | Independent ivory and charcoal themes with a browser-persisted preference. Theme and navigation changes must leave the current run and operating settings intact. |

### Visible table contracts

- **Live and final streetlight status** — Streetlight, Observed Lamp, Simulated Status, Simulated Brightness (%), Target Brightness (%), Visual Status, Communication, Severity, Active Faults.
- **Fault and recovery history** — Event ID, Time (s), Frame, Streetlight, Category, Event, Status, Previous Status, Source.
- **Per-streetlight energy** — Streetlight, Simulated consumption (kWh), Baseline (kWh), Automation savings (kWh), Fault reduction (kWh).
- **Trend data** — Time Seconds, Traffic Density, Vehicle Count, Pedestrian Count, Target Brightness, Streetlight Brightness.

### Export contracts

- **Processed video** — processed_traffic.mp4.
- **Traffic CSV** — Frame Number, Vehicle Count, Pedestrian Count, Traffic Density, Streetlight Brightness, Frame Index, Time Seconds, Scene ID, Target Brightness, Healthy Streetlights, Faulty Streetlights, Monitoring Streetlights, Active Faults, Calibration Successful, Monitoring Status.
- **Streetlight CSV** — Frame Number, Frame Index, Time Seconds, Scene ID, Streetlight ID, Lighting Condition, Calibration Successful, Simulated Brightness Percent, Normal Brightness Percent, Target Brightness Percent, Simulated Light Status, Measured Image Brightness, Baseline Image Brightness, Image Brightness Reduction Percent, Visual Status, Communication Status, Severity, Active Faults, Flickering Frequency Hz, Energy Consumed kWh. The manual daytime path appends Observed Lamp Status, Confirmed Lamp Status, Daytime ON Fault and Energy Reporting Basis.

## Phase 2 review

The approved design board is now reflected in the isolated Streamlit prototype at `premium_prototype/app.py`. Its top navigation, two landscape mode choices, wide camera panel, six-lamp road illustration, and compact status table follow the board's structure. The board's hardware dimensions and illustrative readings are excluded.

| Review artifact | What to look for |
| --- | --- |
| [Light appearance](C:/Users/beast/AppData/Local/Temp/streetlight-premium-review-20261222-051611/light.png) | Warm ivory, electric-blue controls, lime details, and the full road-monitor composition |
| [Dark appearance](C:/Users/beast/AppData/Local/Temp/streetlight-premium-review-20261222-051611/dark.png) | Charcoal palette with the same Night operating mode and recorded readings |
| [Daytime fault](C:/Users/beast/AppData/Local/Temp/streetlight-premium-review-20261222-051611/day-fault.png) | Observed ON warning with target and simulated brightness at 0%, plus inspectable lamp detail |
| [Startup animation](C:/Users/beast/AppData/Local/Temp/streetlight-premium-review-20261222-051611/startup.gif) | Logo drawing, staggered lamp reveal, sequential illumination and road sweep |
| [Startup still](C:/Users/beast/AppData/Local/Temp/streetlight-premium-review-20261222-051611/startup.png) | Branding and indeterminate indicator in the motion showcase |
| [Analytics](C:/Users/beast/AppData/Local/Temp/streetlight-premium-review-20261222-051611/analytics.png) | Theme-aware recorded readings and brightness trend preview |
| [Tablet](C:/Users/beast/AppData/Local/Temp/streetlight-premium-review-20261222-051611/tablet.png) · [Phone](C:/Users/beast/AppData/Local/Temp/streetlight-premium-review-20261222-051611/mobile.png) | Responsive control and monitor layouts |

The prototype uses stills and readings from previously verified Night, Day lights-OFF and synthetic Day lights-ON runs. The animated theme preference is browser-local and independent of operating mode. On each full page load, the startup overlay lights three lamps in sequence over two seconds and holds them lit for another two seconds. It fades out once the hold ends and the camera preview is ready. With reduced motion enabled, the lamps appear lit and hold for two seconds. The review route plays the animation on demand. The camera always shows the full frame. A follow-up Edge check verified the recorded preview at desktop and phone widths and an uploaded video at its native aspect ratio.

Edge passed the theme switch and persistence checks, keyboard Day/Night selection, all three navigation views, lamp inspection, the six synthetic Day warnings with 0% simulated and commanded output, full-frame selection, reduced-motion settings, and tablet and phone overflow checks. The [browser evidence](C:/Users/beast/AppData/Local/Temp/streetlight-premium-review-20261222-051611/final-browser.log) and [acceptance script](C:/Users/beast/AppData/Local/Temp/streetlight-premium-review-20261222-051611/final-check.py) are available.

The review uses custom Streamlit components and recorded data. The action in the prototype shows the saved fixture or plays a local preview. It does not run inference or export a new result. Native Streamlit data-grid and chart theming, uninterrupted controls during actual processing, the complete reporting workflow, and the seven regressions remain integration checks after approval.

### Prototype files

- `premium_prototype/app.py` — isolated Streamlit entry point and packaged data loader.
- `premium_prototype/shell.css` and `premium_prototype/prototype.css` — prototype shell, themes, responsive layout and animation.
- `premium_prototype/prototype.js` — interactive navigation, appearance, operating mode, camera and lamp inspection.
- `premium_prototype/assets/recordings.json`, `night.jpg`, `day.jpg` and `day_fault.jpg` — recorded review fixtures.

Run the prototype separately from the working app.

```powershell
.\.venv\Scripts\python.exe -m streamlit run premium_prototype/app.py --server.port 8773
```

Open the [prototype](http://localhost:8773) or the [startup motion showcase](http://localhost:8773/?view=startup) while that server is running.

### Fault-to-video review workflow

In Night mode, select **Fault and recovery** and inspect **SL2**. Its recorded communication failure and flickering fault have separate **Watch fault** and **Watch recovery** actions. The same events are available from Analytics markers and Reports. An event opens the full-frame processed recording paused on the frame that logged it, highlights the affected lamp, and keeps the saved snapshot readings identified separately. The synthetic Day recording offers fault actions for all six lamps and shows no recovery actions because that recording has no recovery events.

The Night example uses the simultaneous-faults case from the previously verified integrated video processor report. The Day example uses the recorded synthetic Day run and its console timestamps. The browser copies, `night_incident.mp4` and `day_fault.mp4`, retain the source frames, dimensions and frame rate. Edge verified SL2 fault and recovery seeks, the Analytics and Reports links, lamp selection, full-frame playback, and the synthetic Day fault without a recovery. See the [video jump](C:/Users/beast/AppData/Local/Temp/streetlight-premium-review-20261222-051611/event-watch.png), [paired events in Reports](C:/Users/beast/AppData/Local/Temp/streetlight-premium-review-20261222-051611/event-reports.png), and [browser verification](C:/Users/beast/AppData/Local/Temp/streetlight-premium-review-20261222-051611/event-browser.log).

## Architecture and review gate

The main app uses Streamlit widgets for processing inputs. A browser-side component handles navigation, appearance and video seeks. Read-only event and lamp tables follow the browser appearance. The expandable raw trend grid uses Streamlit's configured theme. The isolated prototype still uses recorded review fixtures. [Streamlit configuration theming](https://docs.streamlit.io/develop/concepts/configuration/theming) · [Component theming](https://docs.streamlit.io/develop/concepts/custom-components/components-v2/theming) · [Component mounting and state](https://docs.streamlit.io/develop/concepts/custom-components/components-v2/mount)

## Regression baseline and startup

The [frontend redesign report](FRONTEND_REDESIGN_REPORT.md) records the original baseline. The main dashboard integration matched it on the seven core modules.

Run the current application from the repository root after installing its existing requirements.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```
