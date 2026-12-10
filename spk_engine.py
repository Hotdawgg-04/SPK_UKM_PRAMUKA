"""
Mesin konversi data mentah -> kriteria (C1-C5), kalkulator AHP-SAW dinamis,
dan utilitas OpenPyXL (.xlsx Template Raw & Rekap Terbuka) selaras dengan
Perhitungan_SPK_AHP_SAW_Kelompok_2_NEW BGT v2.xlsx.
"""

from io import BytesIO
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

# Pemetaan tingkat prestasi ke skala ordinal C4 (sheet PRESTASI -> MATRIKS KEPUTUSAN)
PRESTASI_ORDINAL_MAP = {
    "Tidak Ada / Peserta": 1,
    "Juara Harapan / Finalis 10 Besar": 2,
    "Juara 3": 3,
    "Juara 2": 4,
    "Juara 1": 5,
}

ORDINAL_TO_PRESTASI_LABEL = {v: k for k, v in PRESTASI_ORDINAL_MAP.items()}

RI_TABLE = {1: 0.0, 2: 0.0, 3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49}


def convert_raw_to_criteria(
    hadir_latihan,
    proker_diikuti,
    del_internal,
    del_univ,
    del_kwarcab,
    del_kwarda,
    del_kwarnas,
    prestasi_label,
    sku_poin,
):
    """Konversi input mentah Tekpram & Giat Ops menjadi nilai C1..C5 persis formula Excel."""
    c1 = round((float(hadir_latihan) / 16.0) * 100.0, 2)
    c2 = round((float(proker_diikuti) / 12.0) * 100.0, 2)
    c3 = (
        int(del_internal) * 1
        + int(del_univ) * 2
        + int(del_kwarcab) * 3
        + int(del_kwarda) * 4
        + int(del_kwarnas) * 5
    )
    c4 = PRESTASI_ORDINAL_MAP.get(prestasi_label, 1)
    c5 = round((float(sku_poin) / 24.0) * 100.0, 2)
    return {"c1": c1, "c2": c2, "c3": c3, "c4": c4, "c5": c5}


def compute_ahp_matrix(pairwise_5x5):
    """Hitung bobot prioritas AHP, matriks normalisasi, Weighted Sum, CV, lambda_max, CI, CR."""
    n = 5
    col_totals = [sum(pairwise_5x5[r][c] for r in range(n)) for c in range(n)]
    norm_matrix = [
        [pairwise_5x5[r][c] / col_totals[c] for c in range(n)]
        for r in range(n)
    ]
    weights = [sum(norm_matrix[r]) / n for r in range(n)]

    # Weighted Sum = M * w dan matriks a_ij * w_j untuk tabel audit Excel
    aw_matrix = [
        [pairwise_5x5[r][c] * weights[c] for c in range(n)]
        for r in range(n)
    ]
    weighted_sums = [sum(aw_matrix[r]) for r in range(n)]
    consistency_vectors = [weighted_sums[r] / weights[r] for r in range(n)]
    lambda_max = sum(consistency_vectors) / n
    ci = (lambda_max - n) / (n - 1)
    ri = RI_TABLE[n]
    cr = ci / ri if ri > 0 else 0.0

    return {
        "pairwise": pairwise_5x5,
        "col_totals": col_totals,
        "norm_matrix": norm_matrix,
        "weights": weights,
        "aw_matrix": aw_matrix,
        "weighted_sums": weighted_sums,
        "consistency_vectors": consistency_vectors,
        "lambda_max": lambda_max,
        "ci": ci,
        "ri": ri,
        "cr": cr,
        "is_consistent": cr <= 0.10,
    }


