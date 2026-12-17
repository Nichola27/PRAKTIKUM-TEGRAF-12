# PRAKTIKUM-TEGRAF-12

## Anggota
- Gabriel Mesly Managam Siahaan (5025251096)
- Syabil Zihni (5025251217)
- Nichola Matthew Hutabarat (5025251231)

## 1. Largest Monotonically Increasing Subsequence (LMIS)

Folder: [`praktikum 1/`](praktikum%201/)

File: [`praktikum_1_lmis.py`](praktikum%201/praktikum_1_lmis.py)

Program mencari subsequence monoton terpanjang memakai dynamic programming, merekonstruksi solusi, dan menyediakan GUI Tkinter untuk visualisasi DAG. Mode strict (`<`) dan non-decreasing (`<=`) tersedia.

```bash
python "praktikum 1/praktikum_1_lmis.py"
python "praktikum 1/praktikum_1_lmis.py" --cli --seq "4, 1, 13, 7, 0, 2, 8, 11, 3"
```

---

## 2. The Knight's Tour

Folder: [`praktikum 2/`](praktikum%202/)

Desktop app utama: [`knights_tour_gui.py`](praktikum%202/knights_tour_gui.py)

Entry point: [`praktikum_2_knights_tour.py`](praktikum%202/praktikum_2_knights_tour.py)

### Fitur

- Pilih Open atau Closed Tour dan posisi awal A1–H8 dari sidebar atau langsung dengan klik papan.
- Papan catur 8×8 menggambar nomor langkah, jalur, posisi awal/akhir, serta langkah penutup Closed Tour.
- Animasi kuda memakai aset SVG lokal. Atur kecepatannya, pause/resume, reset, atau tampilkan rute lengkap seketika.
- Panel informasi menunjukkan langkah saat ini, posisi, jumlah kotak, status algoritma, waktu pencarian, dan validasi.
- Solver berjalan di worker thread agar pencarian tidak membekukan jendela.

### Algoritma dan struktur

Backtracking mencoba kandidat berdasarkan aturan Warnsdorff: kotak dengan pilihan langkah lanjutan paling sedikit dicoba lebih dulu. Jika cabang buntu, solver mundur dan mencoba kandidat lain. Pemeriksaan keterhubungan dan derajat pada sisa papan memangkas cabang yang tidak mungkin. Closed Tour hanya diterima jika langkah terakhir dapat kembali ke posisi awal.

GUI hanya menampilkan rute yang dikembalikan solver setelah lolos validasi. Modul dipisah berdasarkan tanggung jawab:

- `praktikum 2/knights_tour_solver.py` — gerakan, koordinat, dan pencarian.
- `praktikum 2/knights_tour_validation.py` — pemeriksaan rute.
- `praktikum 2/knights_tour_visualization.py` — preview Matplotlib untuk mode CLI.
- `praktikum 2/knights_tour_gui.py` — desktop UI, papan custom-painted, dan animasi.
- `praktikum 2/tests/` — pengujian solver dan GUI.

### Instalasi dan menjalankan

Gunakan Python 3.10 atau lebih baru. Pasang dependency:

```bash
python -m pip install -r requirements.txt
```

Jalankan desktop application:

```bash
python "praktikum 2/praktikum_2_knights_tour.py"
```

Mode CLI tetap tersedia untuk pencarian sekali jalan:

```bash
python "praktikum 2/praktikum_2_knights_tour.py" --cli --start A1 --no-plot
python "praktikum 2/praktikum_2_knights_tour.py" --cli --start E8 --closed --no-plot
```

Contoh ringkasan output CLI:

```text
Tour type       : Open Tour
Start position : A1
End position   : E8
Visited squares: 64 of 64
Validation     : VALID
```

### Pengujian

```bash
python -m unittest discover -s "praktikum 2/tests" -t "praktikum 2" -v
```

Pengujian mencakup Open dan Closed Tour dari beberapa posisi awal, validasi rute dan koordinat, klik papan, kontrol animasi, serta render pada ukuran jendela lebar dan compact. Tes GUI memakai Qt offscreen sehingga dapat dijalankan tanpa membuka jendela interaktif.
