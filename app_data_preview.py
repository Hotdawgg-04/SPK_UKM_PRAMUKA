"""
Data kurasi & referensi benchmark Perhitungan_SPK_AHP_SAW_Kelompok_2_NEW BGT v2.xlsx.
Setiap baris menyimpan Data Mentah (untuk Tekpram & Giat Ops / Role 1) sekaligus
hasil konversi kriteria C1-C5 via spk_engine.convert_raw_to_criteria().
"""

from spk_engine import PRESTASI_ORDINAL_MAP, convert_raw_to_criteria

DATASET_META = {
    "total_candidates": 106,
    "putra_count": 29,
    "putri_count": 77,
    "cohort_2024": 64,
    "cohort_2025": 41,
    "cohort_2023": 1,
    "avg_2024": 48.18,
    "avg_2025": 26.68,
    "lowest_candidate": {
        "code": "A101",
        "name": "Teti Aisyah Miftahul Jannah",
        "angkatan": 2025,
        "unit": "Putri (Pi)",
        "score_100": 18.28,
        "vi": 0.1828,
    },
}

# Nilai MAX global 106 kandidat pada NEW BGT v2.xlsx
EXCEL_GLOBAL_MAX = {"c1": 93.75, "c2": 100.00, "c3": 18, "c4": 5, "c5": 100.00}

CRITERIA_METADATA = [
    {"code": "C1", "name": "Kehadiran Latihan Rutin", "category": "Benefit", "scale": "Rasio (0-100%)", "raw_rule": "Hadir / 16 × 100%", "bar_color": "#7C441E"},
    {"code": "C2", "name": "Partisipasi Proker", "category": "Benefit", "scale": "Rasio (0-100%)", "raw_rule": "Proker / 12 × 100%", "bar_color": "#9A5B2C"},
    {"code": "C3", "name": "Poin Penugasan Delegasi", "category": "Benefit", "scale": "Rasio (>= 0)", "raw_rule": "Σ(Tingkat × Bobot 1..5)", "bar_color": "#D97706"},
    {"code": "C4", "name": "Prestasi Kejuaraan", "category": "Benefit", "scale": "Ordinal (1-5)", "raw_rule": "1: Peserta s.d. 5: Juara 1", "bar_color": "#F59E0B"},
    {"code": "C5", "name": "Pemenuhan SKU", "category": "Benefit", "scale": "Rasio (0-100%)", "raw_rule": "SKU / 24 × 100%", "bar_color": "#B7753C"},
]

AHP_BENCHMARK = {
    "lambda_max": 5.0133,
    "ci": 0.0033,
    "ri": 1.1200,
    "cr": 0.0030,
    "cr_pct": "0,30%",
    "is_consistent": True,
    "max_divisors": {"C1": 93.75, "C2": 100.00, "C3": 18, "C4": 5, "C5": 100.00},
    "weights": [
        {"code": "C1", "name": "Kehadiran Latihan Rutin", "scale_short": "16x Pertemuan", "weight": 0.3683, "pct": "36,83%", "pct_short": "36,8%", "bar_color": "#7C441E", "bar_pct": 100},
        {"code": "C2", "name": "Partisipasi Program Kerja", "scale_short": "Maks 12 SK", "weight": 0.2064, "pct": "20,64%", "pct_short": "20,6%", "bar_color": "#9A5B2C", "bar_pct": 56},
        {"code": "C5", "name": "Pemenuhan SKU Pandega", "scale_short": "24 Poin Syarat", "weight": 0.2064, "pct": "20,64%", "pct_short": "20,6%", "bar_color": "#B7753C", "bar_pct": 56},
        {"code": "C3", "name": "Poin Penugasan Delegasi", "scale_short": "Surat Tugas", "weight": 0.1094, "pct": "10,94%", "pct_short": "10,9%", "bar_color": "#D97706", "bar_pct": 30},
        {"code": "C4", "name": "Prestasi Kejuaraan", "scale_short": "Piagam Lomba", "weight": 0.1094, "pct": "10,94%", "pct_short": "10,9%", "bar_color": "#F59E0B", "bar_pct": 30},
    ],
}

