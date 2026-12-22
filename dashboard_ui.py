"""Presentation and source previews for the Streetlight Operations dashboard."""

import base64
from dataclasses import dataclass
from html import escape
from io import BytesIO
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import altair as alt
import cv2
import pandas as pd
import streamlit as st

ASSETS = Path(__file__).resolve().parent / "dashboard_assets"
LIGHT_IDS = ("SL1", "SL2", "SL3", "SR1", "SR2", "SR3")
FAULT_TYPES = (
    "COMPLETE LIGHT FAILURE", "INSUFFICIENT BRIGHTNESS", "FLICKERING",
    "COMMUNICATION FAILURE", "DAYTIME LIGHT ON",
)
VIDEO_ICON = """<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor"
stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m10 9 5 3-5 3z"/></svg>"""

component_css = (ASSETS / "components.css").read_text(encoding="utf-8")
LIGHTING_STYLES = (ASSETS / "lighting.css").read_text(encoding="utf-8")
startup_screen = st.components.v2.component(
    "streetlight_startup",
    css=(ASSETS / "startup.css").read_text(encoding="utf-8"),
    js=(ASSETS / "startup.js").read_text(encoding="utf-8"),
)
dashboard_shell = st.components.v2.component(
    "streetlight_shell",
    css=(ASSETS / "navigation.css").read_text(encoding="utf-8"),
    js=(ASSETS / "navigation.js").read_text(encoding="utf-8"),
)
lighting_control = st.components.v2.component(
    "streetlight_lighting_control",
    js=(ASSETS / "lighting.js").read_text(encoding="utf-8"),
)
telemetry = st.components.v2.component(
    "streetlight_telemetry", css=component_css,
    js=(ASSETS / "telemetry.js").read_text(encoding="utf-8"),
)


@dataclass(frozen=True)
class SourcePreview:
    resolution: tuple[int, int]
    fps: float | None
    frames: int | None
    thumbnail: bytes

    @property
    def duration(self):
        if self.fps and self.frames:
            return self.frames / self.fps
        return None


def read_video_preview(path):
    capture = cv2.VideoCapture(str(path))
    try:
        valid, frame = capture.read()
        if not valid or frame is None:
            raise ValueError("This file has no readable video frames. Select a supported video.")
        fps = capture.get(cv2.CAP_PROP_FPS)
        frames = capture.get(cv2.CAP_PROP_FRAME_COUNT)
        height, width = frame.shape[:2]
        ok, encoded = cv2.imencode(".jpg", frame)
        if not ok:
            raise ValueError("The first frame could not be rendered.")
        return SourcePreview(
            (width, height),
            fps if math.isfinite(fps) and fps > 0 else None,
            int(frames) if math.isfinite(frames) and frames >= 1 else None,
            encoded.tobytes(),
        )
    finally:
        capture.release()


@st.cache_data(show_spinner=False, max_entries=16)
def demo_preview(filename, modified_ns):
    # Include the modification time in the cache key when files are replaced.
    return read_video_preview(filename)


@st.cache_data(show_spinner=False, max_entries=2)
def uploaded_preview(filename, contents):
    with TemporaryDirectory() as directory:
        path = Path(directory) / ("preview" + Path(filename).suffix.lower())
        path.write_bytes(contents)
        return read_video_preview(path)


def icon_image(svg):
    image = base64.b64encode(svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1)
        .replace("currentColor", "#61d6c4").encode()).decode("ascii")
    return f'<img src="data:image/svg+xml;base64,{image}" alt="">'


def header(title, status=None):
    run_state = (
        f'<span class="ss-run-state" data-status="{escape(status)}">{escape(status)}</span>'
        if status else ""
    )
    st.html(
        f'<div class="ss-header"><h1>{escape(title)}</h1><i aria-hidden="true"></i>{run_state}</div>'
    )


def sidebar_section(title):
    st.html(f'<div class="ss-sidebar-section">{escape(title)}</div>')


def monitor_title(title, stage=""):
    st.html(
        f'<div class="ss-video-heading"><h2>{escape(title)}</h2>'
        f'<span>{escape(stage)}</span></div>'
    )


def show_preview(preview):
    if preview is None:
        st.html(
            f'<div class="ss-video-shell ss-empty-video">{icon_image(VIDEO_ICON)}'
            '<strong>Select a video to begin</strong>'
            '<span>Upload a clip or choose a built-in demonstration.</span></div>'
        )
    else:
        image = base64.b64encode(preview.thumbnail).decode("ascii")
        st.html(
            f'<div class="ss-video-shell"><img src="data:image/jpeg;base64,{image}" '
            'alt="First frame of the selected traffic video"></div>'
        )


