"""Streamlit entry point for Numerical Methods Lab App V1.0."""

from pathlib import Path

import streamlit as st

from numerical_lab import APP_VERSION

from lab_content import overview_page, settings_page, theory_page
from lab_gradient import gradient_page
from lab_state import PAGES, from_labels, init_state, text
from lab_workspace import analysis_page, experiments_page, root_page

st.set_page_config(
    page_title="Numerical Methods Lab",
    page_icon=":material/functions:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

init_state()
if "lab_entry_initialized" not in st.session_state:
    if st.query_params.get("lab") == "gradient":
        st.session_state.lab_page = "gradient"
    st.session_state.lab_entry_initialized = True
HERE = Path(__file__).resolve().parent
st.html(HERE / "lab.css")
brand, language_box = st.columns([5, 1], vertical_alignment="center")
with brand:
    st.html(
        '<div class="lab-wordmark"><span class="lab-symbol" aria-hidden="true">∿</span>'
        f'Numerical Methods Lab <span class="lab-version">App V{APP_VERSION}</span></div>'
    )
with language_box:
    language = st.selectbox(
        "Language / 语言",
        ("en", "zh"),
        format_func=lambda value: text(value, "English", "简体中文"),
        key="lab_language",
        label_visibility="collapsed",
    )
page = st.segmented_control(
    text(language, "Workspace navigation", "工作区导航"),
    tuple(PAGES),
    required=True,
    label_visibility="collapsed",
    format_func=lambda value: from_labels(language, PAGES, value),
    key="lab_page",
)
st.html('<hr class="lab-rule">')
dark = st.context.theme.type == "dark"
if dark:
    st.html("""<style>
        button[data-testid^="stBaseButton-primary"] { color: #122724; }
    </style>""")
handlers = {
    "overview": overview_page,
    "solve": root_page,
    "gradient": gradient_page,
    "analysis": analysis_page,
    "experiments": experiments_page,
    "theory": theory_page,
    "settings": settings_page,
}
handlers[page or "overview"](language, dark)
