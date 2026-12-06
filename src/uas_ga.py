"""
PROYEK KELOMPOK ALGORITMA GENETIKA - TAHAP 2 (UAS)
Optimasi Penjadwalan Kuliah: skala besar, kendala lunak, operator AG yang diperbaiki,
dan pembanding (Greedy, Hill Climbing, Simulated Annealing).

Skala UAS: 60 mata kuliah, 20 dosen, 10 ruang, 5 hari x 5 slot (25 slot).
"""

import json
import math
import random
import time
from dataclasses import dataclass, asdict

HARI = ["SENIN", "SELASA", "RABU", "KAMIS", "JUMAT"]
SLOT_PER_HARI = 6
N_SLOT = len(HARI) * SLOT_PER_HARI  # 30 slot
# Jam perkuliahan (contoh; sesuaikan dengan jadwal resmi UPR)
JAM = ["07:00-08:40", "08:50-10:30", "10:40-12:20", "13:00-14:40", "14:50-16:30", "16:40-18:20"]

# Bobot penalti: pelanggaran keras jauh lebih berat daripada kendala lunak.
BOBOT_KERAS = 100
BOBOT_LUNAK = 1

# =====================================================================
# [1] DATA
# =====================================================================
# Dosen: nama saja (diambil dari Daftar Nama dan NIP Dosen TI UPR, NIP tidak disertakan)
DOSEN_NAMA = [
    "ABERTUN SAGIT SAHAY, S.T., M.Eng.",
    "RONY TEGUH, S.Kom., M.T., Ph.D.",
    "VIKTOR H. PRANATAWIJAYA, S.T., M.T.",
    "WIDIATRY, S.T., M.T.",
    "V. ABDI GUNAWAN, S.T., M.T.",
    "DRS. JADIAMAN PARHUSIP, M.Kom.",
    "FELICIA SYLVIANA, S.T., M.M.",
    "SHERLY CHRISTINA, S.Kom., M.Kom.",
    "NAHUMI NUGRAHANINGSIH, S.T., M.T., Ph.D.",
    "ARIESTA LESTARI, S.Kom., M.Cs., Ph.D.",
    "ENNY D. OKTAVIYANI, S.T., M.Kom.",
    "DEVI KAROLITA, S.Kom., M.Kom., Ph.D.",
    "DEDDY RONALDO, S.T., M.T.",
    "LICANTIK, S.Kom., M.Kom.",
    "AGUS S. SARAGIH, S.T., M.Eng.",
    "ADE CANDRA SAPUTRA, S.Kom., M.Cs.",
    "PUTU BAGUS A.A.P, S.T., M.Kom.",
    "NOVA NOOR KAMALA SARI, S.T., M.Kom.",
    "RESSA PRISKILA, S.T., M.T.",
    "EFRANS CHRISTIAN, S.T., M.T.",
]

# 30 mata kuliah wajib semester 1-4 dari Kurikulum OBE Teknik Informatika UPR 2025
# (7 + 7 + 8 + 8 = 30 MK). Agama dihitung sebagai satu mata kuliah.
MATA_KULIAH_KURIKULUM = [
    ("1DCP051020", "Kalkulus I", 2),
    ("1DCP531030", "Pengantar Teknik Informatika", 3),
    ("1DCP541030", "Logika Diskrit", 3),
    ("1DCP081032", "Algoritma dan Pemrograman I", 3),
    ("1DCP171030", "Aljabar Linier dan Matriks", 3),
    ("1DCP561030", "Arsitektur dan Organisasi Komputer", 3),
    ("1DCP111032", "Sistem Digital", 3),
    ("1DCP062020", "Kalkulus II", 2),
    ("1DCP092032", "Algoritma dan Pemrograman II", 3),
    ("1DCP182032", "Struktur Data", 3),
    ("1DCP552030", "Metode Numerik", 3),
    ("1DCP282030", "Sistem Operasi", 3),
    ("1DCP842030", "Rekayasa Perangkat Lunak", 3),
    ("1DCP592030", "Teori Bahasa dan Otomata", 3),
    ("1DCU033020", "Agama", 3),
    ("1DCP523020", "Bahasa Inggris", 2),
    ("1DCP573032", "Basis Data I", 3),
    ("1DCP213032", "Pemrograman Berorientasi Obyek", 3),
    ("1DCP313032", "Jaringan Komputer", 3),
    ("1DCP623030", "Kecerdasan Buatan", 3),
    ("1DCP913030", "Kompleksitas Algoritma", 3),
    ("1DCP223030", "Interaksi Manusia dan Komputer", 3),
    ("1DCU024020", "Kewarganegaraan", 2),
    ("1DCP404020", "Etika Profesi", 2),
    ("1DCP614030", "Statistika", 3),
    ("1DCP584032", "Basis Data II", 3),
    ("1DCP874030", "Manajemen Proyek", 3),
    ("1DCP476030", "Komputasi Paralel dan Terdistribusi", 3),
    ("1DCP634030", "Grafika Komputer", 3),
    ("1DCP654032", "Pemrograman Web dan Mobile", 3),
]

