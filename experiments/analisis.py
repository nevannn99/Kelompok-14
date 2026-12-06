"""
Analisis hasil eksperimen UAS: ringkasan statistik, uji Wilcoxon, grafik konvergensi,
dan ekspor jadwal terbaik. Jalankan setelah eksperimen.py selesai.

  python experiments/analisis.py
"""

import csv
import os
import statistics
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from uas_ga import (Konfig, Penjadwalan, jalankan_ga, jadwal_ke_baris,  # noqa: E402
                    muat_dataset, simpan_csv)

HASIL = os.path.join(ROOT, "experiments", "hasil")
DATA = os.path.join(ROOT, "data", "dataset_uas.json")


def baca(nama):
    with open(os.path.join(HASIL, nama), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def ringkasan_metode(rows):
    kelompok = {}
    for r in rows:
        kelompok.setdefault(r["label"], []).append(r)
    out = []
    for label, v in kelompok.items():
        lunak = [int(x["pelanggaran_lunak"]) for x in v]
        keras = [int(x["pelanggaran_keras"]) for x in v]
        fit = [float(x["fitness"]) for x in v]
        waktu = [float(x["waktu_detik"]) for x in v]
        sd = lambda xs: statistics.stdev(xs) if len(xs) > 1 else 0.0  # noqa: E731
        out.append({
            "metode": label, "n": len(v),
            "feasible": sum(1 for x in keras if x == 0),
            "lunak_rata": round(statistics.mean(lunak), 3), "lunak_sd": round(sd(lunak), 3),
            "lunak_min": min(lunak), "fitness_rata": round(statistics.mean(fit), 4),
            "fitness_sd": round(sd(fit), 4), "waktu_rata": round(statistics.mean(waktu), 3),
        })
    return out


def uji_wilcoxon(rows, a, b):
    """Uji Wilcoxon signed-rank berpasangan (seed yang sama) pada pelanggaran lunak."""
    try:
        from scipy.stats import wilcoxon
    except ImportError:
        return "scipy tidak tersedia"
    pa = {int(r["seed"]): int(r["pelanggaran_lunak"]) for r in rows if r["label"] == a}
    pb = {int(r["seed"]): int(r["pelanggaran_lunak"]) for r in rows if r["label"] == b}
    seeds = sorted(set(pa) & set(pb))
    x = [pa[s] for s in seeds]
    y = [pb[s] for s in seeds]
    if all(xi == yi for xi, yi in zip(x, y)):
        return "semua pasangan identik (tidak ada perbedaan)"
    stat, p = wilcoxon(x, y)
    return f"W={stat:.1f}, p={p:.4g} (n={len(seeds)})"


def grafik_konvergensi(prob, cfg, seeds, path):
    plt.figure(figsize=(10, 5))
    for s in seeds:
        r = jalankan_ga(prob, cfg, s)
        plt.plot(r["riwayat_terbaik"], color="#2ca02c", alpha=0.25, linewidth=1)
    r = jalankan_ga(prob, cfg, seeds[0])
    plt.plot(r["riwayat_terbaik"], color="#1f77b4", linewidth=2, label="Fitness terbaik (seed 1)")
    plt.plot(r["riwayat_rata2"], color="#ff7f0e", linestyle="--", label="Fitness rata-rata (seed 1)")
    plt.title("Grafik Konvergensi AG (UAS, p_mut=0.005; garis hijau = seluruh seed)")
    plt.xlabel("Generasi")
    plt.ylabel("Nilai fitness")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(path, dpi=120)
    plt.close()


def main():
    os.makedirs(HASIL, exist_ok=True)
    rows_banding = baca("banding.csv")
    ringkas = ringkasan_metode(rows_banding)

    lines = ["# Ringkasan Hasil Pembandingan (UAS)", "",
             "| Metode | n | Jadwal valid | Lunak rata-rata | SD | Lunak min | Fitness rata-rata | SD | Waktu rata-rata (detik) |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in ringkas:
        lines.append(f"| {r['metode']} | {r['n']} | {r['feasible']}/{r['n']} | {r['lunak_rata']} | "
                     f"{r['lunak_sd']} | {r['lunak_min']} | {r['fitness_rata']} | {r['fitness_sd']} | {r['waktu_rata']} |")
    lines += ["", "## Uji Wilcoxon (pelanggaran lunak, berpasangan per seed)", ""]
    lines.append(f"- GA terbaik vs HC: {uji_wilcoxon(rows_banding, 'GA_terbaik', 'HC')}")
    lines.append(f"- GA terbaik vs SA: {uji_wilcoxon(rows_banding, 'GA_terbaik', 'SA')}")
    lines.append(f"- HC vs SA: {uji_wilcoxon(rows_banding, 'HC', 'SA')}")

    lines += ["", "## Ablasi operator (p_mut=0.005, n=10)", "",
              "| Varian | Lunak rata-rata | SD | Lunak min | Fitness rata-rata |", "|---|---|---|---|---|"]
    for r in ringkasan_metode(baca("ablasi.csv")):
        lines.append(f"| {r['metode']} | {r['lunak_rata']} | {r['lunak_sd']} | {r['lunak_min']} | {r['fitness_rata']} |")

    lines += ["", "## Penyetelan parameter (OFAT, n=10)", "",
              "| Konfigurasi | Lunak rata-rata | SD | Lunak min | Fitness rata-rata |", "|---|---|---|---|---|"]
    for r in ringkasan_metode(baca("tuning.csv")):
        lines.append(f"| {r['metode']} | {r['lunak_rata']} | {r['lunak_sd']} | {r['lunak_min']} | {r['fitness_rata']} |")

    with open(os.path.join(HASIL, "ringkasan.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))

    # Grafik konvergensi (GA terbaik, 10 seed) dan jadwal terbaik
    prob = Penjadwalan(muat_dataset(DATA))
    cfg = Konfig(p_mut=0.005)
    grafik_konvergensi(prob, cfg, list(range(1, 11)), os.path.join(HASIL, "grafik_konvergensi_uas.png"))

    hasil = jalankan_ga(prob, cfg, 1)
    simpan_csv(prob, hasil["best_kromosom"], os.path.join(HASIL, "jadwal_ga_terbaik.csv"))
    print("\n[INFO] grafik_konvergensi_uas.png dan jadwal_ga_terbaik.csv disimpan.")


if __name__ == "__main__":
    main()
