import streamlit as st
import streamlit.components.v1 as components
import json

st.set_page_config(
    page_title="SIPAKAR-BNPB | Sistem Prioritas Penanganan Karhutla",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
    <style>
        .block-container {
            padding: 0rem !important;
            max-width: 100% !important;
        }
        header[data-testid="stHeader"] {
            display: none !important;
        }
        iframe {
            display: block;
        }
    </style>
""", unsafe_allow_html=True)

with open("index.html", "r", encoding="utf-8") as f:
    html_code = f.read()

with open("style.css", "r", encoding="utf-8") as f:
    css_code = f.read()

with open("data.js", "r", encoding="utf-8") as f:
    js_code = f.read()

with open("app.json", "r", encoding="utf-8") as f:
    json_data = json.load(f)

json_string = json.dumps(json_data)
js_code = js_code.replace(
    "const res = await fetch(SUMBER_DATA);\n    state.semuaData = await res.json();",
    f"state.semuaData = {json_string};"
)

html_code = html_code.replace(
    '<link rel="stylesheet" href="css/style.css" />',
    f"<style>{css_code}</style>"
)
html_code = html_code.replace(
    '<script src="js/app.js"></script>',
    f"<script>{js_code}</script>"
)

components.html(html_code, height=950, scrolling=True)
