"""
Aplikasi UAS: Optimasi Penjadwalan Kuliah dengan Algoritma Genetika.

Jalankan dari folder utama repositori:
    streamlit run app/streamlit_app.py

Fitur: unggah data (JSON) atau pakai data default, atur parameter AG,
jalankan optimasi, lihat grafik konvergensi, jadwal, dan unduh CSV.
"""

import csv
import io
import json
import os
import sys

import pandas as pd
import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from uas_ga import Konfig, Penjadwalan, jadwal_ke_baris, jalankan_ga, muat_dataset  # noqa: E402

DATA_DEFAULT = os.path.join(ROOT, "data", "dataset_uas.json")

st.set_page_config(page_title="Penjadwalan Kuliah - Algoritma Genetika", layout="wide")
st.title("Optimasi Penjadwalan Kuliah dengan Algoritma Genetika")
st.caption("Tahap 2 (UAS): kendala keras dan lunak, operator AG yang diperbaiki, dan ekspor jadwal.")

# ---------------- Sidebar: data dan parameter ----------------
st.sidebar.header("1. Data")
unggahan = st.sidebar.file_uploader("Unggah dataset (JSON)", type=["json"],
                                    help="Gunakan format yang sama dengan data/dataset_uas.json")
if unggahan is not None:
    try:
        data = json.load(unggahan)
        sumber = "data unggahan"
    except json.JSONDecodeError:
        st.sidebar.error("File bukan JSON yang valid.")
        st.stop()
else:
    data = muat_dataset(DATA_DEFAULT)
    sumber = "data default (60 MK, 20 dosen, 10 ruang)"

st.sidebar.write(f"Sumber: **{sumber}**")
st.sidebar.write(f"Mata kuliah: {len(data['mk'])} · Dosen: {len(data['dosen'])} · Ruang: {len(data['ruang'])}")

st.sidebar.header("2. Parameter AG")
pop = st.sidebar.select_slider("Ukuran populasi", options=[50, 100, 200], value=100)
gen = st.sidebar.slider("Jumlah generasi", 50, 500, 300, step=50)
pc = st.sidebar.select_slider("Probabilitas crossover", options=[0.6, 0.8, 0.9], value=0.8)
pm = st.sidebar.select_slider("Probabilitas mutasi", options=[0.002, 0.005, 0.01, 0.02, 0.05, 0.1], value=0.01)
seleksi = st.sidebar.radio("Seleksi", ["turnamen", "roulette"], horizontal=True)
crossover = st.sidebar.radio("Crossover", ["uniform", "satu_titik"], horizontal=True)
st.sidebar.header("3. Perbaikan operator")
mut_adaptif = st.sidebar.checkbox("Mutasi adaptif", value=True)
repair = st.sidebar.checkbox("Repair operator", value=True)
imigran = st.sidebar.checkbox("Random immigrants", value=True)
seed = st.sidebar.number_input("Seed acak", min_value=0, value=1, step=1)

cfg = Konfig(pop_size=pop, max_gen=gen, p_cross=pc, p_mut=pm, seleksi=seleksi,
             crossover=crossover, mutasi_adaptif=mut_adaptif, repair=repair, imigran=imigran)

# ---------------- Eksekusi ----------------
if st.button("Jalankan optimasi", type="primary"):
    try:
        prob = Penjadwalan(data)
    except (KeyError, TypeError) as e:
        st.error(f"Struktur data tidak sesuai format: {e}")
        st.stop()

    with st.spinner("Algoritma Genetika berjalan..."):
        hasil = jalankan_ga(prob, cfg, int(seed))
    st.session_state["hasil"] = hasil
    st.session_state["prob_mk"] = prob.mk
    st.session_state["prob"] = prob

if "hasil" in st.session_state:
    hasil = st.session_state["hasil"]
    prob = st.session_state["prob"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Fitness terbaik", f"{hasil['fitness']:.4f}")
    c2.metric("Pelanggaran keras", hasil["pelanggaran_keras"])
    c3.metric("Pelanggaran lunak", hasil["pelanggaran_lunak"])
    c4.metric("Generasi jadwal valid pertama", hasil["gen_valid"] if hasil["gen_valid"] is not None else "-")

    if hasil["pelanggaran_keras"] == 0:
        st.success("Jadwal valid: tidak ada bentrok dan kapasitas ruang terpenuhi.")
    else:
        st.error("Jadwal belum valid. Coba tambah generasi atau aktifkan repair operator.")

    st.subheader("Grafik konvergensi")
    grafik = pd.DataFrame({"Fitness terbaik": hasil["riwayat_terbaik"],
                           "Fitness rata-rata": hasil["riwayat_rata2"]})
    st.line_chart(grafik)

    st.subheader("Jadwal kuliah")
    baris = jadwal_ke_baris(prob, hasil["best_kromosom"])
    df = pd.DataFrame([{
        "No": i, "Kode": b["kode"], "Mata Kuliah": b["mata_kuliah"], "Kelas": b["kelas"],
        "Dosen": b["dosen"], "Hari": b["hari"], "Jam": b["jam"], "Ruang": b["ruang"],
    } for i, b in enumerate(baris, start=1)])
    st.dataframe(df, width="stretch", hide_index=True)

    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(df.columns.tolist())
    w.writerows(df.values.tolist())
    st.download_button("Unduh jadwal (CSV)", buf.getvalue().encode("utf-8"),
                       file_name="jadwal_uas_terbaik.csv", mime="text/csv")
