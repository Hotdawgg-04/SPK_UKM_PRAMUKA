"""
Data pratinjau Frontend yang dikurasi selaras dengan Golden Benchmark
Perhitungan_SPK_AHP_SAW_Kelompok_2_NEW BGT v2.xlsx & PRD v2.0.
Pada fase Backend berikutnya, modul ini akan digantikan oleh pembacaan SQLite + OpenPyXL.
"""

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

AHP_BENCHMARK = {
    "lambda_max": 5.0133,
    "ci": 0.0033,
    "ri": 1.1200,
    "cr": 0.0030,
    "cr_pct": "0,30%",
    "is_consistent": True,
    "max_divisors": {"C1": 93.75, "C2": 100.00, "C3": 18, "C4": 5, "C5": 100.00},
    "weights": [
        {
            "code": "C1",
            "name": "Kehadiran Latihan Rutin",
            "scale_short": "16x Pertemuan",
            "weight": 0.3683,
            "pct": "36,83%",
            "pct_short": "36,8%",
            "bar_color": "#7C441E",
            "bar_pct": 100,
            "norm_row": ["0,3750", "0,4000", "0,3333", "0,3333", "0,4000"],
            "weighted_sum": "1,8506",
            "cv": "5,0241",
        },
        {
            "code": "C2",
            "name": "Partisipasi Program Kerja",
            "scale_short": "Maks 12 SK",
            "weight": 0.2064,
            "pct": "20,64%",
            "pct_short": "20,6%",
            "bar_color": "#9A5B2C",
            "bar_pct": 56,
            "norm_row": ["0,1875", "0,2000", "0,2222", "0,2222", "0,2000"],
            "weighted_sum": "1,0347",
            "cv": "5,0135",
        },
        {
            "code": "C5",
            "name": "Pemenuhan SKU Pandega",
            "scale_short": "24 Poin Syarat",
            "weight": 0.2064,
            "pct": "20,64%",
            "pct_short": "20,6%",
            "bar_color": "#B7753C",
            "bar_pct": 56,
            "norm_row": ["0,1875", "0,2000", "0,2222", "0,2222", "0,2000"],
            "weighted_sum": "1,0347",
            "cv": "5,0135",
        },
        {
            "code": "C3",
            "name": "Poin Penugasan Delegasi",
            "scale_short": "Surat Tugas",
            "weight": 0.1094,
            "pct": "10,94%",
            "pct_short": "10,9%",
            "bar_color": "#D97706",
            "bar_pct": 30,
            "norm_row": ["0,1250", "0,1000", "0,1111", "0,1111", "0,1000"],
            "weighted_sum": "0,5481",
            "cv": "5,0076",
        },
        {
            "code": "C4",
            "name": "Prestasi Kejuaraan",
            "scale_short": "Piagam Lomba",
            "weight": 0.1094,
            "pct": "10,94%",
            "pct_short": "10,9%",
            "bar_color": "#F59E0B",
            "bar_pct": 30,
            "norm_row": ["0,1250", "0,1000", "0,1111", "0,1111", "0,1000"],
            "weighted_sum": "0,5481",
            "cv": "5,0076",
        },
    ],
}

# Urutan C1..C5 untuk matriks 5x5 di Menu Audit
AHP_MATRIX_ROWS = [
    {"code": "C1 Latihan", "norm": ["0,3750", "0,4000", "0,3333", "0,3333", "0,4000"], "w": "0,3683"},
    {"code": "C2 Proker", "norm": ["0,1875", "0,2000", "0,2222", "0,2222", "0,2000"], "w": "0,2064"},
    {"code": "C3 Delegasi", "norm": ["0,1250", "0,1000", "0,1111", "0,1111", "0,1000"], "w": "0,1094"},
    {"code": "C4 Prestasi", "norm": ["0,1250", "0,1000", "0,1111", "0,1111", "0,1000"], "w": "0,1094"},
    {"code": "C5 SKU", "norm": ["0,1875", "0,2000", "0,2222", "0,2222", "0,2000"], "w": "0,2064"},
]