def source_details(name, preview, mode, frames=None):
    seconds = preview.duration if preview else None
    width, height = preview.resolution if preview else (None, None)
    rows = [
        ("Lighting condition", f"<span data-{mode.lower()}>{escape(mode)}</span>"),
        ("Resolution", f"{width} × {height}" if preview else "—"),
        ("Frame rate", f"{preview.fps:.6g} FPS" if preview and preview.fps else "—"),
        ("Duration", f"{seconds:.2f} s" if seconds is not None else "—"),
        ("Frames", f"{frames:,}" if frames is not None else
         (f"{preview.frames:,}" if preview and preview.frames else "—")),
    ]
    details = "".join(f"<div><dt>{label}</dt><dd>{value}</dd></div>" for label, value in rows)
    description = (
        "Day mode commands 0%. A matching calibration enables observed lamp checks."
        if mode == "Day" else "Night mode adjusts simulated brightness with traffic and calibrates each camera scene."
    )
    st.html(
        '<div class="ss-details"><h3>Video source</h3>'
        f'<span class="ss-filename">{escape(name or "No video selected")}</span>'
        f"<dl>{details}</dl><p>{description}</p></div>"
    )


def snapshot(info):
    summary = info["fault_summary"]
    return {
        "vehicles": info["vehicle_count"], "people": info["pedestrian_count"],
        "density": info["traffic_density"], "target": info["target_brightness"],
        "brightness": info["brightness"], "healthy": summary["healthy_count"],
        "faults": summary["total_active_faults"], "faulty": summary["faulty_count"],
        "energy": info["energy_summary"]["total"]["total_energy_kwh"],
        "lights": info["light_states"],
    }


def metric_items(values=None):
    values = values or {}
    items = [
        {"key": key, "label": label, "value": values.get(key), "unit": unit, "digits": digits}
        for key, label, unit, digits in (
            ("vehicles", "Vehicles", "", 0), ("people", "Pedestrians", "", 0),
            ("density", "Traffic density", "", 0), ("target", "Target brightness", "%", 1),
            ("brightness", "Avg. simulated brightness", "%", 1), ("healthy", "Healthy streetlights", "", 0),
            ("faulty", "Faulty streetlights", "", 0), ("faults", "Active faults", "", 0),
            ("energy", "Simulated energy", "kWh", 6),
        )
    ]
    return items


def lamp_items(states=None):
    items = []
    for light_id in LIGHT_IDS:
        state = (states or {}).get(light_id) or {}
        faults = state.get("active_faults") or []
        items.append({
            "id": light_id, "brightness": state.get("brightness"),
            "target": state.get("target_brightness"), "observed": state.get("observed_lamp_status"),
            "communication": state.get("communication_status"), "visual": state.get("visual_status"),
            "simulated": state.get("status"),
            "severity": state.get("severity"), "fault": ", ".join(faults) if faults else ("None" if state else None),
            "flicker": "FLICKERING" in faults,
        })
    return items


def show_metrics(values=None, live=False):
    telemetry(key="traffic_metrics", data={"kind": "metrics", "items": metric_items(values), "live": live})


def show_lamps(states=None, live=False, *, key="streetlight_cards", events=(), fps=None, table=False):
    telemetry(key=key, data={
        "kind": "status" if table else "lamps", "items": lamp_items(states), "live": live,
        "events": review_events(events, fps),
    })


def update_live_feed(slot, values):
    # Streamlit mounts each component once per run. The hidden element carries callback updates.
    payload = escape(json.dumps({"metrics": metric_items(values), "lamps": lamp_items(values["lights"])}))
    slot.html(f'<span hidden class="ss-telemetry-feed" data-values="{payload}"></span>')


def report_metrics(rows):
    items = "".join(
        f"<dl><dt>{escape(label)}</dt><dd>{escape(str(value))}</dd></dl>" for label, value in rows
    )
    st.html(f'<div class="ss-report">{items}</div>')


def review_events(records, fps):
    return [
        {
            "light": event["light_id"], "kind": event["event_type"],
            "name": event.get("previous_status") if event["event_type"] == "RECOVERY" else event["status"],
            "time": event["frame_number"] / fps if fps else event["time_seconds"],
        }
        for event in records if event["event_type"] in ("FAULT", "FAULT_TRANSITION", "RECOVERY")
    ]


def event_links(records, fps):
    if not records:
        st.caption("No fault or recovery events to review.")
        return
    links = []
    for event in review_events(records, fps):
        action = "Watch recovery" if event["kind"] == "RECOVERY" else "Watch fault"
        light = escape(event["light"], quote=True)
        name = escape(str(event["name"]).title(), quote=True)
        seconds = event["time"]
        links.append(
            f'<button type="button" data-seek="{seconds:.9f}" data-lamp="{light}" '
            f'aria-label="{action}: {light} {name} at {seconds:.2f} seconds">'
            f'{action} · {light} · {name} <time>{seconds:.2f} s</time></button>'
        )
    if links:
        st.html('<div class="ss-events">' + "".join(links) + "</div>")
    else:
        st.caption("No fault or recovery events to review.")


