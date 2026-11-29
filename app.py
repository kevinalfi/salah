import streamlit as st
import streamlit.components.v1 as components
import json
import pickle
import re
import numpy as np
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.sequence import pad_sequences

# GANTI angka ini sesuai output MAX_LEN dari notebook kamu!
MAX_LEN = 48

st.set_page_config(
    page_title="SIPAKAR-BNPB | Sistem Prioritas Penanganan Karhutla",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Styling agar menyatu dengan tema gelap SIPAKAR-BNPB
st.markdown("""
    <style>
        .stApp {
            background-color: #f1f5f9;
        }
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
        .ai-panel-wrapper {
            max-width: 1440px;
            margin: 0 auto;
            padding: 1rem;
        }
    </style>
""", unsafe_allow_html=True)

# 1. Load Model LSTM, GRU, Tokenizer, dan LabelEncoder
@st.cache_resource
def load_ml_artifacts():
    lstm = load_model("model_lstm.keras")
    gru = load_model("model_gru.keras")
    with open("tokenizer.pkl", "rb") as f:
        tok = pickle.load(f)
    with open("label_encoder.pkl", "rb") as f:
        le = pickle.load(f)
    return lstm, gru, tok, le

model_lstm, model_gru, tokenizer, label_encoder = load_ml_artifacts()

def clean_text(text):
    text = str(text).lower()
    text = re.sub(r'http\S+|www\S+|https\S+', '', text)
    text = re.sub(r'@\w+|#\w+', '', text)
    text = re.sub(r'[^a-zA-Z\s]', '', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def predict_risk(text, model):
    bersih = clean_text(text)
    seq = tokenizer.texts_to_sequences([bersih])
    padded = pad_sequences(seq, maxlen=MAX_LEN, padding="post", truncating="post")
    prob = model.predict(padded, verbose=0)
    idx = np.argmax(prob, axis=1)
    label = label_encoder.inverse_transform(idx)[0]
    conf = float(np.max(prob)) * 100
    return label, conf

# 2. Panel Klasifikasi Laporan Teks (AI Deep Learning) di bagian atas/bawah
with st.container():
    st.markdown('<div class="ai-panel-wrapper">', unsafe_allow_html=True)
    with st.expander("🤖 KLASIFIKASI LAPORAN MASYARAKAT / MEDSOS REAL-TIME (MODEL LSTM & GRU)", expanded=True):
        c_input, c_model, c_btn = st.columns([5, 2, 1.5])
        with c_input:
            teks_laporan = st.text_input(
                "Teks Laporan / Postingan X / Threads:",
                placeholder="Contoh: Kebakaran lahan gambut di Ogan Ilir makin parah, asap pekat masuk ke pemukiman warga...",
                label_visibility="collapsed"
            )
        with c_model:
            pilih_model = st.selectbox(
                "Arsitektur Model:",
                ["Bandingkan LSTM & GRU", "Model LSTM", "Model GRU"],
                label_visibility="collapsed"
            )
        with c_btn:
            tombol_prediksi = st.button("Analisis Risiko", type="primary", use_container_width=True)

        if tombol_prediksi:
            if teks_laporan.strip():
                if pilih_model == "Bandingkan LSTM & GRU":
                    col1, col2 = st.columns(2)
                    lbl_lstm, conf_lstm = predict_risk(teks_laporan, model_lstm)
                    lbl_gru, conf_gru = predict_risk(teks_laporan, model_gru)
                    col1.info(f"**Prediksi LSTM:** Tingkat Risiko **{lbl_lstm.upper()}** (Confidence: `{conf_lstm:.2f}%`)")
                    col2.success(f"**Prediksi GRU:** Tingkat Risiko **{lbl_gru.upper()}** (Confidence: `{conf_gru:.2f}%`)")
                elif pilih_model == "Model LSTM":
                    lbl, conf = predict_risk(teks_laporan, model_lstm)
                    st.info(f"**Prediksi LSTM:** Tingkat Risiko **{lbl.upper()}** (Confidence: `{conf:.2f}%`)")
                else:
                    lbl, conf = predict_risk(teks_laporan, model_gru)
                    st.success(f"**Prediksi GRU:** Tingkat Risiko **{lbl.upper()}** (Confidence: `{conf:.2f}%`)")
            else:
                st.warning("Masukkan teks laporan terlebih dahulu sebelum menganalisis.")
    st.markdown('</div>', unsafe_allow_html=True)

# 3. Render Dashboard Peta & Prioritas SIPAKAR-BNPB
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
