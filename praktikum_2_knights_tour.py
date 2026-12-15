"""
TUGAS PRAKTIKUM 2 - THE KNIGHT'S TOUR (8x8 CHESSBOARD)
======================================================
Program penyelesaian masalah The Knight's Tour pada papan catur (default 8x8)
untuk dua skenario:
  a. Open Tour   : Kuda mengunjungi seluruh kotak tepat satu kali dan berakhir
                   di sebarang kotak.
  b. Closed Tour : Kuda mengunjungi seluruh kotak tepat satu kali dan berakhir
                   pada kotak yang menyerang kotak awal (attacking square),
                   membentuk siklus Hamiltonian.

Algoritma:
- Heuristik Warnsdorff (memilih langkah dengan derajat keluar terkecil)
- Tie-breaking berbasis jarak dari pusat papan & lookahead derajat kedua
- Backtracking dengan pruning konektivitas dan pruning attacking-square untuk Closed Tour

Fitur Antarmuka:
- GUI Interaktif (Tkinter): klik langsung papan untuk memilih posisi awal,
  input notasi catur (a1..h8) atau koordinat, pilih Open/Closed Tour,
  animasi perjalanan kuda (Play/Pause/Reset/Slider), visualisasi rute seperti
  diagram modul (titik awal, garis rute, panah akhir), serta ekspor SVG & TXT.
- Mode CLI (--cli) untuk eksekusi dan verifikasi langsung di terminal.
"""

from __future__ import annotations

import argparse
import random
import sys
import time
import tkinter as tk
from dataclasses import dataclass
from tkinter import filedialog, messagebox, ttk
from typing import List, Optional, Tuple

KNIGHT_MOVES: Tuple[Tuple[int, int], ...] = (
    (-2, -1),
    (-2, 1),
    (-1, -2),
    (-1, 2),
    (1, -2),
    (1, 2),
    (2, -1),
    (2, 1),
)


@dataclass
class TourResult:
    board_size: int
    start: Tuple[int, int]
    closed: bool
    path: List[Tuple[int, int]]
    elapsed_ms: float
    backtracks: int

    @property
    def end(self) -> Tuple[int, int]:
        return self.path[-1]


def is_knight_move(a: Tuple[int, int], b: Tuple[int, int]) -> bool:
    dr = abs(a[0] - b[0])
    dc = abs(a[1] - b[1])
    return (dr == 1 and dc == 2) or (dr == 2 and dc == 1)


def to_chess_notation(pos: Tuple[int, int], board_size: int) -> str:
    """Konversi koordinat (row, col) 0-based ke notasi catur (mis. a8..h1)."""
    r, c = pos
    col_letter = chr(ord("a") + c)
    rank_number = board_size - r
    return f"{col_letter}{rank_number}"


def parse_start_position(text: str, board_size: int) -> Tuple[int, int]:
    """
    Mem-parsing posisi awal dari notasi catur ('a1', 'h8') atau koordinat 'baris,kolom' (1-based).
    """
    cleaned = text.strip().lower()
    if not cleaned:
        raise ValueError("Posisi awal tidak boleh kosong.")

    # Format koordinat "baris,kolom" atau "baris kolom" (1-based)
    if "," in cleaned or " " in cleaned:
        parts = cleaned.replace(",", " ").split()
        if len(parts) != 2:
            raise ValueError("Format koordinat harus 'baris, kolom' (contoh: 1,1 atau 4,5).")
        r_1, c_1 = int(parts[0]), int(parts[1])
        if not (1 <= r_1 <= board_size and 1 <= c_1 <= board_size):
            raise ValueError(f"Koordinat harus di antara 1 sampai {board_size}.")
        return r_1 - 1, c_1 - 1

    # Format notasi catur seperti 'a1', 'e4', 'h8'
    if len(cleaned) >= 2 and cleaned[0].isalpha() and cleaned[1:].isdigit():
        c = ord(cleaned[0]) - ord("a")
        rank = int(cleaned[1:])
        if not (0 <= c < board_size and 1 <= rank <= board_size):
            max_col = chr(ord("a") + board_size - 1)
            raise ValueError(f"Notasi catur harus antara a1 sampai {max_col}{board_size}.")
        r = board_size - rank
        return r, c

    raise ValueError("Format posisi tidak dikenali. Gunakan notasi catur (mis. a1, d5) atau 'baris,kolom' (mis. 1,1).")


def verify_tour(path: List[Tuple[int, int]], board_size: int, start: Tuple[int, int], closed: bool) -> bool:
    """Memverifikasi bahwa rute valid mengunjungi semua kotak tepat 1x dan sesuai mode."""
    total = board_size * board_size
    if len(path) != total:
        return False
    if path[0] != start:
        return False
    if len(set(path)) != total:
        return False
    for r, c in path:
        if not (0 <= r < board_size and 0 <= c < board_size):
            return False
    for i in range(total - 1):
        if not is_knight_move(path[i], path[i + 1]):
            return False
    if closed and not is_knight_move(path[-1], path[0]):
        return False
    return True