def event_timeline(records, fps, duration):
    events = review_events(records, fps)
    if not events or duration <= 0:
        return
    lanes = []
    for light in LIGHT_IDS:
        markers = []
        for event in events:
            if event["light"] != light:
                continue
            kind = "recovery" if event["kind"] == "RECOVERY" else "fault"
            time = event["time"]
            name = escape(str(event["name"]).title(), quote=True)
            position = min(100, max(0, time / duration * 100))
            label = f"Watch {kind}: {light} {name} at {time:.2f} seconds"
            markers.append(
                f'<button type="button" data-lamp="{light}" data-seek="{time:.9f}" '
                f'data-kind="{kind}" style="--event-position:{position:.4f}%" '
                f'aria-label="{label}" title="{label}"></button>'
            )
        if markers:
            lanes.append(
                f'<div class="ss-event-lane"><span>{light}</span>'
                f'<div class="ss-event-track">{"".join(markers)}</div></div>'
            )
    st.html(
        '<div class="ss-event-timeline" role="group" aria-label="Video event timeline">'
        '<strong>Watch video events</strong><small>Faults and recoveries</small>'
        f'{"".join(lanes)}<div class="ss-event-axis"><span>0 s</span><span>{duration:.2f} s</span></div></div>'
    )


def themed_table(rows, label):
    if not rows:
        return
    columns = rows[0].keys()
    header_cells = "".join(f'<th scope="col">{escape(column)}</th>' for column in columns)
    body = "".join(
        "<tr>" + "".join(f"<td>{escape(str(row[column])) if row[column] is not None else '—'}</td>"
                         for column in columns) + "</tr>"
        for row in rows
    )
    st.html(
        f'<div class="ss-table" role="region" aria-label="{escape(label, quote=True)}" tabindex="0">'
        f'<table><thead><tr>{header_cells}</tr></thead><tbody>{body}</tbody></table></div>'
    )


def fault_report(result, can_watch, fps):
    summary = result["pipeline_summary"]["fault_summary"]
    counts = summary["fault_counts"]
    report_metrics(
        [(name.title(), counts.get(name, 0)) for name in FAULT_TYPES]
    )
    heartbeat = result["pipeline_summary"]["heartbeat_statistics"]
    report_metrics([
        ("Transmitted heartbeats", heartbeat["total_sent"]),
        ("Missed heartbeats", heartbeat["total_missed"]),
    ])
    with st.expander("Per-streetlight heartbeats"):
        themed_table([
            {"Streetlight": light, "Transmitted": heartbeat["sent_heartbeats"].get(light, 0),
             "Missed": heartbeat["missed_heartbeats"].get(light, 0)}
            for light in LIGHT_IDS
        ], "Per-streetlight heartbeats")
    st.markdown("#### Fault and recovery history")
    records = result["fault_records"]
    if not records:
        st.info("No confirmed fault events were recorded for this run.")
        return
    filters = ["All streetlights", *LIGHT_IDS]
    selection = st.selectbox("Filter by streetlight", filters, key="fault_light_filter")
    fields = (
        ("Time (s)", "time_seconds"), ("Streetlight", "light_id"), ("Event", "event_type"),
        ("Status", "status"), ("Previous status", "previous_status"), ("Category", "category"),
        ("Frame", "frame_number"), ("Event ID", "event_id"), ("Source", "source"),
    )
    filtered = [event for event in records if selection == filters[0] or event.get("light_id") == selection]
    rows = [{label: event.get(key) for label, key in fields} for event in filtered]
    if rows:
        themed_table(rows, "Fault and recovery history")
        if can_watch:
            event_links(filtered, fps)
    else:
        st.info("No fault or recovery events for this streetlight.")


def energy_report(result, traffic_csv, records, fps):
    energy = result["energy_summary"]
    total = energy["total"]
    st.caption("Simulated controlled output · Six 100 W lamps at full-power baseline")
    report_metrics([
        ("Simulated energy", f"{total['total_energy_kwh']:.8f} kWh"),
        ("Full-power baseline", f"{total['baseline_energy_kwh']:.8f} kWh"),
        ("Potential automation savings", f"{total['automation_savings_percentage']:.2f}%"),
        ("Automation energy reduction", f"{total['total_automation_saved_kwh']:.8f} kWh"),
        ("Fault-related reduction", f"{total['total_fault_reduction_kwh']:.8f} kWh"),
    ])
    counts = result["pipeline_summary"]["fault_summary"]["fault_counts"]
    if result["is_day"] and counts.get("DAYTIME LIGHT ON", 0):
        st.warning("Observed lamps were ON despite a 0% command. Physical electricity consumption and realized savings are unknown.")
    trends = pd.read_csv(BytesIO(traffic_csv))
    if not trends.empty:
        show_trends(trends, records)
        if records:
            event_timeline(records, fps, result["processed_frames"] / fps)
            with st.expander("Video event list"):
                event_links(records, fps)
    with st.expander("Per-streetlight energy"):
        fields = (
            ("Simulated consumption (kWh)", "energy_consumed_kwh"), ("Baseline (kWh)", "baseline_energy_kwh"),
            ("Automation savings (kWh)", "automation_saved_kwh"), ("Fault reduction (kWh)", "fault_reduction_kwh"),
        )
        themed_table([
            {"Streetlight": light_id, **{label: energy.get(light_id, {}).get(key) for label, key in fields}}
            for light_id in LIGHT_IDS
        ], "Per-streetlight energy")


