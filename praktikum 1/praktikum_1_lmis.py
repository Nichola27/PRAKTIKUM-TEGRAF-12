"""
TUGAS PRAKTIKUM 1 - LARGEST MONOTONICALLY INCREASING SUBSEQUENCE (LMIS)
=======================================================================
Program penyelesaian masalah Largest Monotonically Increasing Subsequence
dengan pendekatan Dynamic Programming (O(n^2)), Patience Sorting + Binary
Search (O(n log n)), serta pemodelan DAG (Directed Acyclic Graph) dan
rekonstruksi seluruh subsequence optimal.

Fitur:
- Mode GUI interaktif (Tkinter) dengan visualisasi DAG & tabel DP
- Mode CLI interaktif & argumen baris perintah (--cli)
- Pilihan mode urutan: Strictly Increasing (<) dan Non-Decreasing (<=)
- Generator data acak, preset contoh, impor/ekspor file teks
"""

from __future__ import annotations

import argparse
import bisect
import random
import sys
import tkinter as tk
from dataclasses import dataclass
from tkinter import filedialog, messagebox, ttk
from typing import List, Sequence, Tuple


@dataclass
class LMISResult:
    sequence: List[float | int]
    strict: bool
    max_length: int
    dp_lengths: List[int]
    predecessors: List[List[int]]
    dag_edges: List[Tuple[int, int]]
    sample_subsequence: List[float | int]
    sample_indices: List[int]
    all_subsequences: List[List[float | int]]
    all_indices: List[List[int]]
    truncated_all: bool


def format_num(val: float | int) -> str:
    if isinstance(val, int) or (isinstance(val, float) and val.is_integer()):
        return str(int(val))
    return f"{val:g}"


def parse_sequence(raw_text: str) -> List[float | int]:
    """Mem-parsing input angka yang dipisahkan spasi, koma, atau titik koma."""
    cleaned = raw_text.replace(",", " ").replace(";", " ").replace("\n", " ").strip()
    if not cleaned:
        raise ValueError("Input deret angka tidak boleh kosong.")
    tokens = cleaned.split()
    parsed: List[float | int] = []
    for tok in tokens:
        try:
            num = float(tok)
            if num.is_integer() and "." not in tok and "e" not in tok.lower():
                parsed.append(int(tok))
            elif num.is_integer():
                parsed.append(int(num))
            else:
                parsed.append(num)
        except ValueError as exc:
            raise ValueError(f"Token tidak valid: '{tok}'. Masukkan angka saja.") from exc
    return parsed


def solve_lmis_fast_length(seq: Sequence[float | int], strict: bool = True) -> int:
    """Menghitung panjang LMIS dalam O(n log n) menggunakan Patience Sorting."""
    tails: List[float | int] = []
    for x in seq:
        if strict:
            idx = bisect.bisect_left(tails, x)
        else:
            idx = bisect.bisect_right(tails, x)
        if idx == len(tails):
            tails.append(x)
        else:
            tails[idx] = x
    return len(tails)


