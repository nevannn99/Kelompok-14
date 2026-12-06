# Optimasi Penjadwalan Kuliah dengan Algoritma Genetika (Kelompok 14)

Proyek Algoritma Genetika (AG) untuk penjadwalan kuliah otomatis. Operator AG ditulis sendiri tanpa library AG siap pakai (DEAP, PyGAD).

- **Tahap 1 (UTS):** AG dasar untuk data skala kecil (`src/genetic_algoritma.py`).
- **Tahap 2 (UAS):** AG yang dikembangkan untuk data Teknik Informatika UPR: 2 kelas (A dan B), masing-masing 30 mata kuliah semester 1–4 dari Kurikulum OBE 2025, 20 dosen, dan 10 ruang. Mencakup kendala lunak, operator yang diperbaiki, eksperimen terkontrol, pembandingan dengan metode lain, dan aplikasi Streamlit.

## Struktur

```
Kelompok-14/
├── src/
│   ├── genetic_algoritma.py   # Tahap 1 (UTS)
│   └── uas_ga.py              # Tahap 2 (UAS): data, fitness, operator AG, pembanding
├── data/
│   └── dataset_uas.json       # Dataset UAS (dibuat dengan buat_dataset, seed 2026)
├── experiments/
│   ├── eksperimen.py          # Penyetelan parameter, ablasi, dan pembandingan (resumable)
│   ├── analisis.py            # Ringkasan statistik, uji Wilcoxon, grafik, ekspor jadwal
│   └── hasil/                 # Hasil CSV, ringkasan.md, grafik, jadwal terbaik
├── app/
│   └── streamlit_app.py       # Aplikasi unggah data, atur parameter, jalankan AG, unduh jadwal
├── docs/
│   └── laporan_uas_draft.md   # Draf laporan UAS
├── requirements.txt
└── README.md
```

## Instalasi

```bash
pip install -r requirements.txt
```

## Cara Menjalankan

**1. Menjalankan AG untuk UAS dari Python:**

```python
import sys, json
sys.path.insert(0, "src")
from uas_ga import Penjadwalan, Konfig, jalankan_ga

prob = Penjadwalan(json.load(open("data/dataset_uas.json")))
r = jalankan_ga(prob, Konfig(p_mut=0.005), seed=1)
print(r["fitness"], r["pelanggaran_keras"], r["pelanggaran_lunak"])
```

**2. Eksperimen** (dapat dihentikan dan dilanjutkan; hasil ditulis ke `experiments/hasil/`):

```bash
python experiments/eksperimen.py tuning --runs 10
python experiments/eksperimen.py ablasi --runs 10
python experiments/eksperimen.py banding --runs 30   # seed uji 101-130
```

**3. Analisis dan grafik:**

```bash
python experiments/analisis.py
```

**4. Aplikasi Streamlit:**

```bash
streamlit run app/streamlit_app.py
```

## Model Masalah

- **Entitas:** 60 sesi kuliah (30 mata kuliah × 2 kelas), 20 dosen (masing-masing 3 sesi), 10 ruang, 30 slot waktu (5 hari × 6 jam).
- **Kromosom:** list panjang 60, satu gen per sesi kuliah, berisi pasangan `(slot, ruang)`.
- **Kendala keras** (bobot 100 per pelanggaran): bentrok dosen, bentrok ruang, bentrok kelas (mahasiswa satu kelas), dan kapasitas ruang kurang.
- **Kendala lunak** (bobot 1 per pelanggaran): dosen mengajar di luar preferensi waktunya (15 dari 30 slot); ada jeda kosong antara kuliah satu kelas dalam satu hari.
- **Fitness:** `1 / (1 + 100 × pelanggaran_keras + 1 × pelanggaran_lunak)`.

## Operator AG

- **Seleksi:** turnamen (k=3) dan roulette wheel.
- **Crossover:** uniform dan satu titik.
- **Mutasi:** acak per gen.
- **Elitisme:** 2 individu terbaik.
- **Perbaikan (tiga, semuanya diuji ablasi):**
  1. *Mutasi adaptif:* laju mutasi naik ketika tidak ada perbaikan selama beberapa generasi (maksimum 0,3).
  2. *Repair operator:* gen yang bentrok dipindahkan ke slot/ruang acak yang tidak menimbulkan bentrok baru.
  3. *Random immigrants:* 20% individu diganti acak saat populasi stagnan.

## Hasil Ringkas

Hasil lengkap ada di `experiments/hasil/ringkasan.md`. Pembandingan memakai seed uji 101–130, terpisah dari seed penyetelan 1–10. Konfigurasi AG (p_mut = 0,005) dipilih dari penyetelan.

| Metode | Jadwal tanpa bentrok keras | Pelanggaran lunak (rata-rata ± SD) | Waktu rata-rata |
|---|---|---|---|
| AG (p_mut = 0,005) | 30/30 | 0,27 ± 0,45 | 5,2 detik |
| Hill Climbing (budget evaluasi sama) | 30/30 | 11,7 ± 3,6 | 1,2 detik |
| Simulated Annealing (budget sama) | 30/30 | 29,8 ± 3,1 | 1,2 detik |
| Greedy | 1/1 | 3 | < 0,1 detik |

Uji Wilcoxon berpasangan (per seed, pelanggaran lunak): AG vs HC p ≈ 1,7 × 10⁻⁶; AG vs SA p ≈ 1,6 × 10⁻⁶; HC vs SA p ≈ 1,7 × 10⁻⁶.

Catatan: versi data sebelumnya (25 dosen) juga menunjukkan AG lebih baik dari HC dan SA, tetapi hasil antarversi data tidak identik. Kesimpulan pembandingan karena itu berlaku untuk dataset ini dan perlu diuji ulang jika data berubah.

## Catatan Keterbatasan

- Dosen pengampu tiap sesi dipilih acak (setiap dosen 3 sesi) karena kurikulum tidak mencantumkannya. Daftar 20 dosen diambil dari 20 nama pertama pada daftar dosen jurusan.
- Jumlah mahasiswa per kelas (A = 40, B = 35) dan jam perkuliahan (07:00–18:20) adalah asumsi dan perlu disesuaikan dengan data UPR.
- Jumlah slot 6 jam per hari dipilih karena 30 mata kuliah per kelas tidak muat dalam 25 slot tanpa bentrok.
- Penyetelan parameter memakai metode satu-faktor-per-waktu, bukan grid faktorial penuh.

## Pembagian Tugas Kelompok

| No. | Anggota | Tanggung Jawab |
|---|---|---|
| 1 | Nama 1 | Ketua dan Analis Masalah |
| 2 | Nama 2 | Programmer Inti AG |
| 3 | Nama 3 | Programmer Fitness dan Validasi |
| 4 | Nama 4 | Analis Eksperimen |
| 5 | Nama 5 | Penulis dan Presenter |

*Ganti "Nama 1" sampai "Nama 5" dengan nama anggota kelompok yang sebenarnya.*