# Pasangan kunci mode ramah user pada Screen 04 AHP
AHP_FRIENDLY_SLIDERS = [
    {
        "id": "pair_c1_c2",
        "left": "C1 • Kehadiran Latihan",
        "right": "C2 • Partisipasi Proker",
        "saaty_val": 2,
        "badge": "Latihan 2× Lebih Penting",
        "fill_pct": 30,
        "slider_pos": 7,
    },
    {
        "id": "pair_c1_c3",
        "left": "C1 • Kehadiran Latihan",
        "right": "C3 • Penugasan Delegasi",
        "saaty_val": 3,
        "badge": "Latihan 3× Lebih Penting",
        "fill_pct": 22,
        "slider_pos": 6,
    },
    {
        "id": "pair_c1_c4",
        "left": "C1 • Kehadiran Latihan",
        "right": "C4 • Prestasi Kejuaraan",
        "saaty_val": 3,
        "badge": "Latihan 3× Lebih Penting",
        "fill_pct": 22,
        "slider_pos": 6,
    },
    {
        "id": "pair_c2_c5",
        "left": "C2 • Partisipasi Proker",
        "right": "C5 • SKU Pandega",
        "saaty_val": 1,
        "badge": "Seimbang (Sama Penting 1:1)",
        "fill_pct": 50,
        "slider_pos": 8,
    },
]

# Data validasi & CRUD Operator Data (Screen 02)
def format_comma(val):
    return f"{float(val):.2f}".rstrip("0").rstrip(".").replace(".", ",") if float(val) % 1 != 0 else f"{int(val)},0"


def build_candidate_record(code, name, npm, angkatan, unit, c1, c2, c3, c4, c5, status="Sah & Lengkap"):
    c1_f = round(float(c1), 2)
    c2_f = round(float(c2), 2)
    c3_i = int(float(c3))
    c4_i = int(float(c4))
    c5_f = round(float(c5), 2)
    pangkalan = "PANGLIMA SUDIRMAN" if unit == "Putra" else "RA KARTINI"
    tone_map = {
        "Sah & Lengkap": "success",
        "Duplikat NPM": "danger",
        "Perlu Verifikasi": "warning",
        "Cek Angk. '23": "warning",
    }
    return {
        "code": code.strip().upper(),
        "name": name.strip(),
        "npm": npm.strip(),
        "angkatan": int(angkatan),
        "unit": unit,
        "pangkalan": pangkalan,
        "c1": c1_f,
        "c2": c2_f,
        "c3": c3_i,
        "c4": c4_i,
        "c5": c5_f,
        "c1_display": f"{format_comma(c1_f)}%",
        "c2_display": f"{format_comma(c2_f)}%",
        "c3_display": f"{c3_i} Tugas",
        "c4_display": f"Poin {c4_i}",
        "c5_display": f"{format_comma(c5_f)}%",
        "status": status,
        "status_tone": tone_map.get(status, "warning"),
    }


OPERATOR_CANDIDATES = [
    build_candidate_record("A001", "Aditya Dwi Ferdianto", "24012010288", 2024, "Putra", 93.75, 91.67, 12, 5, 91.67, "Sah & Lengkap"),
    build_candidate_record("A057", "Saskya Habibah Nur Aini", "24052010093", 2024, "Putri", 81.25, 100.0, 9, 5, 91.67, "Sah & Lengkap"),
    build_candidate_record("A028", "Iman Lintang Waluyo", "24081010130", 2024, "Putra", 93.75, 100.0, 14, 1, 91.67, "Sah & Lengkap"),
    build_candidate_record("A029", "Imaniar Shafitri", "24042010098", 2024, "Putri", 75.0, 85.0, 6, 2, 75.0, "Duplikat NPM"),
    build_candidate_record("A052", "Nur Lissa Lilin S. A.", "23041010001", 2023, "Putri", 62.5, 70.0, 4, 1, 66.7, "Cek Angk. '23"),
    build_candidate_record("A065", "Ulfaturrohmah", "24032010045", 2024, "Putri", 87.5, 92.0, 14, 3, 91.7, "Sah & Lengkap"),
    build_candidate_record("A101", "Teti Aisyah Miftahul J.", "25011010095", 2025, "Putri", 0.0, 0.0, 1, 1, 75.0, "Sah & Lengkap"),
]