def solve_lmis(
    seq: Sequence[float | int],
    strict: bool = True,
    max_solutions: int = 200,
) -> LMISResult:
    """
    Menyelesaikan LMIS lengkap dengan tabel DP, edge DAG transisi valid,
    satu subsequence representatif, dan seluruh subsequence terpanjang
    (dibatasi max_solutions agar tetap responsif untuk input besar).
    """
    n = len(seq)
    if n == 0:
        return LMISResult(
            sequence=[],
            strict=strict,
            max_length=0,
            dp_lengths=[],
            predecessors=[],
            dag_edges=[],
            sample_subsequence=[],
            sample_indices=[],
            all_subsequences=[],
            all_indices=[],
            truncated_all=False,
        )

    dp = [1] * n
    preds: List[List[int]] = [[] for _ in range(n)]
    dag_edges: List[Tuple[int, int]] = []

    for j in range(n):
        best_prev_len = 0
        best_prev_indices: List[int] = []
        for i in range(j):
            valid = seq[i] < seq[j] if strict else seq[i] <= seq[j]
            if valid:
                dag_edges.append((i, j))
                if dp[i] > best_prev_len:
                    best_prev_len = dp[i]
                    best_prev_indices = [i]
                elif dp[i] == best_prev_len:
                    best_prev_indices.append(i)
        if best_prev_len > 0:
            dp[j] = best_prev_len + 1
            preds[j] = best_prev_indices

    max_len = max(dp)
    end_indices = [idx for idx, length in enumerate(dp) if length == max_len]

    # Rekonstruksi satu solusi representatif (leksikografis indeks paling awal)
    sample_idx_path: List[int] = []
    curr = end_indices[0]
    while True:
        sample_idx_path.append(curr)
        if not preds[curr]:
            break
        curr = preds[curr][0]
    sample_idx_path.reverse()
    sample_subseq = [seq[i] for i in sample_idx_path]

    # Rekonstruksi semua solusi optimal dengan DFS terurut
    all_idx_paths: List[List[int]] = []
    truncated = False

    def backtrack(node: int, path_rev: List[int]) -> None:
        nonlocal truncated
        if truncated:
            return
        if not preds[node]:
            path = list(reversed(path_rev))
            all_idx_paths.append(path)
            if len(all_idx_paths) >= max_solutions:
                truncated = True
            return
        for p in preds[node]:
            path_rev.append(p)
            backtrack(p, path_rev)
            path_rev.pop()
            if truncated:
                return

    for end_idx in end_indices:
        backtrack(end_idx, [end_idx])
        if truncated:
            break

    all_subseqs = [[seq[i] for i in p] for p in all_idx_paths]

    return LMISResult(
        sequence=list(seq),
        strict=strict,
        max_length=max_len,
        dp_lengths=dp,
        predecessors=preds,
        dag_edges=dag_edges,
        sample_subsequence=sample_subseq,
        sample_indices=sample_idx_path,
        all_subsequences=all_subseqs,
        all_indices=all_idx_paths,
        truncated_all=truncated,
    )


def format_result_text(res: LMISResult) -> str:
    """Menyusun laporan hasil analisis LMIS dalam format teks yang rapi."""
    mode_label = (
        "Strictly Increasing (a[i] < a[j])"
        if res.strict
        else "Monotonically Non-Decreasing (a[i] <= a[j])"
    )
    lines = [
        "=" * 64,
        "HASIL LARGEST MONOTONICALLY INCREASING SUBSEQUENCE (LMIS)",
        "=" * 64,
        f"Mode Urutan       : {mode_label}",
        f"Jumlah Elemen (n) : {len(res.sequence)}",
        f"Deret Input       : [{', '.join(format_num(x) for x in res.sequence)}]",
        f"Panjang LMIS      : {res.max_length}",
        f"Contoh LMIS       : [{', '.join(format_num(x) for x in res.sample_subsequence)}]",
        f"Indeks (0-based)  : {res.sample_indices}",
        "",
        "Tabel Dynamic Programming (DP):",
        "  Idx | Nilai   | DP[i] | Predecessor Optimal",
        "  ----+---------+-------+--------------------",
    ]
    for i, val in enumerate(res.sequence):
        pred_str = ", ".join(f"{p}({format_num(res.sequence[p])})" for p in res.predecessors[i])
        if not pred_str:
            pred_str = "-"
        lines.append(f"  {i:>3} | {format_num(val):<7} | {res.dp_lengths[i]:>5} | {pred_str}")

    lines.append("")
    suffix = " (dibatasi tampilan maks)" if res.truncated_all else ""
    lines.append(f"Semua Subsequence Terpanjang ({len(res.all_subsequences)} ditemukan{suffix}):")
    for idx, (subseq, idxs) in enumerate(zip(res.all_subsequences, res.all_indices), start=1):
        sub_str = ", ".join(format_num(x) for x in subseq)
        lines.append(f"  {idx:>2}. [{sub_str}]  (indeks: {idxs})")
    lines.append("=" * 64)
    return "\n".join(lines)