def _build_neighbors(n: int) -> List[List[int]]:
    neighbors: List[List[int]] = [[] for _ in range(n * n)]
    for r in range(n):
        for c in range(n):
            u = r * n + c
            for dr, dc in KNIGHT_MOVES:
                nr, nc = r + dr, c + dc
                if 0 <= nr < n and 0 <= nc < n:
                    neighbors[u].append(nr * n + nc)
    return neighbors


def _solve_with_warnsdorff_backtrack(
    n: int,
    start_idx: int,
    closed: bool,
    neighbors: List[List[int]],
    tie_mode: int,
    max_steps: int,
) -> Optional[Tuple[List[int], int]]:
    total = n * n
    visited = [False] * total
    visited[start_idx] = True
    path = [start_idx]

    start_neighbors = set(neighbors[start_idx])
    center = (n - 1) / 2.0

    # Precompute jarak dari pusat untuk tie-breaking
    dist_center = [0.0] * total
    for idx in range(total):
        r, c = divmod(idx, n)
        dist_center[idx] = (r - center) ** 2 + (c - center) ** 2

    steps = 0
    backtracks = 0

    def onward_degree(u: int) -> int:
        cnt = 0
        for v in neighbors[u]:
            if not visited[v]:
                cnt += 1
        return cnt

    def ordered_candidates(curr: int, step_num: int) -> List[int]:
        cands = []
        is_last_step = step_num == total - 1
        for nxt in neighbors[curr]:
            if visited[nxt]:
                continue
            if closed and is_last_step and nxt not in start_neighbors:
                continue
            deg = onward_degree(nxt)
            # Pada langkah sebelum terakhir, hindari pindah ke node dengan derajat 0 kecuali itu langkah terakhir
            if not is_last_step and deg == 0:
                continue

            if tie_mode == 0:
                # Utamakan node dengan derajat kecil, lalu lebih jauh dari pusat (sudut/tepi dulu)
                key = (deg, -dist_center[nxt], nxt)
            elif tie_mode == 1:
                # Tie-breaker 2-step lookahead
                sec_deg = sum(onward_degree(w) for w in neighbors[nxt] if not visited[w])
                key = (deg, sec_deg, -dist_center[nxt])
            elif tie_mode == 2:
                # Utamakan tidak menghabiskan attacking square lebih awal (untuk closed tour)
                is_att = 1 if (closed and nxt in start_neighbors) else 0
                key = (deg, is_att, -dist_center[nxt])
            else:
                # Urutan balik indeks
                key = (deg, -dist_center[nxt], -nxt)
            cands.append((key, nxt))
        cands.sort(key=lambda item: item[0])
        return [item[1] for item in cands]

    def dfs(curr: int, step_num: int) -> bool:
        nonlocal steps, backtracks
        if step_num == total:
            return (not closed) or (curr in start_neighbors)

        if steps >= max_steps:
            return False

        # Pruning untuk closed tour: pastikan masih ada minimal 1 attacking square yang belum dikunjungi
        if closed and step_num < total:
            has_unvisited_attack = False
            for att in start_neighbors:
                if not visited[att]:
                    has_unvisited_attack = True
                    break
            if not has_unvisited_attack:
                return False

        for nxt in ordered_candidates(curr, step_num):
            steps += 1
            visited[nxt] = True
            path.append(nxt)
            if dfs(nxt, step_num + 1):
                return True
            path.pop()
            visited[nxt] = False
            backtracks += 1
            if steps >= max_steps:
                return False
        return False

    if dfs(start_idx, 1):
        return path, backtracks
    return None