def build_pairwise_from_sliders(slider_c1_c2=2.0, slider_c1_c3=3.0, slider_c1_c4=3.0, slider_c2_c5=1.0):
    """
    Bangun matriks 5x5 Saaty yang resiprokal & konsisten dari 4 pasangan utama:
    C1 vs C2, C1 vs C3, C1 vs C4, C2 vs C5 (default Excel: 2, 3, 3, 1).
    Jika default, hasil identik persis matriks Excel NEW BGT v2.xlsx.
    """
    is_default = (
        abs(slider_c1_c2 - 2.0) < 1e-6
        and abs(slider_c1_c3 - 3.0) < 1e-6
        and abs(slider_c1_c4 - 3.0) < 1e-6
        and abs(slider_c2_c5 - 1.0) < 1e-6
    )
    if is_default:
        return [
            [1.0, 2.0, 3.0, 3.0, 2.0],
            [0.5, 1.0, 2.0, 2.0, 1.0],
            [1.0 / 3.0, 0.5, 1.0, 1.0, 0.5],
            [1.0 / 3.0, 0.5, 1.0, 1.0, 0.5],
            [0.5, 1.0, 2.0, 2.0, 1.0],
        ]

    # Turunkan relasi konsisten antar kriteria terhadap C1 agar resiprokal tetap sah
    v12 = float(slider_c1_c2)
    v13 = float(slider_c1_c3)
    v14 = float(slider_c1_c4)
    v25 = float(slider_c2_c5)
    v15 = max(1.0 / 9.0, min(9.0, v12 * v25))

    scales = [1.0, 1.0 / v12, 1.0 / v13, 1.0 / v14, 1.0 / v15]
    mat = []
    for r in range(5):
        row = []
        for c in range(5):
            raw_ratio = scales[r] / scales[c]
            clamped = max(1.0 / 9.0, min(9.0, raw_ratio))
            row.append(1.0 if r == c else clamped)
        mat.append(row)
    return mat


def compute_saw_pipeline(candidates, weights_list, global_max=None):
    """Hitung Matriks Keputusan (X), Normalisasi (R), w x R, Vi, dan Peringkat SAW (Benefit)."""
    if not candidates:
        return {"max_vals": [1, 1, 1, 1, 1], "rows": []}

    keys = ["c1", "c2", "c3", "c4", "c5"]
    if global_max:
        max_vals = [float(global_max[k]) for k in keys]
    else:
        max_vals = [max(max(float(c[k]) for c in candidates), 1e-9) for k in keys]

    rows = []
    for c in candidates:
        x_vals = [float(c[k]) for k in keys]
        r_vals = [x_vals[i] / max_vals[i] for i in range(5)]
        wr_vals = [r_vals[i] * weights_list[i] for i in range(5)]
        vi = sum(wr_vals)
        rows.append({
            **c,
            "x": x_vals,
            "r": r_vals,
            "wr": wr_vals,
            "vi_val": vi,
            "vi_str": f"{vi:.4f}".replace(".", ","),
            "score_100": f"{vi * 100:.2f}".replace(".", ","),
        })

    rows.sort(key=lambda item: item["vi_val"], reverse=True)
    for idx, r in enumerate(rows, start=1):
        r["computed_rank"] = idx
    return {"max_vals": max_vals, "rows": rows}


