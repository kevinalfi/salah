import streamlit as st
import streamlit.components.v1 as components
import json
import pickle
import re
import random
import numpy as np
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.sequence import pad_sequences

# SESUAIKAN angka ini dengan nilai max_len dari notebook kamu!
MAX_LEN = 100

st.set_page_config(
    page_title="SIPAKAR-BNPB | Sistem Prioritas Penanganan Karhutla",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
    <style>
        .stApp { background-color: #0f172a; }
        .block-container { padding: 0rem !important; max-width: 100% !important; }
        header[data-testid="stHeader"] { display: none !important; }
        iframe { display: block; }
        .ai-box {
            max-width: 1440px;
            margin: 0 auto;
            padding: 12px 16px 4px 16px;
            background-color: #0f172a;
            color: #f8fafc;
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

# Load dataset awal dari app.json ke session_state agar dinamis & bisa ditambah laporan baru
if "hotspots_data" not in st.session_state:
    with open("app.json", "r", encoding="utf-8") as f:
        st.session_state.hotspots_data = json.load(f)

if "last_prediction" not in st.session_state:
    st.session_state.last_prediction = None

# 2. Fungsi Preprocessing & Inferensi Model
def clean_text(text):
    text = str(text).lower()
    text = re.sub(r'http\S+|www\S+|https\S+', '', text)
    text = re.sub(r'@\w+|#\w+', '', text)
    text = re.sub(r'[^a-zA-Z\s]', '', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def predict_with_model(text, model):
    bersih = clean_text(text)
    seq = tokenizer.texts_to_sequences([bersih])
    padded = pad_sequences(seq, maxlen=MAX_LEN, padding="post", truncating="post")
    prob = model.predict(padded, verbose=0)
    idx = np.argmax(prob, axis=1)
    label = label_encoder.inverse_transform(idx)[0]
    conf = float(np.max(prob)) * 100
    return label, conf

# Koordinat referensi tiap provinsi untuk plotting otomatis di Peta SVG Indonesia
PROVINSI_KOORDINAT = {
    "Riau": {"wilayah": "Sumatera", "lat": 0.50, "lng": 101.45, "kab": "Kab. Pelalawan"},
    "Jambi": {"wilayah": "Sumatera", "lat": -1.61, "lng": 103.61, "kab": "Kab. Muaro Jambi"},
    "Sumatera Selatan": {"wilayah": "Sumatera", "lat": -3.31, "lng": 104.91, "kab": "Kab. Ogan Komering Ilir"},
    "Kalimantan Barat": {"wilayah": "Kalimantan", "lat": -0.02, "lng": 109.34, "kab": "Kab. Kubu Raya"},
    "Kalimantan Tengah": {"wilayah": "Kalimantan", "lat": -2.21, "lng": 113.92, "kab": "Kab. Pulang Pisau"},
    "Kalimantan Selatan": {"wilayah": "Kalimantan", "lat": -3.31, "lng": 114.59, "kab": "Kab. Banjar"},
    "Kalimantan Timur": {"wilayah": "Kalimantan", "lat": -0.50, "lng": 117.15, "kab": "Kab. Kutai Kartanegara"},
    "Nusa Tenggara Timur": {"wilayah": "Jawa-Nusra", "lat": -8.65, "lng": 121.07, "kab": "Kab. Ende"},
    "Sulawesi Tengah": {"wilayah": "Sulawesi-Maluku", "lat": -1.43, "lng": 121.44, "kab": "Kab. Morowali"},
    "Papua Selatan": {"wilayah": "Papua", "lat": -7.76, "lng": 139.60, "kab": "Kab. Merauke"},
}

# 3. UI Input Laporan Real-Time (Terintegrasi dengan Model LSTM & GRU)
st.markdown('<div class="ai-box">', unsafe_allow_html=True)
with st.expander("🔥 INPUT LAPORAN MEDIA SOSIAL / MASYARAKAT (KLASIFIKASI AI LSTM & GRU + PLOT PETA)", expanded=True):
    col1, col2, col3, col4 = st.columns([4, 1.5, 1.3, 1.4])
    with col1:
        teks_laporan = st.text_input(
            "Teks Laporan / Postingan X / Threads",
            placeholder="Contoh: Asap tebal dari kebakaran lahan gambut dekat pemukiman warga, api cepat membesar...",
        )
    with col2:
        provinsi_pilih = st.selectbox("Provinsi Kejadian", list(PROVINSI_KOORDINAT.keys()))
    with col3:
        lahan_pilih = st.selectbox("Jenis Lahan", ["Gambut", "Mineral"])
    with col4:
        model_pilih = st.selectbox("Model AI", ["GRU (Utama)", "LSTM (Utama)", "Bandingkan Keduanya"])

    btn_col1, btn_col2, _ = st.columns([1.8, 2.2, 4])
    with btn_col1:
        jalankan = st.button("🚀 Analisis & Masukkan ke Peta", type="primary", use_container_width=True)
    with btn_col2:
        if st.button("🔄 Reset Data Peta ke Default", use_container_width=True):
            with open("app.json", "r", encoding="utf-8") as f:
                st.session_state.hotspots_data = json.load(f)
            st.session_state.last_prediction = None
            st.rerun()

    if jalankan:
        if not teks_laporan.strip():
            st.warning("⚠️ Masukkan teks laporan terlebih dahulu!")
        else:
            lbl_lstm, conf_lstm = predict_with_model(teks_laporan, model_lstm)
            lbl_gru, conf_gru = predict_with_model(teks_laporan, model_gru)

            # Tentukan hasil utama berdasarkan pilihan model
            if "LSTM" in model_pilih:
                hasil_utama, conf_utama, nama_model = lbl_lstm, conf_lstm, "LSTM"
            else:
                hasil_utama, conf_utama, nama_model = lbl_gru, conf_gru, "GRU"

            # Konversi tingkat risiko AI (Tinggi/Sedang/Rendah) menjadi parameter fisik titik panas
            risiko_upper = str(hasil_utama).upper()
            if "TINGGI" in risiko_upper:
                frp_val = round(random.uniform(75.0, 98.0), 1)
                luas_val = round(random.uniform(45.0, 120.0), 1)
                jarak_val = round(random.uniform(0.8, 2.5), 1)
                angin_val = round(random.uniform(20.0, 29.0), 1)
            elif "SEDANG" in risiko_upper:
                frp_val = round(random.uniform(45.0, 70.0), 1)
                luas_val = round(random.uniform(15.0, 40.0), 1)
                jarak_val = round(random.uniform(3.0, 5.5), 1)
                angin_val = round(random.uniform(12.0, 19.0), 1)
            else:
                frp_val = round(random.uniform(15.0, 35.0), 1)
                luas_val = round(random.uniform(2.0, 12.0), 1)
                jarak_val = round(random.uniform(5.8, 7.8), 1)
                angin_val = round(random.uniform(5.0, 11.0), 1)

            info_prov = PROVINSI_KOORDINAT[provinsi_pilih]
            new_id = f"AI-{random.randint(100, 999)}"
            new_hotspot = {
                "id": new_id,
                "kecamatan": f"Laporan AI ({nama_model}: {hasil_utama})",
                "kabupaten": info_prov["kab"],
                "provinsi": provinsi_pilih,
                "wilayah": info_prov["wilayah"],
                "lat": info_prov["lat"] + random.uniform(-0.35, 0.35),
                "lng": info_prov["lng"] + random.uniform(-0.35, 0.35),
                "jenisLahan": lahan_pilih,
                "kedalamanGambut": round(random.uniform(1.5, 3.8), 1) if lahan_pilih == "Gambut" else 0,
                "luasEstimasi": luas_val,
                "frp": frp_val,
                "jarakPermukiman": jarak_val,
                "kecepatanAngin": angin_val,
                "confidence": round(conf_utama, 1),
                "status": "Belum Ditangani"
            }

            # Masukkan laporan baru ke urutan paling atas dataset dashboard
            st.session_state.hotspots_data.insert(0, new_hotspot)
            st.session_state.last_prediction = {
                "teks": teks_laporan,
                "lbl_lstm": lbl_lstm,
                "conf_lstm": conf_lstm,
                "lbl_gru": lbl_gru,
                "conf_gru": conf_gru,
                "id": new_id,
                "provinsi": provinsi_pilih
            }

    if st.session_state.last_prediction:
        res = st.session_state.last_prediction
        c1, c2 = st.columns(2)
        c1.info(f"🧠 **Model LSTM:** Risiko **{res['lbl_lstm'].upper()}** (Confidence: `{res['conf_lstm']:.2f}%`)")
        c2.success(f"⚡ **Model GRU:** Risiko **{res['lbl_gru'].upper()}** (Confidence: `{res['conf_gru']:.2f}%`)")
        st.caption(f"✅ Titik **{res['id']}** di **{res['provinsi']}** berhasil ditambahkan ke Antrean Prioritas & Peta Indonesia di bawah!")

st.markdown('</div>', unsafe_allow_html=True)

# 4. Inject Data Dinamis ke Dashboard HTML/JS
with open("index.html", "r", encoding="utf-8") as f:
    html_code = f.read()
with open("style.css", "r", encoding="utf-8") as f:
    css_code = f.read()
with open("data.js", "r", encoding="utf-8") as f:
    js_code = f.read()

json_string = json.dumps(st.session_state.hotspots_data)
js_code = js_code.replace(
    "const res = await fetch(SUMBER_DATA);\n    state.semuaData = await res.json();",
    f"state.semuaData = {json_string};"
)

html_code = html_code.replace('<link rel="stylesheet" href="css/style.css" />', f"<style>{css_code}</style>")
html_code = html_code.replace('<script src="js/app.js"></script>', f"<script>{js_code}</script>")

components.html(html_code, height=960, scrolling=True)