def show_trends(trends, records):
    brightness = trends[["Time Seconds", "Target Brightness", "Streetlight Brightness"]].rename(
        columns={"Target Brightness": "Target", "Streetlight Brightness": "Simulated"}
    ).melt("Time Seconds", var_name="Series", value_name="Brightness")
    st.markdown("#### Brightness and traffic over time")
    chart = alt.Chart(brightness).mark_line(strokeWidth=2).encode(
        x=alt.X("Time Seconds:Q", title="Video time (s)"),
        y=alt.Y("Brightness:Q", title="Brightness (%)", scale=alt.Scale(domain=[0, 100])),
        color=alt.Color("Series:N", scale=alt.Scale(domain=["Simulated", "Target"], range=["#50d6c4", "#b3bbff"]),
                        legend=alt.Legend(title=None, orient="top")),
        strokeDash=alt.StrokeDash("Series:N", scale=alt.Scale(domain=["Simulated", "Target"], range=[[1, 0], [6, 3]]), legend=None),
        tooltip=[alt.Tooltip("Time Seconds:Q", title="Time (s)", format=".2f"), "Series:N", alt.Tooltip("Brightness:Q", format=".1f")],
    ).properties(height=190)
    if records:
        events = pd.DataFrame(records)
        marks = alt.Chart(events).mark_rule(strokeDash=[4, 3], opacity=.7).encode(
            x=alt.X("time_seconds:Q", title="Video time (s)"),
            color=alt.Color("event_type:N", scale=alt.Scale(domain=["FAULT", "RECOVERY"],
                            range=["#bc802a", "#7c993c"]), legend=None),
            tooltip=["light_id:N", "event_type:N", "status:N", "time_seconds:Q"],
        )
        chart = alt.layer(chart, marks).resolve_scale(color="independent")
    st.altair_chart(chart_style(chart.interactive()), theme=None, width="stretch")
    traffic = alt.Chart(trends[["Time Seconds", "Traffic Density", "Vehicle Count", "Pedestrian Count"]]).mark_line(
        interpolate="step-after", color="#50d6c4"
    ).encode(
        x=alt.X("Time Seconds:Q", title="Video time (s)"),
        y=alt.Y("Traffic Density:O", title="Traffic density", sort=["Empty", "Low", "Medium", "High"]),
        tooltip=[alt.Tooltip("Time Seconds:Q", title="Time (s)", format=".2f"), "Traffic Density:O", "Vehicle Count:Q", "Pedestrian Count:Q"],
    ).properties(height=118).interactive()
    st.altair_chart(chart_style(traffic), theme=None, width="stretch")
    with st.expander("View trend data"):
        st.dataframe(trends[["Time Seconds", "Traffic Density", "Vehicle Count", "Pedestrian Count",
                             "Target Brightness", "Streetlight Brightness"]], width="stretch", hide_index=True)


def chart_style(chart):
    return (
        chart.properties(background="transparent")
        .configure(font="system-ui")
        .configure_axis(labelColor="#828894", titleColor="#828894", gridColor="#828894", gridOpacity=.25)
        .configure_legend(labelColor="#828894", titleColor="#828894")
        .configure_view(strokeOpacity=0)
    )


def downloads(completed):
    for label, description, key, path, media in (
        ("Download processed video", "Annotated traffic footage with lamp states and fault indicators.",
         "video_bytes", "processed_traffic.mp4", "video/mp4"),
        ("Download traffic report", "Frame-by-frame vehicle counts, traffic density, and lighting commands.",
         "traffic_csv", "traffic_results.csv", "text/csv"),
        ("Download streetlight report", "Per-lamp brightness, communication state, faults, and simulated energy.",
         "streetlight_csv", "streetlight_results.csv", "text/csv"),
    ):
        with st.container(border=True):
            st.caption(description)
            st.download_button(label, completed[key], file_name=path, mime=media, width="stretch", on_click="ignore")