def generate_raw_template_xlsx(sample_candidates):
    """Buat file Template .xlsx berisi format input data mentah khusus Giat Ops & Tekpram."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "INPUT_DATA_MENTAH"

    headers = [
        "Kode Alternatif",
        "NPM",
        "Nama Lengkap",
        "Angkatan",
        "Satuan (Putra/Putri)",
        "Hadir Latihan (0-16)",
        "Proker Diikuti (0-12)",
        "Delegasi Internal (x1)",
        "Delegasi Univ Lain (x2)",
        "Delegasi Kwarcab/Ran (x3)",
        "Delegasi Kwarda (x4)",
        "Delegasi Kwarnas (x5)",
        "Prestasi Tertinggi",
        "Poin SKU Pandega (0-24)",
    ]
    ws.append(headers)
    hdr_fill = PatternFill(start_color="7C441E", end_color="7C441E", fill_type="solid")
    hdr_font = Font(color="FFFFFF", bold=True, size=10)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(1, col_idx)
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for c in sample_candidates:
        d = c["raw_delegasi"]
        ws.append([
            c["code"],
            c["npm"],
            c["name"],
            c["angkatan"],
            c["unit"],
            c["raw_hadir"],
            c["raw_proker"],
            d["internal"],
            d["univ"],
            d["kwarcab"],
            d["kwarda"],
            d["kwarnas"],
            c["raw_prestasi"],
            c["raw_sku"],
        ])

    for col in ws.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 4, 14), 32)

    guide_ws = wb.create_sheet("PANDUAN_SKALA")
    guide_ws.append(["Kriteria", "Input Mentah (Giat Ops / Tekpram)", "Rumus Konversi Otomatis SPK"])
    guide_ws.append(["C1 Kehadiran Latihan", "Jumlah kehadiran (0 s.d. 16 pertemuan)", "(Hadir / 16) x 100%"])
    guide_ws.append(["C2 Partisipasi Proker", "Jumlah kepanitiaan SK proker (0 s.d. 12)", "(Proker / 12) x 100%"])
    guide_ws.append(["C3 Penugasan Delegasi", "Frekuensi delegasi per 5 tingkatan", "Int*1 + Univ*2 + Kwarcab*3 + Kwarda*4 + Kwarnas*5"])
    guide_ws.append(["C4 Prestasi Kejuaraan", "Tidak Ada / Harapan / Juara 3 / Juara 2 / Juara 1", "Ordinal: 1 / 2 / 3 / 4 / 5"])
    guide_ws.append(["C5 Pemenuhan SKU", "Jumlah poin SKU Pandega (0 s.d. 24)", "(SKU / 24) x 100%"])
    for col in guide_ws.columns:
        guide_ws.column_dimensions[col[0].column_letter].width = 48

    bio = BytesIO()
    wb.save(bio)
    bio.seek(0)
    return bio


def generate_open_recap_xlsx(ahp_result, saw_rows):
    """Ekspor rekapitulasi hasil AHP-SAW dalam keadaan TERBUKA (nama & NPM asli tidak disamarkan)."""
    wb = openpyxl.Workbook()

    ws_rank = wb.active
    ws_rank.title = "PERINGKAT_TERBUKA_SAW"
    headers = [
        "Peringkat", "Kode", "NPM (Terbuka)", "Nama Lengkap (Terbuka)",
        "Angkatan", "Satuan", "C1 (%)", "C2 (%)", "C3 (Poin)", "C4 (1-5)", "C5 (%)",
        "Skor Vi", "Skor (0-100)", "Status 8 Besar"
    ]
    ws_rank.append(headers)
    hdr_fill = PatternFill(start_color="1F140E", end_color="1F140E", fill_type="solid")
    hdr_font = Font(color="FDE68A", bold=True, size=10)
    for col_idx in range(1, len(headers) + 1):
        c = ws_rank.cell(1, col_idx)
        c.fill = hdr_fill
        c.font = hdr_font

    for idx, r in enumerate(saw_rows, start=1):
        ws_rank.append([
            idx, r["code"], r["npm"], r["name"], r["angkatan"], r["unit"],
            r["c1"], r["c2"], r["c3"], r["c4"], r["c5"],
            round(r["vi_val"], 4), round(r["vi_val"] * 100, 2),
            "8 Besar Final" if idx <= 8 else "Cadangan",
        ])

    for col in ws_rank.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        ws_rank.column_dimensions[col[0].column_letter].width = max(max_len + 3, 12)

    ws_ahp = wb.create_sheet("BOBOT_AHP")
    ws_ahp.append(["Kriteria", "Bobot Prioritas (w)", "Persentase (%)"])
    names = ["C1 Kehadiran Latihan", "C2 Partisipasi Proker", "C3 Delegasi", "C4 Prestasi", "C5 SKU Pandega"]
    for nm, w in zip(names, ahp_result["weights"]):
        ws_ahp.append([nm, round(w, 6), round(w * 100, 2)])
    ws_ahp.append([])
    ws_ahp.append(["Lambda Maks", round(ahp_result["lambda_max"], 6)])
    ws_ahp.append(["CI", round(ahp_result["ci"], 6)])
    ws_ahp.append(["CR", round(ahp_result["cr"], 6)])

    bio = BytesIO()
    wb.save(bio)
    bio.seek(0)
    return bio