class LMISApp(tk.Tk):
    """Antarmuka grafis (GUI) interaktif untuk Tugas Praktikum 1 (LMIS)."""

    PRESETS = {
        "Contoh Klasik (4, 1, 13, 7, 0, 2, 8, 11, 3)": "4, 1, 13, 7, 0, 2, 8, 11, 3",
        "Contoh Standar (10, 9, 2, 5, 3, 7, 101, 18)": "10, 9, 2, 5, 3, 7, 101, 18",
        "Dengan Duplikat (3, 3, 2, 3, 4, 4, 5)": "3, 3, 2, 3, 4, 4, 5",
        "Turun Semua (9, 7, 5, 3, 1)": "9, 7, 5, 3, 1",
        "Bilangan Negatif & Desimal (-2, 1.5, 0, 1.5, 3, 2.5, 4)": "-2, 1.5, 0, 1.5, 3, 2.5, 4",
    }

    def __init__(self) -> None:
        super().__init__()
        self.title("Praktikum 1 - Largest Monotonically Increasing Subsequence (LMIS)")
        self.geometry("1120x740")
        self.minsize(920, 620)
        self.configure(bg="#F5F7FA")

        self.current_result: LMISResult | None = None
        self.selected_solution_idx = 0

        self._build_styles()
        self._build_ui()
        self._run_analysis()

    def _build_styles(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#F5F7FA")
        style.configure("Card.TFrame", background="#FFFFFF", relief="flat")
        style.configure("TLabel", background="#F5F7FA", foreground="#1E293B", font=("Segoe UI", 10))
        style.configure("Card.TLabel", background="#FFFFFF", foreground="#1E293B", font=("Segoe UI", 10))
        style.configure("Header.TLabel", background="#F5F7FA", foreground="#0F172A", font=("Segoe UI", 14, "bold"))
        style.configure("Sub.TLabel", background="#F5F7FA", foreground="#475569", font=("Segoe UI", 9))
        style.configure("Primary.TButton", font=("Segoe UI", 10, "bold"), padding=6)
        style.configure("TButton", font=("Segoe UI", 9), padding=5)

    def _build_ui(self) -> None:
        main = ttk.Frame(self, padding=14)
        main.pack(fill=tk.BOTH, expand=True)

        # Header
        header_frame = ttk.Frame(main)
        header_frame.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(
            header_frame,
            text="Tugas Praktikum 1: Largest Monotonically Increasing Subsequence (LMIS)",
            style="Header.TLabel",
        ).pack(anchor=tk.W)
        ttk.Label(
            header_frame,
            text="Visualisasi Graf Transisi (DAG), Tabel Dynamic Programming, dan Pencarian Semua Subsequence Optimal",
            style="Sub.TLabel",
        ).pack(anchor=tk.W)

        # Input Card
        input_card = ttk.Frame(main, style="Card.TFrame", padding=12)
        input_card.pack(fill=tk.X, pady=(0, 10))

        row1 = ttk.Frame(input_card, style="Card.TFrame")
        row1.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(row1, text="Deret Angka:", style="Card.TLabel").pack(side=tk.LEFT, padx=(0, 8))

        self.seq_var = tk.StringVar(value="4, 1, 13, 7, 0, 2, 8, 11, 3")
        self.seq_entry = ttk.Entry(row1, textvariable=self.seq_var, font=("Consolas", 11))
        self.seq_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.seq_entry.bind("<Return>", lambda _e: self._run_analysis())

        ttk.Button(row1, text="Analisis LMIS", style="Primary.TButton", command=self._run_analysis).pack(side=tk.LEFT)

        row2 = ttk.Frame(input_card, style="Card.TFrame")
        row2.pack(fill=tk.X)

        ttk.Label(row2, text="Preset:", style="Card.TLabel").pack(side=tk.LEFT, padx=(0, 6))
        self.preset_var = tk.StringVar(value=list(self.PRESETS.keys())[0])
        preset_combo = ttk.Combobox(
            row2,
            textvariable=self.preset_var,
            values=list(self.PRESETS.keys()),
            state="readonly",
            width=40,
        )
        preset_combo.pack(side=tk.LEFT, padx=(0, 12))
        preset_combo.bind("<<ComboboxSelected>>", self._on_preset_selected)

        self.strict_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            row2,
            text="Strictly Increasing (<)  [nonaktif = <=]",
            variable=self.strict_var,
            command=self._run_analysis,
        ).pack(side=tk.LEFT, padx=(0, 14))

        ttk.Label(row2, text="Acak n:", style="Card.TLabel").pack(side=tk.LEFT, padx=(0, 4))
        self.rand_n_var = tk.IntVar(value=10)
        ttk.Spinbox(row2, from_=3, to=30, textvariable=self.rand_n_var, width=4).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(row2, text="Generate Acak", command=self._generate_random).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(row2, text="Muat File", command=self._load_file).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(row2, text="Simpan Hasil", command=self._save_result).pack(side=tk.LEFT)

        # Summary Banner
        self.summary_var = tk.StringVar(value="Siap menganalisis...")
        summary_lbl = ttk.Label(
            main,
            textvariable=self.summary_var,
            font=("Segoe UI", 10, "bold"),
            foreground="#0F766E",
        )
        summary_lbl.pack(fill=tk.X, pady=(0, 8))

        # Split area: Top Canvas (DAG & Sequence) + Bottom Tables/Lists
        paned = ttk.PanedWindow(main, orient=tk.VERTICAL)
        paned.pack(fill=tk.BOTH, expand=True)

        # Canvas card
        canvas_card = ttk.Frame(paned, style="Card.TFrame", padding=8)
        paned.add(canvas_card, weight=3)

        canvas_header = ttk.Frame(canvas_card, style="Card.TFrame")
        canvas_header.pack(fill=tk.X, pady=(0, 4))
        ttk.Label(
            canvas_header,
            text="Visualisasi Graf Transisi (DAG) & Jalur LMIS Terpilih",
            style="Card.TLabel",
            font=("Segoe UI", 10, "bold"),
        ).pack(side=tk.LEFT)
        self.show_all_edges_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            canvas_header,
            text="Tampilkan semua edge valid (abu-abu)",
            variable=self.show_all_edges_var,
            command=self._redraw_canvas,
        ).pack(side=tk.RIGHT)

        self.canvas = tk.Canvas(canvas_card, bg="#FFFFFF", highlightthickness=1, highlightbackground="#CBD5E1")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", lambda _e: self._redraw_canvas())

        # Bottom split: DP Table & All Solutions
        bottom = ttk.Frame(paned)
        paned.add(bottom, weight=2)

        bottom.columnconfigure(0, weight=1)
        bottom.columnconfigure(1, weight=1)
        bottom.rowconfigure(0, weight=1)

        # Left: DP Table
        dp_card = ttk.Frame(bottom, style="Card.TFrame", padding=8)
        dp_card.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        ttk.Label(dp_card, text="Tabel Dynamic Programming", style="Card.TLabel", font=("Segoe UI", 10, "bold")).pack(
            anchor=tk.W, pady=(0, 4)
        )

        cols = ("idx", "val", "dp", "preds")
        self.dp_tree = ttk.Treeview(dp_card, columns=cols, show="headings", height=7)
        self.dp_tree.heading("idx", text="Idx")
        self.dp_tree.heading("val", text="Nilai")
        self.dp_tree.heading("dp", text="DP[i]")
        self.dp_tree.heading("preds", text="Predecessor Optimal")
        self.dp_tree.column("idx", width=48, anchor=tk.CENTER)
        self.dp_tree.column("val", width=80, anchor=tk.CENTER)
        self.dp_tree.column("dp", width=60, anchor=tk.CENTER)
        self.dp_tree.column("preds", width=220, anchor=tk.W)
        dp_scroll = ttk.Scrollbar(dp_card, orient=tk.VERTICAL, command=self.dp_tree.yview)
        self.dp_tree.configure(yscrollcommand=dp_scroll.set)
        self.dp_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        dp_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # Right: All Optimal Subsequences
        sol_card = ttk.Frame(bottom, style="Card.TFrame", padding=8)
        sol_card.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        ttk.Label(
            sol_card,
            text="Daftar Semua LMIS Optimal (Klik untuk sorot di graf)",
            style="Card.TLabel",
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor=tk.W, pady=(0, 4))

        self.sol_listbox = tk.Listbox(sol_card, font=("Consolas", 10), activestyle="dotbox", selectbackground="#0F766E")
        sol_scroll = ttk.Scrollbar(sol_card, orient=tk.VERTICAL, command=self.sol_listbox.yview)
        self.sol_listbox.configure(yscrollcommand=sol_scroll.set)
        self.sol_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sol_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.sol_listbox.bind("<<ListboxSelect>>", self._on_solution_select)

    def _on_preset_selected(self, _event: object) -> None:
        key = self.preset_var.get()
        if key in self.PRESETS:
            self.seq_var.set(self.PRESETS[key])
            self._run_analysis()

    def _generate_random(self) -> None:
        n = max(3, min(30, self.rand_n_var.get()))
        nums = [random.randint(0, 99) for _ in range(n)]
        self.seq_var.set(", ".join(str(x) for x in nums))
        self._run_analysis()

    def _load_file(self) -> None:
        path = filedialog.askopenfilename(
            title="Pilih File Deret Angka",
            filetypes=[("Text/CSV Files", "*.txt *.csv"), ("All Files", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            nums = parse_sequence(content)
            self.seq_var.set(", ".join(format_num(x) for x in nums))
            self._run_analysis()
        except Exception as exc:
            messagebox.showerror("Gagal Memuat File", str(exc))

    def _save_result(self) -> None:
        if self.current_result is None:
            return
        path = filedialog.asksaveasfilename(
            title="Simpan Hasil Analisis LMIS",
            defaultextension=".txt",
            filetypes=[("Text File", "*.txt")],
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write(format_result_text(self.current_result))
        messagebox.showinfo("Tersimpan", f"Hasil berhasil disimpan ke:\n{path}")

    def _run_analysis(self) -> None:
        try:
            seq = parse_sequence(self.seq_var.get())
        except ValueError as exc:
            messagebox.showerror("Input Tidak Valid", str(exc))
            return

        res = solve_lmis(seq, strict=self.strict_var.get())
        self.current_result = res
        self.selected_solution_idx = 0

        mode_str = "Strictly Increasing (<)" if res.strict else "Non-Decreasing (<=)"
        sol_count_str = f"{len(res.all_subsequences)}{'+' if res.truncated_all else ''}"
        sample_str = ", ".join(format_num(x) for x in res.sample_subsequence)
        self.summary_var.set(
            f"Mode: {mode_str}  |  Panjang Maksimum LMIS: {res.max_length}  |  "
            f"Jumlah Solusi Optimal: {sol_count_str}  |  Contoh: [{sample_str}]"
        )

        # Populate DP table
        for item in self.dp_tree.get_children():
            self.dp_tree.delete(item)
        for i, val in enumerate(res.sequence):
            pred_str = ", ".join(f"{p} ({format_num(res.sequence[p])})" for p in res.predecessors[i]) or "-"
            self.dp_tree.insert("", tk.END, values=(i, format_num(val), res.dp_lengths[i], pred_str))

        # Populate solution list
        self.sol_listbox.delete(0, tk.END)
        for idx, (sub, idxs) in enumerate(zip(res.all_subsequences, res.all_indices), start=1):
            sub_str = ", ".join(format_num(x) for x in sub)
            self.sol_listbox.insert(tk.END, f"{idx:>2}. [{sub_str}]   (indeks: {idxs})")
        if res.all_subsequences:
            self.sol_listbox.selection_set(0)

        self._redraw_canvas()

    def _on_solution_select(self, _event: object) -> None:
        sel = self.sol_listbox.curselection()
        if not sel:
            return
        self.selected_solution_idx = sel[0]
        self._redraw_canvas()

    def _redraw_canvas(self) -> None:
        self.canvas.delete("all")
        res = self.current_result
        if res is None or not res.sequence:
            return

        w = max(self.canvas.winfo_width(), 400)
        h = max(self.canvas.winfo_height(), 220)
        n = len(res.sequence)

        margin_x = 46
        margin_top = 40
        margin_bottom = 54
        usable_w = max(w - 2 * margin_x, 100)
        usable_h = max(h - margin_top - margin_bottom, 80)

        min_v = min(res.sequence)
        max_v = max(res.sequence)
        val_span = (max_v - min_v) if max_v != min_v else 1

        # Compute node coordinates: x by index, y inverted by value (higher value = higher on screen)
        coords: List[Tuple[float, float]] = []
        for i, val in enumerate(res.sequence):
            x = margin_x + (i / max(n - 1, 1)) * usable_w if n > 1 else w / 2
            norm_y = (val - min_v) / val_span
            y = margin_top + (1.0 - norm_y) * usable_h
            coords.append((x, y))

        chosen_indices = (
            res.all_indices[self.selected_solution_idx]
            if res.all_indices and self.selected_solution_idx < len(res.all_indices)
            else res.sample_indices
        )
        chosen_set = set(chosen_indices)
        chosen_edges = {(chosen_indices[k], chosen_indices[k + 1]) for k in range(len(chosen_indices) - 1)}

        # Draw subtle horizontal guide & legend
        self.canvas.create_text(
            14,
            14,
            anchor=tk.W,
            text="Sumbu X: Indeks elemen  |  Sumbu Y: Nilai elemen  |  Angka biru di bawah node: DP[i]",
            fill="#64748B",
            font=("Segoe UI", 8),
        )

        # Draw all valid DAG edges (light gray)
        if self.show_all_edges_var.get() and n <= 30:
            for u, v in res.dag_edges:
                if (u, v) in chosen_edges:
                    continue
                x1, y1 = coords[u]
                x2, y2 = coords[v]
                self.canvas.create_line(x1, y1, x2, y2, fill="#E2E8F0", width=1.2)

        # Draw chosen LMIS path edges (highlighted)
        for u, v in chosen_edges:
            x1, y1 = coords[u]
            x2, y2 = coords[v]
            self.canvas.create_line(
                x1,
                y1,
                x2,
                y2,
                fill="#0F766E",
                width=3.0,
                arrow=tk.LAST,
                arrowshape=(10, 12, 5),
            )

        # Draw nodes
        radius = 16 if n <= 16 else 12
        for i, val in enumerate(res.sequence):
            x, y = coords[i]
            is_chosen = i in chosen_set
            fill_c = "#0F766E" if is_chosen else "#FFFFFF"
            outline_c = "#0F766E" if is_chosen else "#64748B"
            text_c = "#FFFFFF" if is_chosen else "#1E293B"
            width_c = 2.5 if is_chosen else 1.5

            self.canvas.create_oval(
                x - radius,
                y - radius,
                x + radius,
                y + radius,
                fill=fill_c,
                outline=outline_c,
                width=width_c,
            )
            self.canvas.create_text(
                x,
                y,
                text=format_num(val),
                fill=text_c,
                font=("Segoe UI", 9 if n <= 16 else 8, "bold"),
            )
            # Index & DP label below node
            self.canvas.create_text(
                x,
                y + radius + 12,
                text=f"i={i} (dp={res.dp_lengths[i]})",
                fill="#0369A1" if is_chosen else "#64748B",
                font=("Segoe UI", 8, "bold" if is_chosen else "normal"),
            )


def run_cli(seq_str: str | None, strict: bool) -> None:
    print("=== PRAKTIKUM 1: LARGEST MONOTONICALLY INCREASING SUBSEQUENCE (LMIS) ===")
    if seq_str is None:
        print("Masukkan deret angka (dipisah spasi atau koma), contoh: 4, 1, 13, 7, 0, 2, 8, 11, 3")
        seq_str = input("Deret angka: ").strip()
        mode_in = input("Mode strictly increasing (<)? [Y/n]: ").strip().lower()
        strict = mode_in != "n"

    seq = parse_sequence(seq_str)
    res = solve_lmis(seq, strict=strict)
    fast_len = solve_lmis_fast_length(seq, strict=strict)
    assert res.max_length == fast_len, "Ketidaksesuaian panjang antara DP dan Patience Sorting!"
    print(format_result_text(res))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Praktikum 1 - Largest Monotonically Increasing Subsequence (LMIS)"
    )
    parser.add_argument("--cli", action="store_true", help="Jalankan dalam mode CLI (terminal)")
    parser.add_argument("--seq", type=str, default=None, help="Deret angka untuk mode CLI")
    parser.add_argument(
        "--non-decreasing",
        action="store_true",
        help="Gunakan mode monotonically non-decreasing (<=) alih-alih strictly increasing (<)",
    )
    args = parser.parse_args()

    if args.cli or args.seq is not None:
        try:
            run_cli(args.seq, strict=not args.non_decreasing)
        except Exception as exc:
            print(f"Error: {exc}", file=sys.stderr)
            sys.exit(1)
    else:
        app = LMISApp()
        app.mainloop()


if __name__ == "__main__":
    main()
