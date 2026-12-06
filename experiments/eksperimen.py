"""
Skrip eksperimen UAS (dapat dilanjutkan / resumable).

Mode:
  tuning    : penyetelan parameter, metode satu-faktor-per-waktu (OFAT)
  ablasi    : pengaruh tiap perbaikan operator (dengan vs tanpa)
  banding   : GA terbaik vs Hill Climbing vs Simulated Annealing vs Greedy (30 run)

Contoh:
  python experiments/eksperimen.py tuning --runs 10 --batas 240
  python experiments/eksperimen.py banding --runs 30 --batas 240

Setiap baris hasil langsung ditulis ke CSV. Run yang sudah ada dilewati saat dijalankan lagi.
"""

import argparse
import csv
import os
import statistics
import sys
import time
from dataclasses import asdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from uas_ga import (Konfig, Penjadwalan, greedy, hill_climbing, jalankan_ga,  # noqa: E402
                    muat_dataset, simulated_annealing)

DATA = os.path.join(ROOT, "data", "dataset_uas.json")
HASIL_DIR = os.path.join(ROOT, "experiments", "hasil")
BASE = Konfig()  # konfigurasi dasar (pop=100, pc=0.8, pm=0.05, turnamen, uniform, semua perbaikan)

# Penyetelan parameter: satu faktor diubah, sisanya tetap di nilai dasar.
TUNING_GRID = {}
for p in (50, 100, 200):
    TUNING_GRID[f"pop={p}"] = Konfig(pop_size=p)
for pc in (0.6, 0.8, 0.9):
    TUNING_GRID[f"pc={pc}"] = Konfig(p_cross=pc)
# Tahap 1 penyetelan: 0.01 / 0.05 / 0.1. Tahap lanjutan (ditambahkan setelah tren terlihat):
# 0.002 / 0.005 / 0.02, untuk memastikan nilai optimum mutasi.
for pm in (0.002, 0.005, 0.01, 0.02, 0.05, 0.1):
    TUNING_GRID[f"pm={pm}"] = Konfig(p_mut=pm)
TUNING_GRID["seleksi=roulette"] = Konfig(seleksi="roulette")
TUNING_GRID["seleksi=turnamen"] = Konfig(seleksi="turnamen")

# Ablasi memakai p_mut=0.005 (hasil penyetelan). Nilai ini dipilih dari tuning, bukan dari ablasi.
ABLASI_GRID = {
    "lengkap": Konfig(p_mut=0.005),
    "tanpa_mutasi_adaptif": Konfig(p_mut=0.005, mutasi_adaptif=False),
    "tanpa_repair": Konfig(p_mut=0.005, repair=False),
    "tanpa_imigran": Konfig(p_mut=0.005, imigran=False),
    "tanpa_semua_perbaikan": Konfig(p_mut=0.005, mutasi_adaptif=False, repair=False, imigran=False),
}


def _baca_selesai(path):
    if not os.path.exists(path):
        return set()
    with open(path, newline="", encoding="utf-8") as f:
        return {(r["label"], int(r["seed"])) for r in csv.DictReader(f)}


def _tulis(path, header, row):
    baru = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header)
        if baru:
            w.writeheader()
        w.writerow(row)


def _ringkas(label, seed, hasil, metode):
    return {
        "label": label, "metode": metode, "seed": seed,
        "fitness": round(hasil["fitness"], 6),
        "pelanggaran_keras": hasil["pelanggaran_keras"],
        "pelanggaran_lunak": hasil["pelanggaran_lunak"],
        "gen_valid": hasil.get("gen_valid", ""),
        "waktu_detik": round(hasil["waktu"], 3),
        "evals": hasil["evals"],
    }


HEADER = ["label", "metode", "seed", "fitness", "pelanggaran_keras", "pelanggaran_lunak",
          "gen_valid", "waktu_detik", "evals"]