AHP_FRIENDLY_SLIDERS = [
    {"id": "pair_c1_c2", "left": "C1 • Kehadiran Latihan", "right": "C2 • Partisipasi Proker", "saaty_val": 2, "badge": "Latihan 2× Lebih Penting", "fill_pct": 30, "slider_pos": 7},
    {"id": "pair_c1_c3", "left": "C1 • Kehadiran Latihan", "right": "C3 • Penugasan Delegasi", "saaty_val": 3, "badge": "Latihan 3× Lebih Penting", "fill_pct": 22, "slider_pos": 6},
    {"id": "pair_c1_c4", "left": "C1 • Kehadiran Latihan", "right": "C4 • Prestasi Kejuaraan", "saaty_val": 3, "badge": "Latihan 3× Lebih Penting", "fill_pct": 22, "slider_pos": 6},
    {"id": "pair_c2_c5", "left": "C2 • Partisipasi Proker", "right": "C5 • SKU Pandega", "saaty_val": 1, "badge": "Seimbang (Sama Penting 1:1)", "fill_pct": 50, "slider_pos": 8},
]


def format_comma(val):
    return f"{float(val):.2f}".rstrip("0").rstrip(".").replace(".", ",") if float(val) % 1 != 0 else f"{int(val)},0"


def build_candidate_from_raw(
    code,
    name,
    npm,
    angkatan,
    unit,
    hadir_latihan,
    proker_diikuti,
    del_internal,
    del_univ,
    del_kwarcab,
    del_kwarda,
    del_kwarnas,
    prestasi_label,
    sku_poin,
    status="Sah & Lengkap",
    highlight="",
):
    """Bangun record kandidat lengkap dengan data mentah Tekpram/Giops sekaligus nilai C1-C5 terhitung."""
    conv = convert_raw_to_criteria(
        hadir_latihan,
        proker_diikuti,
        del_internal,
        del_univ,
        del_kwarcab,
        del_kwarda,
        del_kwarnas,
        prestasi_label,
        sku_poin,
    )
    tone_map = {
        "Sah & Lengkap": "success",
        "Duplikat NPM": "danger",
        "Perlu Verifikasi": "warning",
        "Cek Angk. '23": "warning",
    }
    pangkalan = "PANGLIMA SUDIRMAN" if unit == "Putra" else "RA KARTINI"
    del_summary_parts = []
    if int(del_internal): del_summary_parts.append(f"Int:{int(del_internal)}")
    if int(del_univ): del_summary_parts.append(f"Univ:{int(del_univ)}")
    if int(del_kwarcab): del_summary_parts.append(f"Kwc:{int(del_kwarcab)}")
    if int(del_kwarda): del_summary_parts.append(f"Kwd:{int(del_kwarda)}")
    if int(del_kwarnas): del_summary_parts.append(f"Kwn:{int(del_kwarnas)}")
    del_raw_label = ", ".join(del_summary_parts) if del_summary_parts else "0 Tugas"

    return {
        "code": code.strip().upper(),
        "name": name.strip(),
        "npm": npm.strip(),
        "angkatan": int(angkatan),
        "unit": unit,
        "unit_key": "putra" if unit == "Putra" else "putri",
        "pangkalan": pangkalan,
        "highlight": highlight or f"Latihan {format_comma(conv['c1'])}% • SKU {format_comma(conv['c5'])}%",
        # Data mentah Tekpram & Giat Ops
        "raw_hadir": int(hadir_latihan),
        "raw_proker": int(proker_diikuti),
        "raw_delegasi": {
            "internal": int(del_internal),
            "univ": int(del_univ),
            "kwarcab": int(del_kwarcab),
            "kwarda": int(del_kwarda),
            "kwarnas": int(del_kwarnas),
            "summary": del_raw_label,
        },
        "raw_prestasi": prestasi_label,
        "raw_sku": int(sku_poin),
        # Nilai kriteria hasil konversi otomatis
        "c1": conv["c1"],
        "c2": conv["c2"],
        "c3": conv["c3"],
        "c4": conv["c4"],
        "c5": conv["c5"],
        "c1_display": f"{format_comma(conv['c1'])}%",
        "c2_display": f"{format_comma(conv['c2'])}%",
        "c3_display": f"{conv['c3']} Poin",
        "c4_display": f"Ordinal {conv['c4']}",
        "c5_display": f"{format_comma(conv['c5'])}%",
        "status": status,
        "status_tone": tone_map.get(status, "warning"),
    }