KELAS = {"A": 40, "B": 35}  # jumlah mahasiswa per kelas (asumsi)


def buat_dataset(seed=2026):
    """
    Membuat dataset UAS: 2 kelas (A dan B), masing-masing mengambil 30 mata kuliah
    semester 1-4. Setiap sesi diampu satu dosen yang dipilih acak dengan beban merata
    (20 dosen, masing-masing 3 sesi).
    """
    rng = random.Random(seed)
    n_dosen = len(DOSEN_NAMA)
    kapasitas = [50, 50, 45, 45, 40, 40, 35, 35, 30, 30]
    ruang = [{"kode": f"R{i + 1}", "kap": k} for i, k in enumerate(kapasitas)]

    dosen = [
        {"id": f"D{i + 1:02d}", "nama": nama,
         "pref": sorted(rng.sample(range(N_SLOT), N_SLOT // 2))}  # preferensi waktu (kendala lunak)
        for i, nama in enumerate(DOSEN_NAMA)
    ]

    # Total sesi = 2 kelas x 30 MK = 60; beban dosen: 20 dosen x 3 = 60
    beban = [3] * n_dosen  # 60 sesi / 20 dosen = 3 sesi per dosen
    pool = []
    for d, b in zip(dosen, beban):
        pool += [d["id"]] * b
    rng.shuffle(pool)

    mk = []
    idx = 0
    for kelas in KELAS:
        for kode, nama, sks in MATA_KULIAH_KURIKULUM:
            mk.append({
                "kode": kode,
                "nama": nama,
                "sks": sks,
                "kelas": kelas,
                "dosen": pool[idx],
                "mhs": KELAS[kelas],
            })
            idx += 1
    return {"hari": HARI, "slot_per_hari": SLOT_PER_HARI, "ruang": ruang,
            "dosen": dosen, "mk": mk}


def simpan_dataset(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def muat_dataset(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# =====================================================================
# [2] MASALAH: EVALUASI KENDALA (KERAS & LUNAK)
# =====================================================================
class Penjadwalan:
    """
    Kromosom: list panjang n_mk berisi tuple (slot, ruang).
    Gen ke-i = penjadwalan mata kuliah ke-i.
    """

    def __init__(self, data):
        self.data = data
        self.mk = data["mk"]
        self.ruang = data["ruang"]
        self.n_mk = len(self.mk)
        self.n_ruang = len(self.ruang)
        self.cap = [r["kap"] for r in self.ruang]
        self.dosen_of = [m["dosen"] for m in self.mk]
        self.kelas_of = [m["kelas"] for m in self.mk]
        self.mhs = [m["mhs"] for m in self.mk]
        self.pref = {d["id"]: set(d["pref"]) for d in data["dosen"]}
        self.kelas_list = sorted(set(self.kelas_of))
        self.mk_per_kelas = {k: [i for i in range(self.n_mk) if self.kelas_of[i] == k]
                             for k in self.kelas_list}
        self.nama_dosen = {d["id"]: d["nama"] for d in data["dosen"]}
        self.evals = 0  # jumlah evaluasi fitness (untuk fairness pembanding)

    # ---- helper okupansi (untuk cek bentrok cepat) ----
    def _kunci(self, i, s, r):
        return (("d", self.dosen_of[i], s), ("r", r, s), ("k", self.kelas_of[i], s))

    def _okupansi(self, k):
        occ = {}
        for i, (s, r) in enumerate(k):
            for key in self._kunci(i, s, r):
                occ[key] = occ.get(key, 0) + 1
        return occ

    def gen_bermasalah(self, k):
        """Indeks gen yang terlibat dalam pelanggaran kendala keras (tanpa menghitung evaluasi)."""
        occ = self._okupansi(k)
        bad = set()
        for i, (s, r) in enumerate(k):
            if any(occ[key] > 1 for key in self._kunci(i, s, r)) or self.mhs[i] > self.cap[r]:
                bad.add(i)
        return bad

    def hitung(self, k):
        """Mengembalikan (jumlah pelanggaran keras, jumlah pelanggaran lunak)."""
        self.evals += 1
        occ = self._okupansi(k)
        keras = sum(c * (c - 1) // 2 for c in occ.values())
        keras += sum(1 for i, (_, r) in enumerate(k) if self.mhs[i] > self.cap[r])

        lunak = 0
        # Kendala lunak 1: dosen mengajar di luar preferensi waktunya.
        for i, (s, _) in enumerate(k):
            if s not in self.pref[self.dosen_of[i]]:
                lunak += 1
        # Kendala lunak 2: jeda (slot kosong) di antara kuliah satu kelas dalam satu hari.
        for kel in self.kelas_list:
            slots_per_hari = {}
            for i in self.mk_per_kelas[kel]:
                s = k[i][0]
                slots_per_hari.setdefault(s // SLOT_PER_HARI, []).append(s % SLOT_PER_HARI)
            for jam_list in slots_per_hari.values():
                if len(jam_list) >= 2:
                    lunak += (max(jam_list) - min(jam_list) + 1) - len(jam_list)
        return keras, lunak

    def penalti(self, k):
        keras, lunak = self.hitung(k)
        return BOBOT_KERAS * keras + BOBOT_LUNAK * lunak

    def fitness(self, k):
        return 1.0 / (1.0 + self.penalti(k))


# =====================================================================
# [3] OPERATOR GENETIKA
# =====================================================================
@dataclass
class Konfig:
    pop_size: int = 100
    max_gen: int = 300
    p_cross: float = 0.8
    p_mut: float = 0.05
    elitism: int = 2
    seleksi: str = "turnamen"        # "turnamen" | "roulette"
    k_turnamen: int = 3
    crossover: str = "uniform"       # "uniform" | "satu_titik"
    mutasi_adaptif: bool = True      # [Perbaikan 1] mutasi adaptif
    repair: bool = True              # [Perbaikan 2] repair operator untuk gen bentrok
    imigran: bool = True             # [Perbaikan 3] random immigrants untuk diversitas
    stagnasi: int = 20               # jumlah generasi tanpa perbaikan sebelum aksi adaptif


def _acak_kromosom(prob, rng):
    return [(rng.randrange(N_SLOT), rng.randrange(prob.n_ruang)) for _ in range(prob.n_mk)]


def seleksi(pop, fit, cfg, rng):
    if cfg.seleksi == "roulette":
        total = sum(fit)
        if total <= 0:
            return rng.choice(pop)
        titik = rng.uniform(0, total)
        acc = 0.0
        for ind, f in zip(pop, fit):
            acc += f
            if acc >= titik:
                return ind
        return pop[-1]
    # Turnamen
    peserta = rng.sample(range(len(pop)), cfg.k_turnamen)
    return pop[max(peserta, key=lambda j: fit[j])]


def crossover(p1, p2, cfg, rng):
    if cfg.crossover == "satu_titik":
        t = rng.randint(1, len(p1) - 1)
        return p1[:t] + p2[t:], p2[:t] + p1[t:]
    a1, a2 = [], []
    for g1, g2 in zip(p1, p2):
        if rng.random() < 0.5:
            a1.append(g1); a2.append(g2)
        else:
            a1.append(g2); a2.append(g1)
    return a1, a2


def mutasi(k, pm, prob, rng):
    for i in range(len(k)):
        if rng.random() < pm:
            k[i] = (rng.randrange(N_SLOT), rng.randrange(prob.n_ruang))
    return k


def repair(k, prob, rng, tries=20, peluang=0.7):
    """
    [Perbaikan 2] Repair operator: gen yang bentrok dipindahkan ke slot/ruang acak yang
    tidak menimbulkan bentrok baru. Jika gagal setelah beberapa percobaan, gen dibiarkan.
    """
    bad = prob.gen_bermasalah(k)
    if not bad:
        return k
    occ = prob._okupansi(k)
    for i in bad:
        if rng.random() > peluang:
            continue
        s, r = k[i]
        for key in prob._kunci(i, s, r):
            occ[key] -= 1
        pilihan = (s, r)
        for _ in range(tries):
            s2, r2 = rng.randrange(N_SLOT), rng.randrange(prob.n_ruang)
            if prob.mhs[i] > prob.cap[r2]:
                continue
            if all(occ.get(key, 0) == 0 for key in prob._kunci(i, s2, r2)):
                pilihan = (s2, r2)
                break
        k[i] = pilihan
        for key in prob._kunci(i, *pilihan):
            occ[key] = occ.get(key, 0) + 1
    return k


def jalankan_ga(prob, cfg, seed):
    rng = random.Random(seed)
    prob.evals = 0
    pop = [_acak_kromosom(prob, rng) for _ in range(cfg.pop_size)]

    riwayat_terbaik, riwayat_rata2 = [], []
    gen_valid = None
    best_k, best_f = None, -1.0
    stag = 0
    t0 = time.perf_counter()

    for gen in range(cfg.max_gen):
        hasil = [prob.hitung(k) for k in pop]
        fit = [1.0 / (1.0 + BOBOT_KERAS * kr + BOBOT_LUNAK * lu) for kr, lu in hasil]
        urut = sorted(range(len(pop)), key=lambda j: fit[j], reverse=True)
        pop = [pop[j] for j in urut]
        fit = [fit[j] for j in urut]
        hasil = [hasil[j] for j in urut]

        if fit[0] > best_f + 1e-12:
            best_f, best_k = fit[0], list(pop[0])
            stag = 0
        else:
            stag += 1

        riwayat_terbaik.append(best_f)
        riwayat_rata2.append(sum(fit) / len(fit))
        if gen_valid is None and any(kr == 0 for kr, _ in hasil):
            gen_valid = gen

        # Mutasi adaptif: laju mutasi naik saat populasi stagnan (maks 0.3).
        if cfg.mutasi_adaptif:
            pm = min(0.3, cfg.p_mut * (2 ** min(stag // cfg.stagnasi, 4)))
        else:
            pm = cfg.p_mut

        baru = [list(k) for k in pop[:cfg.elitism]]
        while len(baru) < cfg.pop_size:
            p1 = seleksi(pop, fit, cfg, rng)
            p2 = seleksi(pop, fit, cfg, rng)
            if rng.random() < cfg.p_cross:
                a1, a2 = crossover(p1, p2, cfg, rng)
            else:
                a1, a2 = list(p1), list(p2)
            a1 = mutasi(a1, pm, prob, rng)
            a2 = mutasi(a2, pm, prob, rng)
            if cfg.repair:
                a1 = repair(a1, prob, rng)
                a2 = repair(a2, prob, rng)
            baru.extend([a1, a2])
        pop = baru[:cfg.pop_size]

        # Random immigrants: ganti 20% individu terakhir jika stagnan.
        if cfg.imigran and stag > 0 and stag % cfg.stagnasi == 0:
            n_ganti = max(1, int(0.2 * cfg.pop_size))
            for j in range(cfg.pop_size - n_ganti, cfg.pop_size):
                pop[j] = _acak_kromosom(prob, rng)

    waktu = time.perf_counter() - t0
    keras, lunak = prob.hitung(best_k)
    return {
        "best_kromosom": best_k,
        "fitness": best_f,
        "pelanggaran_keras": keras,
        "pelanggaran_lunak": lunak,
        "gen_valid": gen_valid,
        "riwayat_terbaik": riwayat_terbaik,
        "riwayat_rata2": riwayat_rata2,
        "waktu": waktu,
        "evals": prob.evals,
    }


# =====================================================================
# [4] PEMBANDING
# =====================================================================
def greedy(prob, seed=0):
    """
    Greedy: mata kuliah paling banyak konflik diproses dulu, lalu tiap mata kuliah
    diberi slot/ruang dengan bentrok paling sedikit (tie-break: preferensi dosen).
    """
    rng = random.Random(seed)
    t0 = time.perf_counter()
    deg = [0] * prob.n_mk
    for i in range(prob.n_mk):
        for j in range(prob.n_mk):
            if i != j and (prob.dosen_of[i] == prob.dosen_of[j] or prob.kelas_of[i] == prob.kelas_of[j]):
                deg[i] += 1
    urut = sorted(range(prob.n_mk), key=lambda i: (-deg[i], rng.random()))

    k = [None] * prob.n_mk
    occ = {}
    for i in urut:
        terbaik, skor_terbaik = None, None
        for s in range(N_SLOT):
            for r in range(prob.n_ruang):
                biaya = sum(occ.get(key, 0) for key in prob._kunci(i, s, r))
                if prob.mhs[i] > prob.cap[r]:
                    biaya += 1
                skor = (biaya, 0 if s in prob.pref[prob.dosen_of[i]] else 1, rng.random())
                if skor_terbaik is None or skor < skor_terbaik:
                    terbaik, skor_terbaik = (s, r), skor
        k[i] = terbaik
        for key in prob._kunci(i, *terbaik):
            occ[key] = occ.get(key, 0) + 1

    keras, lunak = prob.hitung(k)
    return {"best_kromosom": k, "fitness": 1.0 / (1.0 + BOBOT_KERAS * keras + BOBOT_LUNAK * lunak),
            "pelanggaran_keras": keras, "pelanggaran_lunak": lunak,
            "waktu": time.perf_counter() - t0, "evals": prob.evals}


def _tetangga(k, prob, rng):
    n = list(k)
    i = rng.randrange(prob.n_mk)
    n[i] = (rng.randrange(N_SLOT), rng.randrange(prob.n_ruang))
    return n


def hill_climbing(prob, budget, seed):
    rng = random.Random(seed)
    prob.evals = 0
    t0 = time.perf_counter()
    k = _acak_kromosom(prob, rng)
    pen = prob.penalti(k)
    while prob.evals < budget:
        n = _tetangga(k, prob, rng)
        pn = prob.penalti(n)
        if pn <= pen:
            k, pen = n, pn
    keras, lunak = prob.hitung(k)
    return {"best_kromosom": k, "fitness": 1.0 / (1.0 + pen),
            "pelanggaran_keras": keras, "pelanggaran_lunak": lunak,
            "waktu": time.perf_counter() - t0, "evals": prob.evals}


def simulated_annealing(prob, budget, seed, t_awal=20.0, t_akhir=0.1):
    rng = random.Random(seed)
    prob.evals = 0
    t0 = time.perf_counter()
    k = _acak_kromosom(prob, rng)
    pen = prob.penalti(k)
    best_k, best_pen = list(k), pen
    alpha = (t_akhir / t_awal) ** (1.0 / max(1, budget))
    temp = t_awal
    while prob.evals < budget:
        n = _tetangga(k, prob, rng)
        pn = prob.penalti(n)
        delta = pn - pen
        if delta <= 0 or rng.random() < math.exp(-delta / temp):
            k, pen = n, pn
            if pen < best_pen:
                best_k, best_pen = list(k), pen
        temp *= alpha
    keras, lunak = prob.hitung(best_k)
    return {"best_kromosom": best_k, "fitness": 1.0 / (1.0 + best_pen),
            "pelanggaran_keras": keras, "pelanggaran_lunak": lunak,
            "waktu": time.perf_counter() - t0, "evals": prob.evals}


# =====================================================================
# [5] FORMAT OUTPUT
# =====================================================================
def jadwal_ke_baris(prob, k):
    """Mengubah kromosom menjadi daftar baris jadwal yang terurut."""
    baris = []
    for i, (s, r) in enumerate(k):
        mk = prob.mk[i]
        hari, jam = s // SLOT_PER_HARI, s % SLOT_PER_HARI
        baris.append({
            "kode": mk["kode"], "mata_kuliah": mk["nama"], "kelas": mk["kelas"],
            "dosen": prob.nama_dosen[mk["dosen"]], "hari": HARI[hari], "jam": JAM[jam],
            "ruang": prob.ruang[r]["kode"], "sort_key": s,
        })
    baris.sort(key=lambda x: (x["sort_key"], x["ruang"]))
    return baris


def simpan_csv(prob, k, path):
    import csv
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["No", "Kode", "Mata Kuliah", "Kelas", "Dosen", "Hari", "Jam", "Ruang"])
        for no, b in enumerate(jadwal_ke_baris(prob, k), start=1):
            w.writerow([no, b["kode"], b["mata_kuliah"], b["kelas"], b["dosen"],
                        b["hari"], b["jam"], b["ruang"]])


def konfig_ke_dict(cfg):
    return asdict(cfg)


# =====================================================================
# [6] TITIK MASUK PROGRAM (dijalankan dengan Run di VS Code atau:
#     python src/uas_ga.py)
# =====================================================================
def main(seed=1):
    import os
    import sys

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path_data = os.path.join(root, "data", "dataset_uas.json")
    if os.path.exists(path_data):
        data = muat_dataset(path_data)
    else:
        data = buat_dataset(2026)
        simpan_dataset(path_data, data)
    prob = Penjadwalan(data)
    cfg = Konfig(p_mut=0.005)

    print(f"Menjalankan AG UAS (seed={seed}, populasi={cfg.pop_size}, generasi={cfg.max_gen}) ...", flush=True)
    hasil = jalankan_ga(prob, cfg, seed)

    print("\n=== HASIL ===", flush=True)
    print(f"Fitness               : {hasil['fitness']:.4f}")
    print(f"Pelanggaran keras     : {hasil['pelanggaran_keras']}")
    print(f"Pelanggaran lunak     : {hasil['pelanggaran_lunak']}")
    print(f"Generasi valid pertama: {hasil['gen_valid']}")
    print(f"Waktu                 : {hasil['waktu']:.2f} detik", flush=True)

    baris = jadwal_ke_baris(prob, hasil["best_kromosom"])
    print("\n=== JADWAL ===", flush=True)
    print(f"{'No':<4} | {'Kode':<12} | {'Mata Kuliah':<36} | {'Kls':<3} | {'Dosen':<42} | {'Hari':<7} | {'Jam':<11} | Ruang")
    print("-" * 140)
    for no, b in enumerate(baris, start=1):
        print(f"{no:<4} | {b['kode']:<12} | {b['mata_kuliah']:<36} | {b['kelas']:<3} | "
              f"{b['dosen']:<42} | {b['hari']:<7} | {b['jam']:<11} | {b['ruang']}", flush=True)

    out_dir = os.path.join(root, "experiments", "hasil")
    os.makedirs(out_dir, exist_ok=True)
    out_csv = os.path.join(out_dir, "jadwal_ga_terbaik.csv")
    simpan_csv(prob, hasil["best_kromosom"], out_csv)
    print(f"\n[INFO] Jadwal disimpan ke: {out_csv}", flush=True)


if __name__ == "__main__":
    main()
