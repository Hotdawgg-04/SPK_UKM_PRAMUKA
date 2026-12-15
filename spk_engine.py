"""
Mesin konversi data mentah -> kriteria (C1-C5) presisi penuh, kalkulator AHP-SAW dinamis,
simulator Analisis Sensitivitas (S0-S10 proporsional Excel), dan utilitas OpenPyXL
(.xlsx Template Raw & Rekap Terbuka) selaras Perhitungan_SPK_AHP_SAW_Kelompok_2_NEW BGT v2.xlsx.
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

CRITERIA_SHORT_NAMES = ["Latihan", "Proker", "Delegasi", "Prestasi", "SKU"]
CRITERIA_FULL_NAMES = [
    "C1 Kehadiran Latihan",
    "C2 Partisipasi Proker",
    "C3 Penugasan Delegasi",
    "C4 Prestasi Kejuaraan",
    "C5 Pemenuhan SKU",
]

# Skala dropdown Saaty 1-9 beserta kebalikan resiprokal (segitiga atas matriks 5x5)
SAATY_DROPDOWN_OPTIONS = [
    {"token": "1/9", "value": 1.0 / 9.0, "label": "1/9"},
    {"token": "1/8", "value": 1.0 / 8.0, "label": "1/8"},
    {"token": "1/7", "value": 1.0 / 7.0, "label": "1/7"},
    {"token": "1/6", "value": 1.0 / 6.0, "label": "1/6"},
    {"token": "1/5", "value": 1.0 / 5.0, "label": "1/5"},
    {"token": "1/4", "value": 1.0 / 4.0, "label": "1/4"},
    {"token": "1/3", "value": 1.0 / 3.0, "label": "1/3"},
    {"token": "1/2", "value": 1.0 / 2.0, "label": "1/2"},
    {"token": "1", "value": 1.0, "label": "1: Sama penting"},
    {"token": "2", "value": 2.0, "label": "2: Mendekati sedikit lebih penting"},
    {"token": "3", "value": 3.0, "label": "3: Sedikit lebih penting"},
    {"token": "4", "value": 4.0, "label": "4: Mendekati lebih penting"},
    {"token": "5", "value": 5.0, "label": "5: Lebih penting"},
    {"token": "6", "value": 6.0, "label": "6: Mendekati sangat lebih penting"},
    {"token": "7", "value": 7.0, "label": "7: Sangat lebih penting"},
    {"token": "8", "value": 8.0, "label": "8: Mendekati mutlak lebih penting"},
    {"token": "9", "value": 9.0, "label": "9: Mutlak lebih penting"},
]

_SAATY_TOKEN_TO_VALUE = {opt["token"]: opt["value"] for opt in SAATY_DROPDOWN_OPTIONS}
MATRIX_UPPER_KEYS = [f"m_{r}_{c}" for r in range(1, 6) for c in range(r + 1, 6)]


def format_saaty_token(val: float) -> str:
    """Konversi nilai numerik rasio menjadi token pecahan Saaty terdekat (mis. 0.333 -> '1/3')."""
    try:
        num = float(val)
    except (TypeError, ValueError):
        return "1"
    if num <= 0:
        return "1"
    best = min(SAATY_DROPDOWN_OPTIONS, key=lambda opt: abs(opt["value"] - num))
    if abs(best["value"] - num) <= 0.03:
        return best["token"]
    return f"{num:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def parse_saaty_token(raw_val):
    """Validasi input token dropdown Saaty ('1/9'..'1/2', '1'..'9') atau angka float valid."""
    text = str(raw_val or "").strip().replace(",", ".")
    if not text:
        return None, "Nilai perbandingan tidak boleh kosong."
    if text in _SAATY_TOKEN_TO_VALUE:
        return _SAATY_TOKEN_TO_VALUE[text], None
    if "/" in text:
        parts = text.split("/", 1)
        try:
            num, den = float(parts[0]), float(parts[1])
            if den == 0:
                return None, f"Pecahan tidak valid: {raw_val}."
            val = num / den
        except ValueError:
            return None, f"Nilai perbandingan tidak valid: {raw_val}."
    else:
        try:
            val = float(text)
        except ValueError:
            return None, f"Nilai perbandingan tidak valid: {raw_val}."
    if not (1.0 / 9.0 - 1e-6 <= val <= 9.0 + 1e-6):
        return None, f"Nilai perbandingan harus berada dalam rentang skala Saaty 1/9 s.d. 9 (diterima: {raw_val})."
    return max(1.0 / 9.0, min(9.0, val)), None


def build_pairwise_from_matrix_form(form):
    """Bangun matriks Saaty 5x5 resiprokal dari 10 dropdown segitiga atas (m_1_2 .. m_4_5)."""
    mat = [[1.0 if r == c else 0.0 for c in range(5)] for r in range(5)]
    for r in range(1, 6):
        for c in range(r + 1, 6):
            key = f"m_{r}_{c}"
            val, err = parse_saaty_token(form.get(key))
            if err:
                return None, f"Sel C{r}/C{c}: {err}"
            mat[r - 1][c - 1] = val
            mat[c - 1][r - 1] = 1.0 / val
    return mat, None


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
    """
    Konversi input mentah Tekpram & Giat Ops menjadi nilai C1..C5 persis formula Excel
    menggunakan floating-point presisi penuh (pembulatan hanya di lapisan tampilan UI).
    """
    c1 = (float(hadir_latihan) / 16.0) * 100.0
    c2 = (float(proker_diikuti) / 12.0) * 100.0
    c3 = (
        int(del_internal) * 1
        + int(del_univ) * 2
        + int(del_kwarcab) * 3
        + int(del_kwarda) * 4
        + int(del_kwarnas) * 5
    )
    if isinstance(prestasi_label, (int, float)) and int(prestasi_label) in ORDINAL_TO_PRESTASI_LABEL:
        c4 = int(prestasi_label)
    else:
        c4 = PRESTASI_ORDINAL_MAP.get(str(prestasi_label).strip(), 1)
    c5 = (float(sku_poin) / 24.0) * 100.0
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
        return {"max_vals": [1.0, 1.0, 1.0, 1.0, 1.0], "rows": []}

    keys = ["c1", "c2", "c3", "c4", "c5"]
    if global_max:
        max_vals = [max(float(global_max[k]), 1e-9) for k in keys]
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

    rows.sort(key=lambda item: (-item["vi_val"], item.get("code", "")))
    for idx, r in enumerate(rows, start=1):
        r["computed_rank"] = idx
    return {"max_vals": max_vals, "rows": rows}


def _perturb_weights_proportional(base_weights, target_idx, delta):
    """
    Rumus redistribusi proporsional persis sheet EVALUASI & SENSITIVITAS Excel:
    w'_k = w_k + delta; untuk j != k: w'_j = w_j * (1 - w'_k) / (1 - w_k) sehingga sum(w') = 1,0000.
    Batas bawah 0,001 menjaga seluruh bobot positif sekaligus akurat untuk S5 (C3 -0,06 -> 0,004081).
    """
    wk = base_weights[target_idx]
    wk_new = max(0.001, min(0.98, wk + delta))
    denom = 1.0 - wk
    new_weights = []
    for j, wj in enumerate(base_weights):
        if j == target_idx:
            new_weights.append(wk_new)
        else:
            new_weights.append(wj * (1.0 - wk_new) / denom if denom > 1e-9 else (1.0 - wk_new) / 4.0)
    return new_weights


# Pergeseran bobot persis Tabel 3 sheet EVALUASI & SENSITIVITAS (NEW UJI SENSI.xlsx)
SENSITIVITY_DELTAS = [
    (-0.08, 0.08),  # C1: S1 (-0,08), S2 (+0,08)
    (-0.08, 0.08),  # C2: S3 (-0,08), S4 (+0,08)
    (-0.06, 0.08),  # C3: S5 (-0,06), S6 (+0,08) — mencegah bobot C3 menjadi negatif
    (-0.08, 0.08),  # C4: S7 (-0,08), S8 (+0,08)
    (-0.08, 0.08),  # C5: S9 (-0,08), S10 (+0,08)
]


def compute_sensitivity_analysis(candidates, base_weights, cr_pct_str="0,30%", mask_anon=False):
    """
    Hitung evaluasi kohor (2024 vs 2025) & 11 skenario sensitivitas (S0 Dasar + S1..S10: -0,06 & +-0,08)
    persis Tabel 3 sheet EVALUASI & SENSITIVITAS Excel (NEW UJI SENSI.xlsx).
    """
    base_saw = compute_saw_pipeline(candidates, base_weights)
    base_rows = base_saw["rows"]
    if not base_rows:
        return {
            "cohort_stats": {
                "avg_2024_str": "0,00",
                "count_2024": 0,
                "top10_2024": 0,
                "avg_2025_str": "0,00",
                "count_2025": 0,
                "min_top10_overlap": 0,
                "top10_denom": 0,
            },
            "scenarios": [],
            "weight_matrix_rows": [],
            "active_scenario": None,
        }

    # Statistik kohor angkatan
    rows_2024 = [r for r in base_rows if int(r["angkatan"]) == 2024]
    rows_2025 = [r for r in base_rows if int(r["angkatan"]) == 2025]
    avg_24 = (sum(r["vi_val"] * 100.0 for r in rows_2024) / len(rows_2024)) if rows_2024 else 0.0
    avg_25 = (sum(r["vi_val"] * 100.0 for r in rows_2025) / len(rows_2025)) if rows_2025 else 0.0
    top10_base_codes = [r["code"] for r in base_rows[:10]]
    top3_base_codes = [r["code"] for r in base_rows[:3]]
    top10_24 = sum(1 for r in base_rows[:10] if int(r["angkatan"]) == 2024)

    def _disp_cand(row, short=False):
        if mask_anon:
            return f"Kandidat {row['code']}"
        nm = row.get("real_name") or row["name"]
        if short and len(nm) > 18:
            parts = nm.split()
            nm = " ".join(parts[:2]) + (f" {parts[2][0]}." if len(parts) > 2 else "")
        return f"{row['code']} {nm}"

    b1 = base_rows[0]
    b2 = base_rows[1] if len(base_rows) > 1 else b1

    scenarios = [
        {
            "id": "S0",
            "criterion_idx": None,
            "delta": 0.0,
            "delta_label": "Dasar",
            "short_header": "Dasar",
            "pill": "Dasar (SAH)",
            "name": "S0 (Referensi SAH)",
            "change": f"Bobot AHP Aktif (CR {cr_pct_str})",
            "rank1": _disp_cand(b1, short=True),
            "rank1_code": b1["code"],
            "changed": "Dasar",
            "changed_short": "-",
            "top3": f"{len(top3_base_codes)} / {len(top3_base_codes)}",
            "top3_count": len(top3_base_codes),
            "top10": f"{len(top10_base_codes)} / {len(top10_base_codes)} Stabil",
            "top10_count": len(top10_base_codes),
            "weights": [float(w) for w in base_weights],
            "weights_str": [f"{w:.4f}".replace(".", ",") for w in base_weights],
            "total_weight_str": f"{sum(base_weights):.4f}".replace(".", ","),
            "highlight": False,
            "alert": (
                f"Kondisi dasar (S0): {_disp_cand(b1)} menempati Peringkat #1 ({b1['score_100']}), "
                f"disusul {_disp_cand(b2)} ({b2['score_100']})."
            ),
        }
    ]

    scen_num = 0
    min_overlap = len(top10_base_codes)
    first_shifted = None

    for c_idx in range(5):
        c_short = CRITERIA_SHORT_NAMES[c_idx]
        c_code = f"C{c_idx + 1}"
        base_pct = base_weights[c_idx] * 100.0
        for delta in SENSITIVITY_DELTAS[c_idx]:
            scen_num += 1
            sid = f"S{scen_num}"
            pct_step = int(round(delta * 100))
            sign_str = f"{pct_step:+d}%"
            delta_comma = f"{delta:+.2f}".replace(".", ",")
            w_new = _perturb_weights_proportional(base_weights, c_idx, delta)
            new_pct = w_new[c_idx] * 100.0

            s_rows = compute_saw_pipeline(candidates, w_new)["rows"]
            s1 = s_rows[0]
            s_top3 = [r["code"] for r in s_rows[:3]]
            s_top10 = [r["code"] for r in s_rows[:10]]
            # Sesuai rumus Excel SUMPRODUCT(($D<=3)*(O<=3)): irisan himpunan Top-3 tanpa syarat urutan identik
            same_top3 = len(set(s_top3) & set(top3_base_codes))
            overlap_top10 = len(set(s_top10) & set(top10_base_codes))
            min_overlap = min(min_overlap, overlap_top10)

            rank1_shifted = s1["code"] != b1["code"]
            s1_base_in_scen = next((r for r in s_rows if r["code"] == b1["code"]), s1)

            if rank1_shifted:
                alert_msg = (
                    f"Temuan Skenario {sid} (Bobot {c_code} {c_short} {delta_comma}): "
                    f"Rank #1 bergeser dari {_disp_cand(b1)} ({s1_base_in_scen['score_100']}) "
                    f"menjadi {_disp_cand(s1)} ({s1['score_100']}). "
                    f"Irisan Top-3: {same_top3}/{len(top3_base_codes)} • Top-10: {overlap_top10}/{len(top10_base_codes)}."
                )
            else:
                alert_msg = (
                    f"Skenario {sid} ({c_code} {c_short} {delta_comma}): "
                    f"{_disp_cand(s1)} tetap bertahan di Peringkat #1 ({s1['score_100']}) "
                    f"dengan irisan Top-3 {same_top3}/{len(top3_base_codes)} dan Top-10 {overlap_top10}/{len(top10_base_codes)}."
                )

            item = {
                "id": sid,
                "criterion_idx": c_idx,
                "delta": delta,
                "delta_label": delta_comma,
                "short_header": f"{sid} ({c_code} {delta_comma})",
                "pill": f"{sid}: {c_short} {sign_str}",
                "name": f"{sid} ({c_code} {c_short} {delta_comma})",
                "change": f"{c_short} {base_pct:.1f}% → {new_pct:.1f}%".replace(".", ","),
                "rank1": _disp_cand(s1, short=True),
                "rank1_code": s1["code"],
                "changed": "YA (Geser)" if rank1_shifted else "Tidak",
                "changed_short": "Ya" if rank1_shifted else "Tidak",
                "top3": f"{same_top3} / {len(top3_base_codes)}",
                "top3_count": same_top3,
                "top10": f"{overlap_top10} / {len(top10_base_codes)} {'Stabil' if overlap_top10 == len(top10_base_codes) else 'Berubah'}",
                "top10_count": overlap_top10,
                "weights": [float(w) for w in w_new],
                "weights_str": [f"{w:.4f}".replace(".", ",") for w in w_new],
                "total_weight_str": f"{sum(w_new):.4f}".replace(".", ","),
                "highlight": rank1_shifted,
                "alert": alert_msg,
            }
            if rank1_shifted and first_shifted is None:
                first_shifted = item
            scenarios.append(item)

    # Baris C1-C5 untuk Tabel 3 (Matriks Bobot Analisis Sensitivitas) persis Excel
    weight_matrix_rows = []
    for c_idx in range(5):
        weight_matrix_rows.append({
            "idx": c_idx + 1,
            "code": f"C{c_idx + 1}",
            "label": CRITERIA_FULL_NAMES[c_idx].split(" ", 1)[1],
            "cells": [
                {
                    "scen_id": sc["id"],
                    "val_str": sc["weights_str"][c_idx],
                    "is_target": sc["criterion_idx"] == c_idx,
                }
                for sc in scenarios
            ],
        })

    active_scen = first_shifted if first_shifted is not None else scenarios[0]
    return {
        "cohort_stats": {
            "avg_2024_str": f"{avg_24:.2f}".replace(".", ","),
            "count_2024": len(rows_2024),
            "top10_2024": top10_24,
            "avg_2025_str": f"{avg_25:.2f}".replace(".", ","),
            "count_2025": len(rows_2025),
            "min_top10_overlap": min_overlap,
            "top10_denom": len(top10_base_codes),
        },
        "scenarios": scenarios,
        "weight_matrix_rows": weight_matrix_rows,
        "active_scenario": active_scen,
    }


def compute_next_candidate_code(existing_codes) -> str:
    """Hasilkan kode kandidat berurutan berikutnya (mis. max A107 -> A108) minimal 3 digit."""
    max_num = 0
    for raw in existing_codes or ():
        text = str(raw or "").strip().upper()
        if text.startswith("A") and text[1:].isdigit():
            max_num = max(max_num, int(text[1:]))
    return f"A{max_num + 1:03d}"


def generate_raw_template_xlsx(sample_candidates):
    """Buat file Template .xlsx berisi format input data mentah khusus Giat Ops & Tekpram."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "INPUT_DATA_MENTAH"

    headers = [
        "Kode Alternatif (Kosongkan = Otomatis)",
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
            c.get("real_npm") or c["npm"],
            c.get("real_name") or c["name"],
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
    guide_ws.append(["Kode Alternatif (Kolom A)", "Kosongkan (atau isi AUTO) untuk kandidat baru; isi kode lama (A001..) untuk ubah data", "Otomatis berurutan setelah kode terbesar di SQLite"])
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
        "Angkatan", "Satuan", "Pangkalan",
        "C1 (%)", "C2 (%)", "C3 (Poin)", "C4 (1-5)", "C5 (%)",
        "R1", "R2", "R3", "R4", "R5",
        "Skor Vi", "Skor (0-100)", "Status Shortlist"
    ]
    ws_rank.append(headers)
    hdr_fill = PatternFill(start_color="1F140E", end_color="1F140E", fill_type="solid")
    hdr_font = Font(color="FDE68A", bold=True, size=10)
    for col_idx in range(1, len(headers) + 1):
        c = ws_rank.cell(1, col_idx)
        c.fill = hdr_fill
        c.font = hdr_font

    for idx, r in enumerate(saw_rows, start=1):
        open_name = r.get("real_name") or r["name"]
        open_npm = r.get("real_npm") or r["npm"]
        rv = r.get("r", [0, 0, 0, 0, 0])
        ws_rank.append([
            idx, r["code"], open_npm, open_name, r["angkatan"], r["unit"], r.get("pangkalan", ""),
            round(float(r["c1"]), 2), round(float(r["c2"]), 2), int(r["c3"]), int(r["c4"]), round(float(r["c5"]), 2),
            round(rv[0], 4), round(rv[1], 4), round(rv[2], 4), round(rv[3], 4), round(rv[4], 4),
            round(r["vi_val"], 6), round(r["vi_val"] * 100, 2),
            "8 Besar Final" if idx <= 8 else "Di Luar 8 Besar",
        ])

    for col in ws_rank.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        ws_rank.column_dimensions[col[0].column_letter].width = min(max(max_len + 3, 12), 34)

    # Sheet 2: Data Mentah Lapangan
    ws_raw = wb.create_sheet("DATA_MENTAH_LAPANGAN")
    raw_headers = [
        "Kode", "NPM", "Nama Lengkap", "Angkatan", "Satuan",
        "Hadir Latihan (/16)", "Proker (/12)", "Delegasi Ringkasan", "Prestasi Mentah", "Poin SKU (/24)"
    ]
    ws_raw.append(raw_headers)
    for col_idx in range(1, len(raw_headers) + 1):
        c = ws_raw.cell(1, col_idx)
        c.fill = hdr_fill
        c.font = hdr_font
    for r in sorted(saw_rows, key=lambda x: x["code"]):
        ws_raw.append([
            r["code"],
            r.get("real_npm") or r["npm"],
            r.get("real_name") or r["name"],
            r["angkatan"],
            r["unit"],
            r.get("raw_hadir", 0),
            r.get("raw_proker", 0),
            r.get("raw_delegasi", {}).get("summary", ""),
            r.get("raw_prestasi", ""),
            r.get("raw_sku", 0),
        ])
    for col in ws_raw.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        ws_raw.column_dimensions[col[0].column_letter].width = min(max(max_len + 3, 12), 34)

    # Sheet 3: Bobot & Uji Konsistensi AHP
    ws_ahp = wb.create_sheet("PERHITUNGAN_AHP")
    ws_ahp.append(["Kriteria", "Bobot Prioritas (w)", "Persentase (%)"])
    for nm, w in zip(CRITERIA_FULL_NAMES, ahp_result["weights"]):
        ws_ahp.append([nm, round(w, 6), round(w * 100, 2)])
    ws_ahp.append([])
    ws_ahp.append(["Lambda Maks", round(ahp_result["lambda_max"], 6)])
    ws_ahp.append(["CI", round(ahp_result["ci"], 6)])
    ws_ahp.append(["RI (n=5)", round(ahp_result["ri"], 4)])
    ws_ahp.append(["CR", round(ahp_result["cr"], 6)])
    ws_ahp.append(["Status Konsistensi", "KONSISTEN (CR <= 0.10)" if ahp_result["is_consistent"] else "TIDAK KONSISTEN"])
    for col in ws_ahp.columns:
        ws_ahp.column_dimensions[col[0].column_letter].width = 28

    bio = BytesIO()
    wb.save(bio)
    bio.seek(0)
    return bio