# 14 Kandidat perwakilan kurasi Excel NEW BGT v2 (termasuk Top 11 + anomali + Bottom 1)
OPERATOR_CANDIDATES = [
    build_candidate_from_raw("A001", "Aditya Dwi Ferdianto", "24012010288", 2024, "Putra", 15, 11, 2, 2, 2, 0, 0, "Juara 1", 22, "Sah & Lengkap", "Latihan 93,8% • Juara 1"),
    build_candidate_from_raw("A057", "Saskya Habibah Nur Aini", "24052010093", 2024, "Putri", 13, 12, 1, 1, 2, 0, 0, "Juara 1", 22, "Sah & Lengkap", "Proker 100% • Juara 1"),
    build_candidate_from_raw("A005", "Ahmad Prasetyo Mubin", "24024010082", 2024, "Putra", 15, 11, 1, 3, 0, 0, 0, "Juara 2", 22, "Sah & Lengkap", "Latihan 93,8% • SKU 91,7%"),
    build_candidate_from_raw("A028", "Iman Lintang Waluyo", "24081010130", 2024, "Putra", 15, 12, 2, 3, 2, 0, 0, "Tidak Ada / Peserta", 22, "Sah & Lengkap", "Delegasi 14 • Proker 100%"),
    build_candidate_from_raw("A015", "Berlian Salsya Maulidiyah", "24013010160", 2024, "Putri", 14, 11, 2, 0, 2, 0, 0, "Juara 3", 24, "Sah & Lengkap", "SKU 100% • Proker 91,7%"),
    build_candidate_from_raw("A065", "Ulfaturrohmah", "24071010149", 2024, "Putri", 13, 12, 2, 2, 4, 0, 0, "Tidak Ada / Peserta", 22, "Sah & Lengkap", "Delegasi Max (18) • Proker 100%"),
    build_candidate_from_raw("A062", "Tanwirotul Fuadah", "24013010147", 2024, "Putri", 14, 10, 1, 1, 2, 0, 0, "Juara 3", 24, "Sah & Lengkap", "SKU 100% • Juara 3"),
    build_candidate_from_raw("A042", "Muhammad Rizqi Eka Naufal Saputra", "24041010054", 2024, "Putra", 14, 11, 2, 2, 2, 1, 0, "Tidak Ada / Peserta", 21, "Sah & Lengkap", "Delegasi 16 • Proker 91,7%"),
    build_candidate_from_raw("A051", "Nur Lailiyah", "24013010004", 2024, "Putri", 14, 11, 2, 1, 2, 0, 0, "Tidak Ada / Peserta", 24, "Sah & Lengkap", "SKU 100% • Proker 91,7%"),
    build_candidate_from_raw("A021", "Eagan Rainmahasin Alma'qushai", "24081010139", 2024, "Putra", 13, 10, 1, 2, 2, 1, 0, "Tidak Ada / Peserta", 23, "Sah & Lengkap", "Delegasi 15 • SKU 95,8%"),
    build_candidate_from_raw("A010", "Alfian Romadhoni", "24032010113", 2024, "Putra", 14, 2, 2, 1, 0, 0, 0, "Juara 3", 24, "Sah & Lengkap", "SKU 100% • Juara 3"),
    build_candidate_from_raw("A029", "Imaniar Shafitri", "24042010098", 2024, "Putri", 3, 2, 1, 1, 0, 0, 0, "Juara 1", 23, "Duplikat NPM", "Juara 1 • Cek Duplikat NPM"),
    build_candidate_from_raw("A052", "Nur Lissa Lilin Syafaroh Anwar", "23011010111", 2023, "Putri", 2, 1, 0, 1, 0, 0, 0, "Tidak Ada / Peserta", 19, "Cek Angk. '23", "Cek Kelayakan Angkatan '23"),
    build_candidate_from_raw("A101", "Teti Aisyah Miftahul Jannah", "25011010095", 2025, "Putri", 0, 0, 1, 0, 0, 0, 0, "Tidak Ada / Peserta", 18, "Sah & Lengkap", "SKU 75% (Pembanding Terendah)"),
]