# Kandidat terkurasi dengan angka SAW & Breakdown eksak sesuai Excel NEW BGT v2
SAW_RANKED_CANDIDATES = [
    {
        "rank": 1,
        "code": "A001",
        "name": "Aditya Dwi Ferdianto",
        "angkatan": 2024,
        "unit": "Putra (Pa)",
        "unit_key": "putra",
        "pangkalan": "Panglima Sudirman",
        "highlight": "Latihan 93,8% • Juara 1",
        "score_100": "92,91",
        "vi": "0,9291",
        "vi_num": 0.9291,
        "formula_sum": "36,83 + 18,92 + 18,92 + 10,94 + 7,30 = 92,91 (0,9291)",
        "breakdown": [
            {"label": "C1 • Kehadiran Latihan", "raw": "93,75% (Maks 93,75%)", "r_disp": "1,0000", "math": "R=1,000 × 36,83%", "wr": "0,3683", "pt": "+36,83", "pct": 100, "color": "#7C441E"},
            {"label": "C2 • Partisipasi Proker", "raw": "91,67% (Maks 100%)", "r_disp": "0,9167", "math": "R=0,917 × 20,64%", "wr": "0,1892", "pt": "+18,92", "pct": 52, "color": "#9A5B2C"},
            {"label": "C5 • SKU Pandega", "raw": "91,67% (Maks 100%)", "r_disp": "0,9167", "math": "R=0,917 × 20,64%", "wr": "0,1892", "pt": "+18,92", "pct": 52, "color": "#B7753C"},
            {"label": "C4 • Prestasi Kejuaraan", "raw": "5 Poin (Maks 5 Poin)", "r_disp": "1,0000", "math": "R=1,000 × 10,94%", "wr": "0,1094", "pt": "+10,94", "pct": 30, "color": "#D97706"},
            {"label": "C3 • Penugasan Delegasi", "raw": "12 Tugas (Maks 18)", "r_disp": "0,6667", "math": "R=0,667 × 10,94%", "wr": "0,0730", "pt": "+7,30", "pct": 21, "color": "#F59E0B"},
        ],
    },
    {
        "rank": 2,
        "code": "A057",
        "name": "Saskya Habibah N. A.",
        "angkatan": 2024,
        "unit": "Putri (Pi)",
        "unit_key": "putri",
        "pangkalan": "RA Kartini",
        "highlight": "Proker 100% • Juara 1",
        "score_100": "87,90",
        "vi": "0,8790",
        "vi_num": 0.8790,
        "formula_sum": "31,92 + 20,64 + 18,92 + 10,94 + 5,47 = 87,90 (0,8790)",
        "breakdown": [
            {"label": "C1 • Kehadiran Latihan", "raw": "81,25% (Maks 93,75%)", "r_disp": "0,8667", "math": "R=0,867 × 36,83%", "wr": "0,3192", "pt": "+31,92", "pct": 87, "color": "#7C441E"},
            {"label": "C2 • Partisipasi Proker", "raw": "100% (Maks 100%)", "r_disp": "1,0000", "math": "R=1,000 × 20,64%", "wr": "0,2064", "pt": "+20,64", "pct": 56, "color": "#9A5B2C"},
            {"label": "C5 • SKU Pandega", "raw": "91,67% (Maks 100%)", "r_disp": "0,9167", "math": "R=0,917 × 20,64%", "wr": "0,1892", "pt": "+18,92", "pct": 52, "color": "#B7753C"},
            {"label": "C4 • Prestasi Kejuaraan", "raw": "5 Poin (Maks 5 Poin)", "r_disp": "1,0000", "math": "R=1,000 × 10,94%", "wr": "0,1094", "pt": "+10,94", "pct": 30, "color": "#D97706"},
            {"label": "C3 • Penugasan Delegasi", "raw": "9 Tugas (Maks 18)", "r_disp": "0,5000", "math": "R=0,500 × 10,94%", "wr": "0,0547", "pt": "+5,47", "pct": 16, "color": "#F59E0B"},
        ],
    },
    {
        "rank": 3,
        "code": "A005",
        "name": "Ahmad Prasetyo M.",
        "angkatan": 2024,
        "unit": "Putra (Pa)",
        "unit_key": "putra",
        "pangkalan": "Panglima Sudirman",
        "highlight": "Latihan 93,8% • SKU 91,7%",
        "score_100": "87,68",
        "vi": "0,8768",
        "vi_num": 0.8768,
        "formula_sum": "36,83 + 18,92 + 18,92 + 8,76 + 4,26 = 87,68 (0,8768)",
        "breakdown": [
            {"label": "C1 • Kehadiran Latihan", "raw": "93,75% (Maks 93,75%)", "r_disp": "1,0000", "math": "R=1,000 × 36,83%", "wr": "0,3683", "pt": "+36,83", "pct": 100, "color": "#7C441E"},
            {"label": "C2 • Partisipasi Proker", "raw": "91,67% (Maks 100%)", "r_disp": "0,9167", "math": "R=0,917 × 20,64%", "wr": "0,1892", "pt": "+18,92", "pct": 52, "color": "#9A5B2C"},
            {"label": "C5 • SKU Pandega", "raw": "91,67% (Maks 100%)", "r_disp": "0,9167", "math": "R=0,917 × 20,64%", "wr": "0,1892", "pt": "+18,92", "pct": 52, "color": "#B7753C"},
            {"label": "C4 • Prestasi Kejuaraan", "raw": "4 Poin (Maks 5 Poin)", "r_disp": "0,8000", "math": "R=0,800 × 10,94%", "wr": "0,0876", "pt": "+8,76", "pct": 24, "color": "#D97706"},
            {"label": "C3 • Penugasan Delegasi", "raw": "7 Tugas (Maks 18)", "r_disp": "0,3889", "math": "R=0,389 × 10,94%", "wr": "0,0426", "pt": "+4,26", "pct": 13, "color": "#F59E0B"},
        ],
    },
    {
        "rank": 4,
        "code": "A028",
        "name": "Iman Lintang Waluyo",
        "angkatan": 2024,
        "unit": "Putra (Pa)",
        "unit_key": "putra",
        "pangkalan": "Panglima Sudirman",
        "highlight": "Delegasi 14 • Proker 100%",
        "score_100": "87,09",
        "vi": "0,8709",
        "vi_num": 0.8709,
        "formula_sum": "36,83 + 20,64 + 18,92 + 8,51 + 2,19 = 87,09 (0,8709)",
        "breakdown": [
            {"label": "C1 • Kehadiran Latihan", "raw": "93,75% (Maks 93,75%)", "r_disp": "1,0000", "math": "R=1,000 × 36,83%", "wr": "0,3683", "pt": "+36,83", "pct": 100, "color": "#7C441E"},
            {"label": "C2 • Partisipasi Proker", "raw": "100% (Maks 100%)", "r_disp": "1,0000", "math": "R=1,000 × 20,64%", "wr": "0,2064", "pt": "+20,64", "pct": 56, "color": "#9A5B2C"},
            {"label": "C5 • SKU Pandega", "raw": "91,67% (Maks 100%)", "r_disp": "0,9167", "math": "R=0,917 × 20,64%", "wr": "0,1892", "pt": "+18,92", "pct": 52, "color": "#B7753C"},
            {"label": "C3 • Penugasan Delegasi", "raw": "14 Tugas (Maks 18)", "r_disp": "0,7778", "math": "R=0,778 × 10,94%", "wr": "0,0851", "pt": "+8,51", "pct": 24, "color": "#F59E0B"},
            {"label": "C4 • Prestasi Kejuaraan", "raw": "1 Poin (Maks 5 Poin)", "r_disp": "0,2000", "math": "R=0,200 × 10,94%", "wr": "0,0219", "pt": "+2,19", "pct": 8, "color": "#D97706"},
        ],
    },
    {
        "rank": 5,
        "code": "A015",
        "name": "Berlian Salsya M.",
        "angkatan": 2024,
        "unit": "Putri (Pi)",
        "unit_key": "putri",
        "pangkalan": "RA Kartini",
        "highlight": "SKU 100% • Proker 91,7%",
        "score_100": "85,37",
        "vi": "0,8537",
        "vi_num": 0.8537,
        "formula_sum": "34,38 + 20,64 + 18,92 + 6,57 + 4,86 = 85,37 (0,8537)",
        "breakdown": [
            {"label": "C1 • Kehadiran Latihan", "raw": "87,50% (Maks 93,75%)", "r_disp": "0,9333", "math": "R=0,933 × 36,83%", "wr": "0,3438", "pt": "+34,38", "pct": 93, "color": "#7C441E"},
            {"label": "C5 • SKU Pandega", "raw": "100% (Maks 100%)", "r_disp": "1,0000", "math": "R=1,000 × 20,64%", "wr": "0,2064", "pt": "+20,64", "pct": 56, "color": "#B7753C"},
            {"label": "C2 • Partisipasi Proker", "raw": "91,67% (Maks 100%)", "r_disp": "0,9167", "math": "R=0,917 × 20,64%", "wr": "0,1892", "pt": "+18,92", "pct": 52, "color": "#9A5B2C"},
            {"label": "C4 • Prestasi Kejuaraan", "raw": "3 Poin (Maks 5 Poin)", "r_disp": "0,6000", "math": "R=0,600 × 10,94%", "wr": "0,0657", "pt": "+6,57", "pct": 18, "color": "#D97706"},
            {"label": "C3 • Penugasan Delegasi", "raw": "8 Tugas (Maks 18)", "r_disp": "0,4444", "math": "R=0,444 × 10,94%", "wr": "0,0486", "pt": "+4,86", "pct": 14, "color": "#F59E0B"},
        ],
    },
    {
        "rank": 6,
        "code": "A065",
        "name": "Ulfaturrohmah",
        "angkatan": 2024,
        "unit": "Putri (Pi)",
        "unit_key": "putri",
        "pangkalan": "RA Kartini",
        "highlight": "Konsisten 5 Kriteria",
        "score_100": "84,61",
        "vi": "0,8461",
        "vi_num": 0.8461,
        "formula_sum": "34,38 + 18,92 + 18,92 + 6,57 + 5,82 = 84,61 (0,8461)",
        "breakdown": [
            {"label": "C1 • Kehadiran Latihan", "raw": "87,50% (Maks 93,75%)", "r_disp": "0,9333", "math": "R=0,933 × 36,83%", "wr": "0,3438", "pt": "+34,38", "pct": 93, "color": "#7C441E"},
            {"label": "C2 • Partisipasi Proker", "raw": "91,67% (Maks 100%)", "r_disp": "0,9167", "math": "R=0,917 × 20,64%", "wr": "0,1892", "pt": "+18,92", "pct": 52, "color": "#9A5B2C"},
            {"label": "C5 • SKU Pandega", "raw": "91,67% (Maks 100%)", "r_disp": "0,9167", "math": "R=0,917 × 20,64%", "wr": "0,1892", "pt": "+18,92", "pct": 52, "color": "#B7753C"},
            {"label": "C4 • Prestasi Kejuaraan", "raw": "3 Poin (Maks 5 Poin)", "r_disp": "0,6000", "math": "R=0,600 × 10,94%", "wr": "0,0657", "pt": "+6,57", "pct": 18, "color": "#D97706"},
            {"label": "C3 • Penugasan Delegasi", "raw": "9–10 Tugas (Maks 18)", "r_disp": "0,5320", "math": "R=0,532 × 10,94%", "wr": "0,0582", "pt": "+5,82", "pct": 16, "color": "#F59E0B"},
        ],
    },
]