def solve_knights_tour(
    board_size: int = 8,
    start: Tuple[int, int] = (0, 0),
    closed: bool = False,
) -> TourResult:
    """
    Menyelesaikan The Knight's Tour dari posisi awal `start` pada papan `board_size x board_size`.
    """
    if board_size < 5:
        raise ValueError("Ukuran papan minimal 5x5 agar Knight's Tour dapat diselesaikan.")
    if closed and (board_size % 2 == 1):
        raise ValueError(
            f"Closed Tour secara matematis tidak mungkin pada papan ganjil ({board_size}x{board_size}) "
            "karena jumlah petak hitam dan putih tidak seimbang."
        )

    r0, c0 = start
    if not (0 <= r0 < board_size and 0 <= c0 < board_size):
        raise ValueError("Posisi awal di luar batas papan.")

    t0 = time.perf_counter()
    neighbors = _build_neighbors(board_size)
    start_idx = r0 * board_size + c0

    # Coba beberapa tie-mode Warnsdorff dengan batas langkah moderat terlebih dahulu,
    # lalu fallback dengan batas backtracking lebih besar jika diperlukan.
    mode_order = (2, 0, 1, 3) if closed else (0, 1, 2, 3)
    total_backtracks = 0

    for budget in (5000, 150000):
        for mode in mode_order:
            res = _solve_with_warnsdorff_backtrack(
                n=board_size,
                start_idx=start_idx,
                closed=closed,
                neighbors=neighbors,
                tie_mode=mode,
                max_steps=budget,
            )
            if res is not None:
                raw_path, bt = res
                total_backtracks += bt
                coords = [divmod(idx, board_size) for idx in raw_path]
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                return TourResult(
                    board_size=board_size,
                    start=start,
                    closed=closed,
                    path=coords,
                    elapsed_ms=elapsed_ms,
                    backtracks=total_backtracks,
                )

    # Fallback tambahan untuk Closed Tour: cari siklus Hamiltonian dari pusat/sudut lalu rotasi
    if closed:
        for alt_start in (0, start_idx):
            res = _solve_with_warnsdorff_backtrack(
                n=board_size,
                start_idx=alt_start,
                closed=True,
                neighbors=neighbors,
                tie_mode=2,
                max_steps=500000,
            )
            if res is not None:
                raw_path, bt = res
                total_backtracks += bt
                pos_in_cycle = raw_path.index(start_idx)
                rotated = raw_path[pos_in_cycle:] + raw_path[:pos_in_cycle]
                coords = [divmod(idx, board_size) for idx in rotated]
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                return TourResult(
                    board_size=board_size,
                    start=start,
                    closed=True,
                    path=coords,
                    elapsed_ms=elapsed_ms,
                    backtracks=total_backtracks,
                )

    raise RuntimeError(
        f"Tidak ditemukan {'Closed' if closed else 'Open'} Tour dari posisi {to_chess_notation(start, board_size)}."
    )


def format_board_matrix(result: TourResult) -> str:
    """Membuat representasi matriks nomor langkah (1..N^2) untuk tampilan teks/CLI."""
    n = result.board_size
    grid = [[0] * n for _ in range(n)]
    for step, (r, c) in enumerate(result.path, start=1):
        grid[r][c] = step

    col_headers = "     " + " ".join(f"{chr(ord('a') + c):>3}" for c in range(n))
    border = "    +" + "---+" * n
    lines = [col_headers, border]
    for r in range(n):
        rank = n - r
        row_cells = " ".join(f"{grid[r][c]:>3}" for c in range(n))
        lines.append(f" {rank:>2} |{row_cells}| {rank:<2}")
    lines.append(border)
    lines.append(col_headers)
    return "\n".join(lines)


def export_tour_svg(result: TourResult, filepath: str, show_numbers: bool = False) -> None:
    """Mengekspor diagram rute Knight's Tour ke file vektor SVG (menyerupai gambar modul)."""
    n = result.board_size
    cell = 60
    pad = 40
    size = n * cell + 2 * pad

    def center_xy(pos: Tuple[int, int]) -> Tuple[float, float]:
        r, c = pos
        return pad + c * cell + cell / 2.0, pad + r * cell + cell / 2.0

    svg_lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">',
        f'  <rect width="{size}" height="{size}" fill="#FFFFFF"/>',
        '  <defs>',
        '    <marker id="arrowhead" markerWidth="10" markerHeight="7" refX="8" refY="3.5" orient="auto">',
        '      <polygon points="0 0, 10 3.5, 0 7" fill="#111827"/>',
        '    </marker>',
        '  </defs>',
    ]

    # Grid lines
    for i in range(n + 1):
        pos = pad + i * cell
        svg_lines.append(
            f'  <line x1="{pad}" y1="{pos}" x2="{pad + n * cell}" y2="{pos}" stroke="#9CA3AF" stroke-width="1"/>'
        )
        svg_lines.append(
            f'  <line x1="{pos}" y1="{pad}" x2="{pos}" y2="{pad + n * cell}" stroke="#9CA3AF" stroke-width="1"/>'
        )

    # Route polyline (all segments except last, then last with arrowhead)
    pts = [center_xy(p) for p in result.path]
    if len(pts) >= 2:
        pts_str = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts[:-1])
        if len(pts) > 2:
            svg_lines.append(
                f'  <polyline points="{pts_str}" fill="none" stroke="#111827" stroke-width="2" '
                'stroke-linejoin="round" stroke-linecap="round"/>'
            )
        x_prev, y_prev = pts[-2]
        x_last, y_last = pts[-1]
        svg_lines.append(
            f'  <line x1="{x_prev:.1f}" y1="{y_prev:.1f}" x2="{x_last:.1f}" y2="{y_last:.1f}" '
            'stroke="#111827" stroke-width="2" marker-end="url(#arrowhead)"/>'
        )

    # Closing edge if closed tour
    if result.closed and len(pts) >= 2:
        x_end, y_end = pts[-1]
        x_start, y_start = pts[0]
        svg_lines.append(
            f'  <line x1="{x_end:.1f}" y1="{y_end:.1f}" x2="{x_start:.1f}" y2="{y_start:.1f}" '
            'stroke="#DC2626" stroke-width="2" stroke-dasharray="6,4"/>'
        )

    # Start dot
    sx, sy = pts[0]
    svg_lines.append(f'  <circle cx="{sx:.1f}" cy="{sy:.1f}" r="5.5" fill="#111827"/>')

    # Optional numbers
    if show_numbers:
        for idx, (px, py) in enumerate(pts, start=1):
            svg_lines.append(
                f'  <text x="{px:.1f}" y="{py + 4:.1f}" text-anchor="middle" '
                'font-family="Segoe UI, Arial" font-size="11" fill="#1D4ED8" font-weight="bold">'
                f"{idx}</text>"
            )

    svg_lines.append("</svg>")
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("\n".join(svg_lines))