SENSITIVITY_SCENARIOS = [
    {"id": "S0", "pill": "Dasar (SAH)", "name": "S0 (Referensi SAH)", "change": "Bobot AHP Normal (CR 0,30%)", "rank1": "A001 Aditya Dwi F.", "changed": "Dasar", "top3": "3 / 3", "top10": "10 / 10 Stabil", "highlight": False, "alert": "Kondisi dasar: A001 Aditya Dwi Ferdianto menempati Peringkat #1 (92,91), disusul A057 Saskya Habibah (87,90)."},
    {"id": "S1", "pill": "S1: Latihan -8%", "name": "S1 (C1 Latihan -0,08)", "change": "Latihan 36,8% → 28,8%", "rank1": "A001 Aditya Dwi F.", "changed": "Tidak", "top3": "3 / 3", "top10": "10 / 10 Stabil", "highlight": False, "alert": "Penurunan bobot C1 Latihan sebesar 8% mempertahankan A001 sebagai Peringkat #1 dan Top-10 tetap 10/10 sama."},
    {"id": "S2", "pill": "S2: Latihan +8%", "name": "S2 (C1 Latihan +0,08)", "change": "Latihan 36,8% → 44,8%", "rank1": "A001 Aditya Dwi F.", "changed": "Tidak", "top3": "2 / 3", "top10": "10 / 10 Stabil", "highlight": False, "alert": "Kenaikan bobot C1 Latihan memperkuat kandidat dengan absensi 93,75%; Top-10 tetap 10/10 stabil."},
    {"id": "S3", "pill": "S3: Proker -8%", "name": "S3 (C2 Proker -0,08)", "change": "Proker 20,6% → 12,6%", "rank1": "A001 Aditya Dwi F.", "changed": "Tidak", "top3": "3 / 3", "top10": "10 / 10 Stabil", "highlight": False, "alert": "Penurunan bobot C2 Proker sebesar 8% tidak mengubah Peringkat #1 maupun daftar Top-10."},
    {"id": "S6", "pill": "S6: Delegasi +8%", "name": "S6 (C3 Delegasi +0,08)", "change": "Delegasi 10,9% → 18,9%", "rank1": "A001 Aditya Dwi F.", "changed": "Tidak", "top3": "1 / 3", "top10": "10 / 10 Stabil", "highlight": False, "alert": "Kenaikan bobot C3 Delegasi mengangkat kandidat aktif delegasi ke 3 besar, namun A001 tetap #1 dan Top-10 tetap stabil."},
    {"id": "S7", "pill": "S7: Prestasi -8% (Aktif)", "name": "S7 (C4 Prestasi -0,08)", "change": "Prestasi 10,9% → 2,9%", "rank1": "A028 Iman Lintang W.", "changed": "YA (Geser)", "top3": "1 / 3", "top10": "10 / 10 Stabil", "highlight": True, "alert": "Temuan Skenario S7 (Bobot C4 Prestasi -0,08): Rank #1 bergeser dari A001 Aditya (92,28) menjadi A028 Iman Lintang Waluyo (93,12). Namun seluruh isi Top-10 tetap sama!"},
    {"id": "S10", "pill": "S10: SKU +8%", "name": "S10 (C5 SKU +0,08)", "change": "SKU Pandega 20,6% → 28,6%", "rank1": "A001 Aditya Dwi F.", "changed": "Tidak", "top3": "3 / 3", "top10": "10 / 10 Stabil", "highlight": False, "alert": "Penambahan bobot C5 SKU 8% menjaga stabilitas penuh pada Top-3 (3/3) dan Top-10 (10/10)."},
]