# Baris SAW Audit termasuk Top 5 + Bottom 1 (#106) sesuai Excel NEW BGT v2
SAW_AUDIT_TRACE = [
    {"code": "A001 • Aditya Dwi F.", "c1": "1,0000 → 0,3683", "c2": "0,9167 → 0,1892", "c3": "0,6667 → 0,0730", "c4": "1,0000 → 0,1094", "c5": "0,9167 → 0,1892", "vi": "0,9291", "rank": "#1", "tone": "gold"},
    {"code": "A057 • Saskya Habibah", "c1": "0,8667 → 0,3192", "c2": "1,0000 → 0,2064", "c3": "0,5000 → 0,0547", "c4": "1,0000 → 0,1094", "c5": "0,9167 → 0,1892", "vi": "0,8790", "rank": "#2", "tone": "neutral"},
    {"code": "A005 • Ahmad Prasetyo", "c1": "1,0000 → 0,3683", "c2": "0,9167 → 0,1892", "c3": "0,3889 → 0,0426", "c4": "0,8000 → 0,0876", "c5": "0,9167 → 0,1892", "vi": "0,8768", "rank": "#3", "tone": "neutral"},
    {"code": "A028 • Iman Lintang W.", "c1": "1,0000 → 0,3683", "c2": "1,0000 → 0,2064", "c3": "0,7778 → 0,0851", "c4": "0,2000 → 0,0219", "c5": "0,9167 → 0,1892", "vi": "0,8709", "rank": "#4", "tone": "neutral"},
    {"code": "A015 • Berlian Salsya", "c1": "0,9333 → 0,3438", "c2": "0,9167 → 0,1892", "c3": "0,4444 → 0,0486", "c4": "0,6000 → 0,0657", "c5": "1,0000 → 0,2064", "vi": "0,8537", "rank": "#5", "tone": "neutral"},
    {"code": "A101 • Teti Aisyah M. J.", "c1": "0,0000 → 0,0000", "c2": "0,0000 → 0,0000", "c3": "0,0556 → 0,0061", "c4": "0,2000 → 0,0219", "c5": "0,7500 → 0,1548", "vi": "0,1828", "rank": "#106", "tone": "danger"},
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

PLOTTING_PUTRA = [
    {"rank_unit": "#1 Pa", "code": "A001", "name": "Aditya Dwi Ferdianto", "global_rank": "Rank Umum #1", "score": "92,91", "is_top4": True},
    {"rank_unit": "#2 Pa", "code": "A005", "name": "Ahmad Prasetyo Mubin", "global_rank": "Rank Umum #3", "score": "87,68", "is_top4": True},
    {"rank_unit": "#3 Pa", "code": "A028", "name": "Iman Lintang Waluyo", "global_rank": "Rank Umum #4 (Sensitif S7)", "score": "87,09", "is_top4": True},
    {"rank_unit": "#4 Pa", "code": "A042", "name": "Muhammad Rizqi Eka N. S.", "global_rank": "Rank Umum #8", "score": "83,27", "is_top4": True},
    {"rank_unit": "#5 Pa", "code": "A021", "name": "Eagan Rainmahasin A.", "global_rank": "Rank Umum #10", "score": "80,21", "is_top4": False},
    {"rank_unit": "#6 Pa", "code": "A010", "name": "Alfian Romadhoni", "global_rank": "Rank Umum #11", "score": "67,46", "is_top4": False},
]

PLOTTING_PUTRI = [
    {"rank_unit": "#1 Pi", "code": "A057", "name": "Saskya Habibah Nur Aini", "global_rank": "Rank Umum #2", "score": "87,90", "is_top4": True},
    {"rank_unit": "#2 Pi", "code": "A015", "name": "Berlian Salsya Maulidiyah", "global_rank": "Rank Umum #5", "score": "85,37", "is_top4": True},
    {"rank_unit": "#3 Pi", "code": "A065", "name": "Ulfaturrohmah", "global_rank": "Rank Umum #6", "score": "84,61", "is_top4": True},
    {"rank_unit": "#4 Pi", "code": "A062", "name": "Tanwirotul Fuadah", "global_rank": "Rank Umum #7", "score": "84,25", "is_top4": True},
    {"rank_unit": "#5 Pi", "code": "A051", "name": "Nur Lailiyah", "global_rank": "Rank Umum #9", "score": "82,20", "is_top4": False},
    {"rank_unit": "#6 Pi", "code": "A008", "name": "Aisyah Kholifatur R.", "global_rank": "Rank Umum #13", "score": "63,31", "is_top4": False},
]