def jalankan_grid(nama, grid, runs, batas, prob, path):
    selesai = _baca_selesai(path)
    t_mulai = time.time()
    for label, cfg in grid.items():
        for seed in range(1, runs + 1):
            if (label, seed) in selesai:
                continue
            if time.time() - t_mulai > batas:
                print(f"[{nama}] berhenti karena batas waktu. Jalankan lagi untuk melanjutkan.")
                return False
            hasil = jalankan_ga(prob, cfg, seed)
            _tulis(path, HEADER, _ringkas(label, seed, hasil, "GA"))
            print(f"[{nama}] {label} seed={seed} fit={hasil['fitness']:.4f} "
                  f"lunak={hasil['pelanggaran_lunak']} keras={hasil['pelanggaran_keras']}")
    print(f"[{nama}] selesai.")
    return True


def mode_banding(runs, batas, prob, path):
    """GA terbaik (dari penyetelan) vs HC, SA (budget evaluasi sama dengan GA) vs Greedy."""
    cfg_best = _konfig_terbaik_dari_tuning()
    # Budget evaluasi HC/SA = jumlah evaluasi GA (pop x generasi + 1 evaluasi akhir).
    budget = cfg_best.pop_size * cfg_best.max_gen + 1
    selesai = _baca_selesai(path)
    t_mulai = time.time()
    # Seed uji dipisah dari seed tuning (1-10) agar tidak ada kebocoran data pemilihan konfigurasi.
    for seed in range(101, 101 + runs):
        if ("GA_terbaik", seed) not in selesai:
            if time.time() - t_mulai > batas:
                print("[banding] berhenti karena batas waktu.")
                return False
            hasil = jalankan_ga(prob, cfg_best, seed)
            _tulis(path, HEADER, _ringkas("GA_terbaik", seed, hasil, "GA"))
            print(f"[banding] GA seed={seed} lunak={hasil['pelanggaran_lunak']}")
        for label, fn in (("HC", lambda s: hill_climbing(prob, budget, s)),
                          ("SA", lambda s: simulated_annealing(prob, budget, s))):
            if (label, seed) in selesai:
                continue
            if time.time() - t_mulai > batas:
                print("[banding] berhenti karena batas waktu.")
                return False
            hasil = fn(seed)
            _tulis(path, HEADER, _ringkas(label, seed, hasil, label))
            print(f"[banding] {label} seed={seed} lunak={hasil['pelanggaran_lunak']} "
                  f"keras={hasil['pelanggaran_keras']}")
    if ("Greedy", 0) not in selesai:
        hasil = greedy(prob, seed=0)
        _tulis(path, HEADER, _ringkas("Greedy", 0, hasil, "Greedy"))
    print("[banding] selesai.")
    return True


def _konfig_terbaik_dari_tuning():
    """Memilih konfigurasi terbaik dari hasil tuning (rata-rata fitness tertinggi)."""
    path = os.path.join(HASIL_DIR, "tuning.csv")
    if not os.path.exists(path):
        return BASE
    rata = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rata.setdefault(r["label"], []).append(float(r["fitness"]))
    if not rata:
        return BASE
    label_terbaik = max(rata, key=lambda k: statistics.mean(rata[k]))
    print(f"[banding] konfigurasi terbaik dari tuning: {label_terbaik}")
    return TUNING_GRID[label_terbaik]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["tuning", "ablasi", "banding"])
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--batas", type=float, default=240, help="batas waktu per panggilan (detik)")
    args = ap.parse_args()

    os.makedirs(HASIL_DIR, exist_ok=True)
    prob = Penjadwalan(muat_dataset(DATA))

    if args.mode == "tuning":
        jalankan_grid("tuning", TUNING_GRID, args.runs, args.batas, prob,
                      os.path.join(HASIL_DIR, "tuning.csv"))
    elif args.mode == "ablasi":
        jalankan_grid("ablasi", ABLASI_GRID, args.runs, args.batas, prob,
                      os.path.join(HASIL_DIR, "ablasi.csv"))
    else:
        mode_banding(args.runs, args.batas, prob, os.path.join(HASIL_DIR, "banding.csv"))


if __name__ == "__main__":
    main()
