"""Isolated Streamlit visual prototype. Does not import the analysis pipeline."""

from base64 import b64encode
import json
from pathlib import Path

import streamlit as st


ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="Streetlight · design preview", layout="wide", initial_sidebar_state="collapsed")
st.html(ROOT / "shell.css")


@st.cache_data(show_spinner=False)
def load_recordings():
    recordings = json.loads((ROOT / "assets/recordings.json").read_text(encoding="utf-8"))
    for name, recording in recordings.items():
        image = b64encode((ROOT / "assets" / f"{name}.jpg").read_bytes()).decode("ascii")
        recording["image"] = f"data:image/jpeg;base64,{image}"
        if recording.get("events"):
            video = b64encode((ROOT / "assets" / f"{name}.mp4").read_bytes()).decode("ascii")
            recording["video"] = f"data:video/mp4;base64,{video}"
    return recordings


mount = st.components.v2.component(
    "premium_streetlight_preview",
    js=(ROOT / "prototype.js").read_text(encoding="utf-8"),
)
mount(
    key="premium_streetlight_preview",
    data={
        "styles": (ROOT / "prototype.css").read_text(encoding="utf-8"),
        "recordings": load_recordings(),
        "review_startup": st.query_params.get("view") == "startup",
    },
)
