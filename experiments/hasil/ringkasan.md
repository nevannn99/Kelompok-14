# Ringkasan Hasil Pembandingan (UAS)

| Metode | n | Jadwal valid | Lunak rata-rata | SD | Lunak min | Fitness rata-rata | SD | Waktu rata-rata (detik) |
|---|---|---|---|---|---|---|---|---|
| GA_terbaik | 30 | 30/30 | 0.267 | 0.45 | 0 | 0.8667 | 0.2249 | 5.159 |
| HC | 30 | 30/30 | 11.667 | 3.623 | 5 | 0.0856 | 0.0261 | 1.192 |
| SA | 30 | 30/30 | 29.8 | 3.089 | 26 | 0.0328 | 0.0031 | 1.184 |
| Greedy | 1 | 1/1 | 3 | 0.0 | 3 | 0.25 | 0.0 | 0.011 |

## Uji Wilcoxon (pelanggaran lunak, berpasangan per seed)

- GA terbaik vs HC: W=0.0, p=1.651e-06 (n=30)
- GA terbaik vs SA: W=0.0, p=1.623e-06 (n=30)
- HC vs SA: W=0.0, p=1.705e-06 (n=30)

## Ablasi operator (p_mut=0.005, n=10)

| Varian | Lunak rata-rata | SD | Lunak min | Fitness rata-rata |
|---|---|---|---|---|
| lengkap | 0.1 | 0.316 | 0 | 0.95 |
| tanpa_mutasi_adaptif | 0.2 | 0.422 | 0 | 0.9 |
| tanpa_repair | 21.6 | 4.575 | 13 | 0.0394 |
| tanpa_imigran | 0.5 | 0.972 | 0 | 0.825 |
| tanpa_semua_perbaikan | 21.8 | 4.917 | 12 | 0.0462 |

## Penyetelan parameter (OFAT, n=10)

| Konfigurasi | Lunak rata-rata | SD | Lunak min | Fitness rata-rata |
|---|---|---|---|---|
| pop=50 | 15.8 | 2.394 | 12 | 0.0607 |
| pop=100 | 18.1 | 2.601 | 13 | 0.0533 |
| pop=200 | 17.8 | 3.048 | 13 | 0.0545 |
| pc=0.6 | 13.6 | 3.134 | 7 | 0.0724 |
| pc=0.8 | 18.1 | 2.601 | 13 | 0.0533 |
| pc=0.9 | 20.3 | 1.767 | 16 | 0.0473 |
| pm=0.002 | 0.5 | 0.707 | 0 | 0.7833 |
| pm=0.005 | 0.1 | 0.316 | 0 | 0.95 |
| pm=0.01 | 0.5 | 0.972 | 0 | 0.825 |
| pm=0.02 | 7.1 | 4.533 | 0 | 0.2263 |
| pm=0.05 | 18.1 | 2.601 | 13 | 0.0533 |
| pm=0.1 | 22.7 | 2.791 | 18 | 0.0427 |
| seleksi=roulette | 4.1 | 3.281 | 0 | 0.297 |
| seleksi=turnamen | 18.1 | 2.601 | 13 | 0.0533 |
