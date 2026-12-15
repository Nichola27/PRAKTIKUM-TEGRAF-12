# PRAKTIKUM-TEGRAF-12

Kumpulan implementasi Tugas Praktikum Teori Graf:

## 1. Tugas Praktikum 1 — Largest Monotonically Increasing Subsequence (LMIS)
File: [`praktikum_1_lmis.py`](praktikum_1_lmis.py)

- **Algoritma**: Dynamic Programming $O(n^2)$ dengan rekonstruksi semua *subsequence* optimal, serta validasi panjang $O(n \log n)$ (*Patience Sorting* + *Binary Search*).
- **Fitur Utama**:
  - Antarmuka GUI interaktif (`Tkinter`) dengan visualisasi graf transisi (DAG) dan tabel DP.
  - Pilihan mode **Strictly Increasing (`<`)** dan **Non-Decreasing (`<=`)**.
  - Klik salah satu solusi di daftar untuk menyorot jalurnya pada graf.
  - Generator angka acak, preset contoh, muat dari file `.txt`/`.csv`, dan simpan hasil.
  - Mendukung mode CLI untuk eksekusi di terminal.

**Cara Menjalankan:**
```bash
# Mode GUI
python praktikum_1_lmis.py

# Mode CLI
python praktikum_1_lmis.py --cli --seq "4, 1, 13, 7, 0, 2, 8, 11, 3"
```

---

## 2. Tugas Praktikum 2 — The Knight's Tour
File: [`praktikum_2_knights_tour.py`](praktikum_2_knights_tour.py)

- **Algoritma**: Heuristik Warnsdorff dengan *tie-breaking* terarah, *lookahead*, dan *backtracking* dengan *pruning* khusus untuk *Closed Tour*.
- **Skenario Didukung**:
  - **Open Tour**: Kuda mengunjungi semua kotak tepat satu kali dan berakhir di sebarang kotak.
  - **Closed Tour**: Kuda mengunjungi semua kotak tepat satu kali dan berakhir pada *attacking square* (kotak yang menyerang posisi awal).
- **Fitur Utama**:
  - Klik langsung kotak mana saja di papan untuk memilih posisi awal kuda, atau input notasi catur (`a1`–`h8`) / koordinat (`baris,kolom`).
  - Visualisasi rute perjalanan (titik awal, garis lintasan, panah akhir, serta garis penutup siklus pada *Closed Tour*) sesuai ilustrasi modul.
  - Kontrol animasi langkah demi langkah (*Play/Pause/Reset/Slider* dan pengaturan kecepatan).
  - Pilihan ukuran papan (`6x6`, `8x8`, `10x10`, `12x12`), corak papan catur/putih bersih, nomor langkah, serta ekspor ke `.txt` dan diagram vektor `.svg`.

**Cara Menjalankan:**
```bash
# Mode GUI
python praktikum_2_knights_tour.py

# Mode CLI (contoh Open Tour dari a1 dan Closed Tour dari e8)
python praktikum_2_knights_tour.py --cli --start a1
python praktikum_2_knights_tour.py --cli --start e8 --closed
```