class KnightsTourApp(tk.Tk):
    """Antarmuka grafis interaktif untuk The Knight's Tour."""

    def __init__(self) -> None:
        super().__init__()
        self.title("Praktikum 2 - The Knight's Tour (Open & Closed Tour)")
        self.geometry("1100x760")
        self.minsize(920, 640)
        self.configure(bg="#F8FAFC")

        self.board_size = 8
        self.start_pos: Tuple[int, int] = (0, 4)  # e8 (mirip posisi awal gambar modul di baris atas)
        self.result: Optional[TourResult] = None
        self.visible_steps = 64
        self.is_playing = False
        self._after_id: Optional[str] = None

        self._build_styles()
        self._build_ui()
        self._solve_and_render(animate=False)

    def _build_styles(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#F8FAFC")
        style.configure("Card.TFrame", background="#FFFFFF")
        style.configure("TLabel", background="#F8FAFC", foreground="#0F172A", font=("Segoe UI", 10))
        style.configure("Card.TLabel", background="#FFFFFF", foreground="#0F172A", font=("Segoe UI", 10))
        style.configure("Header.TLabel", background="#F8FAFC", foreground="#0F172A", font=("Segoe UI", 14, "bold"))
        style.configure("Sub.TLabel", background="#F8FAFC", foreground="#475569", font=("Segoe UI", 9))
        style.configure("Primary.TButton", font=("Segoe UI", 10, "bold"), padding=6)

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=14)
        root.pack(fill=tk.BOTH, expand=True)

        # Header
        hdr = ttk.Frame(root)
        hdr.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(hdr, text="Tugas Praktikum 2: The Knight's Tour", style="Header.TLabel").pack(anchor=tk.W)
        ttk.Label(
            hdr,
            text="Klik kotak mana saja pada papan untuk memilih posisi awal kuda, lalu pilih Open Tour atau Closed Tour.",
            style="Sub.TLabel",
        ).pack(anchor=tk.W)

        body = ttk.Frame(root)
        body.pack(fill=tk.BOTH, expand=True)
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)

        # Left: Canvas
        board_card = ttk.Frame(body, style="Card.TFrame", padding=10)
        board_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        self.canvas = tk.Canvas(board_card, bg="#FFFFFF", highlightthickness=1, highlightbackground="#CBD5E1")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", lambda _e: self._draw_board())
        self.canvas.bind("<Button-1>", self._on_canvas_click)

        # Playback controls under canvas
        play_bar = ttk.Frame(board_card, style="Card.TFrame")
        play_bar.pack(fill=tk.X, pady=(8, 0))

        self.play_btn = ttk.Button(play_bar, text="▶ Putar Animasi", command=self._toggle_play)
        self.play_btn.pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(play_bar, text="↺ Ulang", command=self._reset_animation).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(play_bar, text="⏭ Tampilkan Penuh", command=self._show_full_tour).pack(side=tk.LEFT, padx=(0, 12))

        ttk.Label(play_bar, text="Langkah:", style="Card.TLabel").pack(side=tk.LEFT, padx=(0, 4))
        self.step_var = tk.IntVar(value=64)
        self.step_scale = ttk.Scale(
            play_bar, from_=1, to=64, variable=self.step_var, orient=tk.HORIZONTAL, command=self._on_slider_move
        )
        self.step_scale.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.step_lbl = ttk.Label(play_bar, text="64 / 64", style="Card.TLabel", width=8)
        self.step_lbl.pack(side=tk.LEFT)

        # Right: Controls + Info + Route List
        side = ttk.Frame(body)
        side.grid(row=0, column=1, sticky="nsew")
        side.rowconfigure(3, weight=1)
        side.columnconfigure(0, weight=1)

        # Card 1: Parameters
        ctrl_card = ttk.Frame(side, style="Card.TFrame", padding=12)
        ctrl_card.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        ttk.Label(ctrl_card, text="Konfigurasi Tour", style="Card.TLabel", font=("Segoe UI", 10, "bold")).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 8)
        )

        # Start position input
        ttk.Label(ctrl_card, text="Posisi Awal:", style="Card.TLabel").grid(row=1, column=0, sticky="w", pady=4)
        self.start_var = tk.StringVar(value=to_chess_notation(self.start_pos, self.board_size))
        start_entry = ttk.Entry(ctrl_card, textvariable=self.start_var, width=12, font=("Consolas", 10))
        start_entry.grid(row=1, column=1, sticky="w", padx=6, pady=4)
        start_entry.bind("<Return>", lambda _e: self._apply_start_input())
        ttk.Button(ctrl_card, text="Acak", command=self._random_start).grid(row=1, column=2, sticky="w", pady=4)

        # Board size
        ttk.Label(ctrl_card, text="Ukuran Papan:", style="Card.TLabel").grid(row=2, column=0, sticky="w", pady=4)
        self.size_var = tk.IntVar(value=8)
        size_combo = ttk.Combobox(ctrl_card, textvariable=self.size_var, values=[6, 8, 10, 12], state="readonly", width=9)
        size_combo.grid(row=2, column=1, sticky="w", padx=6, pady=4)
        size_combo.bind("<<ComboboxSelected>>", self._on_board_size_change)

        # Tour type
        ttk.Label(ctrl_card, text="Jenis Tour:", style="Card.TLabel").grid(row=3, column=0, sticky="w", pady=4)
        self.closed_var = tk.BooleanVar(value=False)
        mode_frame = ttk.Frame(ctrl_card, style="Card.TFrame")
        mode_frame.grid(row=3, column=1, columnspan=2, sticky="w", padx=6, pady=4)
        ttk.Radiobutton(
            mode_frame, text="Open Tour", variable=self.closed_var, value=False, command=self._apply_start_input
        ).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Radiobutton(
            mode_frame, text="Closed Tour", variable=self.closed_var, value=True, command=self._apply_start_input
        ).pack(side=tk.LEFT)

        # Action button
        ttk.Button(
            ctrl_card,
            text="Cari Rute Knight's Tour",
            style="Primary.TButton",
            command=self._apply_start_input,
        ).grid(row=4, column=0, columnspan=3, sticky="ew", pady=(10, 0))

        # Card 2: Display options
        disp_card = ttk.Frame(side, style="Card.TFrame", padding=12)
        disp_card.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(disp_card, text="Opsi Visualisasi & Ekspor", style="Card.TLabel", font=("Segoe UI", 10, "bold")).pack(
            anchor=tk.W, pady=(0, 6)
        )

        self.checker_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            disp_card,
            text="Corak papan catur (nonaktif = grid putih seperti modul)",
            variable=self.checker_var,
            command=self._draw_board,
        ).pack(anchor=tk.W)

        self.show_numbers_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            disp_card,
            text="Tampilkan nomor urutan langkah (1..64)",
            variable=self.show_numbers_var,
            command=self._draw_board,
        ).pack(anchor=tk.W)

        self.show_closing_edge_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            disp_card,
            text="Tampilkan garis merah penutup siklus (Closed Tour)",
            variable=self.show_closing_edge_var,
            command=self._draw_board,
        ).pack(anchor=tk.W)

        speed_row = ttk.Frame(disp_card, style="Card.TFrame")
        speed_row.pack(fill=tk.X, pady=(6, 4))
        ttk.Label(speed_row, text="Kecepatan Animasi:", style="Card.TLabel").pack(side=tk.LEFT)
        self.speed_var = tk.IntVar(value=90)  # ms per step
        ttk.Scale(speed_row, from_=20, to=400, variable=self.speed_var, orient=tk.HORIZONTAL).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(8, 0)
        )

        export_row = ttk.Frame(disp_card, style="Card.TFrame")
        export_row.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(export_row, text="Ekspor Rute (.txt)", command=self._export_txt).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(export_row, text="Ekspor Diagram (.svg)", command=self._export_svg).pack(side=tk.LEFT)

        # Card 3: Result Summary
        info_card = ttk.Frame(side, style="Card.TFrame", padding=12)
        info_card.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        self.info_var = tk.StringVar(value="")
        ttk.Label(info_card, textvariable=self.info_var, style="Card.TLabel", justify=tk.LEFT).pack(anchor=tk.W)

        # Card 4: Move Sequence Log
        log_card = ttk.Frame(side, style="Card.TFrame", padding=10)
        log_card.grid(row=3, column=0, sticky="nsew")
        ttk.Label(log_card, text="Urutan Langkah Kuda", style="Card.TLabel", font=("Segoe UI", 10, "bold")).pack(
            anchor=tk.W, pady=(0, 4)
        )
        self.route_text = tk.Text(log_card, font=("Consolas", 9), wrap=tk.WORD, state=tk.DISABLED, height=8)
        scroll = ttk.Scrollbar(log_card, orient=tk.VERTICAL, command=self.route_text.yview)
        self.route_text.configure(yscrollcommand=scroll.set)
        self.route_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

    def _on_board_size_change(self, _event: object) -> None:
        new_size = self.size_var.get()
        self.board_size = new_size
        r, c = self.start_pos
        self.start_pos = (min(r, new_size - 1), min(c, new_size - 1))
        self.start_var.set(to_chess_notation(self.start_pos, self.board_size))
        self._solve_and_render(animate=False)

    def _random_start(self) -> None:
        n = self.board_size
        self.start_pos = (random.randrange(n), random.randrange(n))
        self.start_var.set(to_chess_notation(self.start_pos, n))
        self._solve_and_render(animate=False)

    def _apply_start_input(self) -> None:
        try:
            pos = parse_start_position(self.start_var.get(), self.board_size)
        except ValueError as exc:
            messagebox.showerror("Input Tidak Valid", str(exc))
            return
        self.start_pos = pos
        self.start_var.set(to_chess_notation(pos, self.board_size))
        self._solve_and_render(animate=False)

    def _on_canvas_click(self, event: tk.Event) -> None:
        geo = self._board_geometry()
        if geo is None:
            return
        x0, y0, cell = geo
        c = int((event.x - x0) // cell)
        r = int((event.y - y0) // cell)
        if 0 <= r < self.board_size and 0 <= c < self.board_size:
            self.start_pos = (r, c)
            self.start_var.set(to_chess_notation(self.start_pos, self.board_size))
            self._solve_and_render(animate=False)

    def _solve_and_render(self, animate: bool = False) -> None:
        self._stop_play()
        try:
            res = solve_knights_tour(
                board_size=self.board_size,
                start=self.start_pos,
                closed=self.closed_var.get(),
            )
        except Exception as exc:
            messagebox.showerror("Gagal Menyelesaikan Tour", str(exc))
            return

        self.result = res
        total = self.board_size * self.board_size
        self.step_scale.configure(to=total)

        if animate:
            self.visible_steps = 1
        else:
            self.visible_steps = total

        self.step_var.set(self.visible_steps)
        self.step_lbl.configure(text=f"{self.visible_steps} / {total}")

        start_str = to_chess_notation(res.start, res.board_size)
        end_str = to_chess_notation(res.end, res.board_size)
        attacks_start = is_knight_move(res.end, res.start)
        mode_str = "Closed Tour (Siklus)" if res.closed else "Open Tour"
        valid_str = "VALID" if verify_tour(res.path, res.board_size, res.start, res.closed) else "TIDAK VALID"

        self.info_var.set(
            f"Status       : {valid_str} ({mode_str})\n"
            f"Kotak Awal   : {start_str}  (baris {res.start[0]+1}, kolom {res.start[1]+1})\n"
            f"Kotak Akhir  : {end_str}  (menyerang awal: {'Ya' if attacks_start else 'Tidak'})\n"
            f"Waktu Proses : {res.elapsed_ms:.2f} ms  |  Backtrack: {res.backtracks}"
        )

        # Populate move log
        moves = [f"{i:>2}.{to_chess_notation(p, res.board_size)}" for i, p in enumerate(res.path, start=1)]
        lines = ["  ".join(moves[i : i + 6]) for i in range(0, len(moves), 6)]
        self.route_text.configure(state=tk.NORMAL)
        self.route_text.delete("1.0", tk.END)
        self.route_text.insert("1.0", "\n".join(lines))
        self.route_text.configure(state=tk.DISABLED)

        self._draw_board()

    def _board_geometry(self) -> Optional[Tuple[float, float, float]]:
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        if w < 40 or h < 40:
            return None
        pad = 32
        board_px = max(min(w, h) - 2 * pad, 80)
        cell = board_px / self.board_size
        x0 = (w - board_px) / 2.0
        y0 = (h - board_px) / 2.0
        return x0, y0, cell

    def _draw_board(self) -> None:
        self.canvas.delete("all")
        geo = self._board_geometry()
        if geo is None:
            return
        x0, y0, cell = geo
        n = self.board_size
        use_checker = self.checker_var.get()

        # Draw squares
        for r in range(n):
            for c in range(n):
                sx1 = x0 + c * cell
                sy1 = y0 + r * cell
                sx2 = sx1 + cell
                sy2 = sy1 + cell
                if use_checker:
                    fill = "#F3E5AB" if (r + c) % 2 == 0 else "#C59B6D"
                else:
                    fill = "#FFFFFF"
                self.canvas.create_rectangle(sx1, sy1, sx2, sy2, fill=fill, outline="#94A3B8", width=1)

        # Draw coordinate labels around board
        for c in range(n):
            cx = x0 + c * cell + cell / 2.0
            lbl = chr(ord("a") + c)
            self.canvas.create_text(cx, y0 + n * cell + 14, text=lbl, fill="#475569", font=("Segoe UI", 9, "bold"))
        for r in range(n):
            cy = y0 + r * cell + cell / 2.0
            lbl = str(n - r)
            self.canvas.create_text(x0 - 14, cy, text=lbl, fill="#475569", font=("Segoe UI", 9, "bold"))

        if self.result is None:
            return

        shown = max(1, min(self.visible_steps, len(self.result.path)))
        pts = [
            (x0 + c * cell + cell / 2.0, y0 + r * cell + cell / 2.0)
            for (r, c) in self.result.path[:shown]
        ]

        # Highlight start square subtly
        sr, sc = self.result.start
        self.canvas.create_rectangle(
            x0 + sc * cell + 2,
            y0 + sr * cell + 2,
            x0 + (sc + 1) * cell - 2,
            y0 + (sr + 1) * cell - 2,
            outline="#0F766E",
            width=2,
        )

        # Draw path lines
        if len(pts) >= 2:
            for i in range(len(pts) - 1):
                x1, y1 = pts[i]
                x2, y2 = pts[i + 1]
                is_last = i == len(pts) - 2
                if is_last:
                    self.canvas.create_line(
                        x1,
                        y1,
                        x2,
                        y2,
                        fill="#0F172A",
                        width=2.2,
                        arrow=tk.LAST,
                        arrowshape=(11, 13, 5),
                    )
                else:
                    self.canvas.create_line(x1, y1, x2, y2, fill="#0F172A", width=1.8)

        # Draw closing edge if Closed Tour and tour is fully displayed
        if (
            self.result.closed
            and shown == len(self.result.path)
            and self.show_closing_edge_var.get()
            and len(pts) >= 2
        ):
            self.canvas.create_line(
                pts[-1][0],
                pts[-1][1],
                pts[0][0],
                pts[0][1],
                fill="#DC2626",
                width=2.0,
                dash=(6, 4),
            )

        # Draw starting dot (matching Slide 8 bottom-right)
        sx, sy = pts[0]
        self.canvas.create_oval(sx - 5.5, sy - 5.5, sx + 5.5, sy + 5.5, fill="#0F172A", outline="#0F172A")

        # Draw knight symbol on current head if animating or partially shown
        if shown < len(self.result.path):
            kx, ky = pts[-1]
            self.canvas.create_text(
                kx,
                ky,
                text="♞",
                fill="#0F766E",
                font=("Segoe UI Symbol", max(int(cell * 0.48), 12), "bold"),
            )

        # Optional step numbers
        if self.show_numbers_var.get():
            font_sz = max(7, min(11, int(cell * 0.24)))
            for idx, (px, py) in enumerate(pts, start=1):
                self.canvas.create_text(
                    px,
                    py,
                    text=str(idx),
                    fill="#1D4ED8",
                    font=("Segoe UI", font_sz, "bold"),
                )

    def _on_slider_move(self, _val: str) -> None:
        if self.result is None:
            return
        total = len(self.result.path)
        self.visible_steps = max(1, min(total, int(float(self.step_var.get()))))
        self.step_lbl.configure(text=f"{self.visible_steps} / {total}")
        self._draw_board()

    def _toggle_play(self) -> None:
        if self.result is None:
            return
        if self.is_playing:
            self._stop_play()
        else:
            if self.visible_steps >= len(self.result.path):
                self.visible_steps = 1
            self.is_playing = True
            self.play_btn.configure(text="⏸ Jeda")
            self._animate_step()

    def _stop_play(self) -> None:
        self.is_playing = False
        self.play_btn.configure(text="▶ Putar Animasi")
        if self._after_id is not None:
            self.after_cancel(self._after_id)
            self._after_id = None

    def _animate_step(self) -> None:
        if not self.is_playing or self.result is None:
            return
        total = len(self.result.path)
        self.step_var.set(self.visible_steps)
        self.step_lbl.configure(text=f"{self.visible_steps} / {total}")
        self._draw_board()
        if self.visible_steps < total:
            self.visible_steps += 1
            delay = max(15, int(self.speed_var.get()))
            self._after_id = self.after(delay, self._animate_step)
        else:
            self._stop_play()

    def _reset_animation(self) -> None:
        if self.result is None:
            return
        self._stop_play()
        self.visible_steps = 1
        self.step_var.set(1)
        self.step_lbl.configure(text=f"1 / {len(self.result.path)}")
        self._draw_board()

    def _show_full_tour(self) -> None:
        if self.result is None:
            return
        self._stop_play()
        total = len(self.result.path)
        self.visible_steps = total
        self.step_var.set(total)
        self.step_lbl.configure(text=f"{total} / {total}")
        self._draw_board()

    def _export_txt(self) -> None:
        if self.result is None:
            return
        path = filedialog.asksaveasfilename(
            title="Simpan Rute Knight's Tour (.txt)",
            defaultextension=".txt",
            filetypes=[("Text File", "*.txt")],
        )
        if not path:
            return
        mode_lbl = "Closed Tour" if self.result.closed else "Open Tour"
        route_str = " -> ".join(to_chess_notation(p, self.result.board_size) for p in self.result.path)
        content = (
            f"THE KNIGHT'S TOUR ({self.result.board_size}x{self.result.board_size} - {mode_lbl})\n"
            f"Kotak Awal  : {to_chess_notation(self.result.start, self.result.board_size)}\n"
            f"Kotak Akhir : {to_chess_notation(self.result.end, self.result.board_size)}\n\n"
            f"Matriks Nomor Langkah:\n{format_board_matrix(self.result)}\n\n"
            f"Urutan Langkah:\n{route_str}\n"
        )
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        messagebox.showinfo("Tersimpan", f"Rute berhasil disimpan ke:\n{path}")

    def _export_svg(self) -> None:
        if self.result is None:
            return
        path = filedialog.asksaveasfilename(
            title="Ekspor Diagram Rute (.svg)",
            defaultextension=".svg",
            filetypes=[("SVG Vector Image", "*.svg")],
        )
        if not path:
            return
        export_tour_svg(self.result, path, show_numbers=self.show_numbers_var.get())
        messagebox.showinfo("Tersimpan", f"Diagram SVG berhasil disimpan ke:\n{path}")


def run_cli(board_size: int, start_str: Optional[str], closed: Optional[bool]) -> None:
    print("=== PRAKTIKUM 2: THE KNIGHT'S TOUR ===")
    if start_str is None:
        start_str = input(f"Posisi awal (mis. a1..{chr(ord('a')+board_size-1)}{board_size} atau baris,kolom): ").strip()
    if closed is None:
        mode_in = input("Pilih mode [1] Open Tour, [2] Closed Tour (default 1): ").strip()
        closed = mode_in == "2"

    start = parse_start_position(start_str, board_size)
    res = solve_knights_tour(board_size=board_size, start=start, closed=closed)
    assert verify_tour(res.path, board_size, start, closed), "Verifikasi rute gagal!"

    mode_lbl = "CLOSED TOUR (berakhir di attacking square)" if closed else "OPEN TOUR"
    print(f"\nMode         : {mode_lbl}")
    print(f"Ukuran Papan : {board_size}x{board_size}")
    print(f"Posisi Awal  : {to_chess_notation(res.start, board_size)} {res.start}")
    print(f"Posisi Akhir : {to_chess_notation(res.end, board_size)} {res.end}")
    print(f"Menyerang?   : {'Ya (siklus tertutup)' if is_knight_move(res.end, res.start) else 'Tidak'}")
    print(f"Waktu Proses : {res.elapsed_ms:.2f} ms (backtrack: {res.backtracks})\n")
    print(format_board_matrix(res))
    print("\nUrutan Rute:")
    print(" -> ".join(to_chess_notation(p, board_size) for p in res.path))


def main() -> None:
    parser = argparse.ArgumentParser(description="Praktikum 2 - The Knight's Tour")
    parser.add_argument("--cli", action="store_true", help="Jalankan dalam mode CLI (terminal)")
    parser.add_argument("--size", type=int, default=8, help="Ukuran papan NxN (default: 8)")
    parser.add_argument("--start", type=str, default=None, help="Posisi awal (mis. a1, e8, atau '1,1')")
    parser.add_argument("--closed", action="store_true", help="Cari Closed Tour (berakhir di attacking square)")
    args = parser.parse_args()

    if args.cli or args.start is not None:
        try:
            closed_arg = True if args.closed else (False if args.start is not None else None)
            run_cli(args.size, args.start, closed_arg)
        except Exception as exc:
            print(f"Error: {exc}", file=sys.stderr)
            sys.exit(1)
    else:
        app = KnightsTourApp()
        app.mainloop()


if __name__ == "__main__":
    main()
