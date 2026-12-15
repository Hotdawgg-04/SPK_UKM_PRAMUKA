"""
Layanan OpenPyXL Parser, Importer, & Database Seeder (excel_service.py):
- Mengekstrak 106 kandidat lengkap (data mentah + pangkalan + C1..C5) dari workbook kelompok
  atau bundled JSON fallback (data/seed_106_candidates.json) agar portabel saat di-clone dari GitHub.
- Mendukung unggah/impor Excel (.xlsx) oleh Role 1 baik dari format Template Data Mentah
  (INPUT_DATA_MENTAH) maupun workbook kelompok (MATRIKS KEPUTUSAN).
- Mendeteksi otomatis anomali (mis. NPM ganda 24042010098 A029 & A031 atau angkatan 2023 A052) menjadi status 'Perlu Verifikasi'.
"""

from collections import Counter
from datetime import datetime, timezone
import json
import os
import warnings
import openpyxl
from sqlalchemy import inspect as sa_inspect, text

from models import (
    AhpComparison,
    AhpSession,
    Alternative,
    Criterion,
    PrivacySetting,
    User,
    db,
)
from spk_engine import (
    ORDINAL_TO_PRESTASI_LABEL,
    PRESTASI_ORDINAL_MAP,
    build_pairwise_from_sliders,
    compute_ahp_matrix,
    compute_next_candidate_code,
    convert_raw_to_criteria,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_GROUP_XLSX = os.path.abspath(
    os.path.join(BASE_DIR, "..", "Perhitungan_SPK_AHP_SAW_Kelompok_2_NEW BGT v2.xlsx")
)
BUNDLED_SEED_JSON = os.path.join(BASE_DIR, "data", "seed_106_candidates.json")

FIXED_CRITERIA_SEED = [
    {"code": "C1", "name": "Kehadiran Latihan Rutin", "type": "Benefit", "scale_label": "Rasio (0-100%)", "raw_rule": "Hadir / 16 × 100%", "bar_color": "#7C441E", "default_weight": 0.36833333333333335},
    {"code": "C2", "name": "Partisipasi Proker", "type": "Benefit", "scale_label": "Rasio (0-100%)", "raw_rule": "Proker / 12 × 100%", "bar_color": "#9A5B2C", "default_weight": 0.2063888888888889},
    {"code": "C3", "name": "Poin Penugasan Delegasi", "type": "Benefit", "scale_label": "Rasio (>= 0)", "raw_rule": "Σ(Tingkat × Bobot 1..5)", "bar_color": "#D97706", "default_weight": 0.10944444444444446},
    {"code": "C4", "name": "Prestasi Kejuaraan", "type": "Benefit", "scale_label": "Ordinal (1-5)", "raw_rule": "1: Peserta s.d. 5: Juara 1", "bar_color": "#F59E0B", "default_weight": 0.10944444444444446},
    {"code": "C5", "name": "Pemenuhan SKU", "type": "Benefit", "scale_label": "Rasio (0-100%)", "raw_rule": "SKU / 24 × 100%", "bar_color": "#B7753C", "default_weight": 0.2063888888888889},
]


def _norm_name(text: str) -> str:
    return " ".join(str(text or "").strip().lower().split())


def _decompose_c3_points(target_c3: int):
    """Dekomposisi deterministik poin C3 ke (internal, univ, kwarcab, kwarda, kwarnas) bila sheet delegasi tidak disertakan."""
    rem = max(0, int(target_c3))
    kwc = rem // 3
    rem = rem % 3
    univ = rem // 2
    internal = rem % 2
    return internal, univ, kwc, 0, 0


def parse_group_excel_workbook(source):
    """
    Ekstrak seluruh kandidat dari workbook berformat MATRIKS KEPUTUSAN
    (+ pengayaan opsional ANGGOTA AKTIF 24-25, GAP PEMENUHAN SKU, PENUGASAN DELEGASI).
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        wb = openpyxl.load_workbook(source, data_only=True, read_only=True)

    try:
        if "MATRIKS KEPUTUSAN" not in wb.sheetnames:
            raise ValueError("Sheet 'MATRIKS KEPUTUSAN' tidak ditemukan pada file Excel.")

        bio_map = {}
        if "GAP PEMENUHAN SKU" in wb.sheetnames:
            for r in wb["GAP PEMENUHAN SKU"].iter_rows(min_row=3, values_only=True):
                if r and len(r) >= 7 and r[2]:
                    nm = _norm_name(r[2])
                    npm = str(r[6] or "").strip()
                    pk = str(r[3] or "").strip().upper()
                    if pk in ("PANGLIMA SUDIRMAN", "RA KARTINI"):
                        bio_map[(nm, npm)] = (pk, str(r[4] or "").strip(), str(r[5] or "").strip())
                        bio_map[nm] = bio_map[(nm, npm)]

        if "ANGGOTA AKTIF 24-25" in wb.sheetnames:
            for r in wb["ANGGOTA AKTIF 24-25"].iter_rows(min_row=2, values_only=True):
                if r and len(r) >= 6 and r[1] and str(r[1]).strip().lower() != "nama":
                    nm = _norm_name(r[1])
                    pk = str(r[2] or "").strip().upper()
                    jur = str(r[3] or "").strip()
                    fak = str(r[4] or "").strip()
                    npm = str(r[5] or "").strip()
                    if pk in ("PANGLIMA SUDIRMAN", "RA KARTINI"):
                        bio_map[(nm, npm)] = (pk, jur, fak)
                        bio_map[nm] = (pk, jur, fak)

        del_counts = {}
        if "PENUGASAN DELEGASI" in wb.sheetnames:
            for r in wb["PENUGASAN DELEGASI"].iter_rows(min_row=6, values_only=True):
                if r and len(r) >= 7 and r[0] and r[2] and isinstance(r[6], (int, float)):
                    npm = str(r[0]).strip()
                    nm = _norm_name(r[2])
                    pt = int(round(float(r[6])))
                    if pt in (1, 2, 3, 4, 5):
                        key = (nm, npm)
                        del_counts.setdefault(key, {1: 0, 2: 0, 3: 0, 4: 0, 5: 0})
                        del_counts[key][pt] += 1

        records = []
        for r in wb["MATRIKS KEPUTUSAN"].iter_rows(min_row=2, values_only=True):
            if not r or not r[0]:
                continue
            code = str(r[0]).strip().upper()
            if not code.startswith("A"):
                continue
            npm = str(r[1] or "").strip()
            name = str(r[2] or "").strip()
            angkatan = int(r[3]) if r[3] is not None else 2024
            c1_xl = float(r[4] or 0.0)
            c2_xl = float(r[5] or 0.0)
            c3_xl = int(round(float(r[6] or 0)))
            c4_xl = max(1, min(5, int(round(float(r[7] or 1)))))
            c5_xl = float(r[8] or 0.0)

            nm = _norm_name(name)
            pk, jur, fak = bio_map.get((nm, npm), bio_map.get(nm, ("RA KARTINI", "", "")))
            gender_group = "Putra" if pk == "PANGLIMA SUDIRMAN" else "Putri"

            raw_hadir = max(0, min(16, int(round(c1_xl * 16.0 / 100.0))))
            raw_proker = max(0, min(12, int(round(c2_xl * 12.0 / 100.0))))
            raw_sku = max(0, min(24, int(round(c5_xl * 24.0 / 100.0))))
            raw_prestasi = ORDINAL_TO_PRESTASI_LABEL.get(c4_xl, "Tidak Ada / Peserta")

            dmap = del_counts.get((nm, npm))
            if dmap is None:
                same_nm = [v for (k_nm, _), v in del_counts.items() if k_nm == nm]
                dmap = same_nm[0] if len(same_nm) == 1 else None

            if dmap and (dmap[1] * 1 + dmap[2] * 2 + dmap[3] * 3 + dmap[4] * 4 + dmap[5] * 5) == c3_xl:
                d1, d2, d3, d4, d5 = dmap[1], dmap[2], dmap[3], dmap[4], dmap[5]
            else:
                d1, d2, d3, d4, d5 = _decompose_c3_points(c3_xl)

            jabatan_group = "Pengurus" if raw_proker >= 6 else "Anggota Biasa"
            conv = convert_raw_to_criteria(raw_hadir, raw_proker, d1, d2, d3, d4, d5, raw_prestasi, raw_sku)

            records.append({
                "code": code,
                "npm": npm,
                "name": name,
                "angkatan": angkatan,
                "pangkalan": pk,
                "gender_group": gender_group,
                "jurusan": jur,
                "fakultas": fak,
                "jabatan_group": jabatan_group,
                "raw_hadir": raw_hadir,
                "raw_proker": raw_proker,
                "del_internal": d1,
                "del_univ": d2,
                "del_kwarcab": d3,
                "del_kwarda": d4,
                "del_kwarnas": d5,
                "raw_prestasi": raw_prestasi,
                "raw_sku": raw_sku,
                "c1": conv["c1"],
                "c2": conv["c2"],
                "c3": conv["c3"],
                "c4": conv["c4"],
                "c5": conv["c5"],
            })
        return records
    finally:
        wb.close()


def parse_raw_template_workbook(source, existing_codes=None):
    """
    Parse file Excel unggahan Tekpram & Giat Ops berformat INPUT_DATA_MENTAH (14 kolom).
    Opsi A: Kode Alternatif boleh dikosongkan (atau 'AUTO') untuk penomoran otomatis berurutan.
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        wb = openpyxl.load_workbook(source, data_only=True, read_only=True)

    try:
        ws = wb["INPUT_DATA_MENTAH"] if "INPUT_DATA_MENTAH" in wb.sheetnames else wb.active
        raw_rows = []
        explicit_codes = set()
        for row_idx, r in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not r or all(cell is None or str(cell).strip() == "" for cell in r):
                continue
            if len(r) < 14:
                raise ValueError(f"Baris {row_idx}: jumlah kolom kurang dari 14 kolom Template Data Mentah.")
            raw_code = str(r[0] or "").strip().upper()
            if raw_code and raw_code != "AUTO":
                if not raw_code.startswith("A") or not raw_code[1:].isdigit():
                    raise ValueError(
                        f"Baris {row_idx}: Kode Alternatif '{raw_code}' harus dikosongkan, AUTO, atau berformat A001/A107."
                    )
                explicit_codes.add(raw_code)
            raw_rows.append((row_idx, r, raw_code))

        if existing_codes is None:
            try:
                db_codes = [row[0] for row in Alternative.query.with_entities(Alternative.code).all()]
            except RuntimeError:
                db_codes = []
        else:
            db_codes = list(existing_codes)

        used_codes = set(db_codes) | explicit_codes
        records = []
        for row_idx, r, raw_code in raw_rows:
            if not raw_code or raw_code == "AUTO":
                code = compute_next_candidate_code(used_codes)
                used_codes.add(code)
            else:
                code = raw_code

            npm = str(r[1] or "").strip()
            name = str(r[2] or "").strip()
            if not npm or not name:
                raise ValueError(f"Baris {row_idx}: NPM dan Nama Lengkap wajib diisi.")

            angkatan = int(r[3])
            unit_raw = str(r[4] or "Putra").strip().lower()
            gender_group = "Putra" if ("putra" in unit_raw or unit_raw == "pa" or "sudirman" in unit_raw) else "Putri"
            pangkalan = "PANGLIMA SUDIRMAN" if gender_group == "Putra" else "RA KARTINI"

            raw_hadir = int(round(float(r[5] or 0)))
            raw_proker = int(round(float(r[6] or 0)))
            d1 = int(round(float(r[7] or 0)))
            d2 = int(round(float(r[8] or 0)))
            d3 = int(round(float(r[9] or 0)))
            d4 = int(round(float(r[10] or 0)))
            d5 = int(round(float(r[11] or 0)))
            prest_raw = str(r[12] or "Tidak Ada / Peserta").strip()
            raw_sku = int(round(float(r[13] or 0)))

            if not (0 <= raw_hadir <= 16):
                raise ValueError(f"Baris {row_idx} ({code}): Hadir Latihan harus 0..16.")
            if not (0 <= raw_proker <= 12):
                raise ValueError(f"Baris {row_idx} ({code}): Proker Diikuti harus 0..12.")
            if any(x < 0 for x in (d1, d2, d3, d4, d5)):
                raise ValueError(f"Baris {row_idx} ({code}): Jumlah delegasi tidak boleh negatif.")
            if not (0 <= raw_sku <= 24):
                raise ValueError(f"Baris {row_idx} ({code}): Poin SKU harus 0..24.")

            if prest_raw.isdigit() and int(prest_raw) in ORDINAL_TO_PRESTASI_LABEL:
                prest_label = ORDINAL_TO_PRESTASI_LABEL[int(prest_raw)]
            elif prest_raw in PRESTASI_ORDINAL_MAP:
                prest_label = prest_raw
            else:
                raise ValueError(f"Baris {row_idx} ({code}): Kategori prestasi '{prest_raw}' tidak dikenali.")

            conv = convert_raw_to_criteria(raw_hadir, raw_proker, d1, d2, d3, d4, d5, prest_label, raw_sku)
            records.append({
                "code": code,
                "npm": npm,
                "name": name,
                "angkatan": angkatan,
                "pangkalan": pangkalan,
                "gender_group": gender_group,
                "jurusan": "",
                "fakultas": "",
                "jabatan_group": "Pengurus" if raw_proker >= 6 else "Anggota Biasa",
                "raw_hadir": raw_hadir,
                "raw_proker": raw_proker,
                "del_internal": d1,
                "del_univ": d2,
                "del_kwarcab": d3,
                "del_kwarda": d4,
                "del_kwarnas": d5,
                "raw_prestasi": prest_label,
                "raw_sku": raw_sku,
                "c1": conv["c1"],
                "c2": conv["c2"],
                "c3": conv["c3"],
                "c4": conv["c4"],
                "c5": conv["c5"],
            })
        if not records:
            raise ValueError("Tidak ada baris kandidat valid yang ditemukan di file Excel.")
        return records
    finally:
        wb.close()


def refresh_anomaly_statuses():
    """Standarisasi status validasi ke 2 opsi saja: 'Sah & Lengkap' dan 'Perlu Verifikasi'."""
    all_alts = Alternative.query.all()
    npm_counts = Counter(a.npm.strip() for a in all_alts if a.npm)
    for a in all_alts:
        if npm_counts.get(a.npm.strip(), 0) > 1 or a.angkatan <= 2023:
            a.status = "Perlu Verifikasi"
        elif a.status not in ("Sah & Lengkap", "Perlu Verifikasi"):
            a.status = "Sah & Lengkap"


def _ensure_sqlite_columns():
    """Tambahkan kolom baru secara aman pada SQLite lama (lokal maupun PythonAnywhere) tanpa migrasi manual."""
    inspector = sa_inspect(db.engine)
    tables = set(inspector.get_table_names())
    migrations = [
        ("ahp_sessions", "saw_computed_at", "DATETIME"),
        ("privacy_settings", "data_modified_at", "DATETIME"),
    ]
    for tbl, col, col_type in migrations:
        if tbl in tables:
            existing = {c["name"] for c in inspector.get_columns(tbl)}
            if col not in existing:
                db.session.execute(text(f"ALTER TABLE {tbl} ADD COLUMN {col} {col_type}"))
    db.session.commit()


def upsert_records_to_db(records, mark_modified: bool = False):
    """Masukkan atau perbarui daftar kandidat ke SQLite alternatives, lalu segarkan status anomali."""
    existing_by_code = {a.code: a for a in Alternative.query.all()}
    inserted = 0
    updated = 0

    for rec in records:
        alt = existing_by_code.get(rec["code"])
        if alt is None:
            alt = Alternative(code=rec["code"])
            db.session.add(alt)
            existing_by_code[rec["code"]] = alt
            inserted += 1
        else:
            updated += 1

        alt.npm = rec["npm"]
        alt.name = rec["name"]
        alt.angkatan = rec["angkatan"]
        alt.pangkalan = rec["pangkalan"]
        alt.gender_group = rec["gender_group"]
        if rec.get("jurusan"):
            alt.jurusan = rec["jurusan"]
        if rec.get("fakultas"):
            alt.fakultas = rec["fakultas"]
        alt.jabatan_group = rec.get("jabatan_group", "Anggota Biasa")
        alt.raw_hadir = rec["raw_hadir"]
        alt.raw_proker = rec["raw_proker"]
        alt.del_internal = rec["del_internal"]
        alt.del_univ = rec["del_univ"]
        alt.del_kwarcab = rec["del_kwarcab"]
        alt.del_kwarda = rec["del_kwarda"]
        alt.del_kwarnas = rec["del_kwarnas"]
        alt.raw_prestasi = rec["raw_prestasi"]
        alt.raw_sku = rec["raw_sku"]
        alt.c1 = rec["c1"]
        alt.c2 = rec["c2"]
        alt.c3 = rec["c3"]
        alt.c4 = rec["c4"]
        alt.c5 = rec["c5"]

    db.session.flush()
    refresh_anomaly_statuses()
    priv = PrivacySetting.query.first()
    if priv:
        priv.dataset_verified = False
        if mark_modified:
            priv.data_modified_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.session.commit()
    return inserted, updated


def import_excel_file_to_db(file_stream):
    """Deteksi otomatis tipe workbook (.xlsx Template Raw vs Workbook Kelompok) lalu impor ke SQLite."""
    from io import BytesIO

    raw_bytes = file_stream.read()
    if not raw_bytes:
        return 0, 0, "File Excel kosong."

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            probe = openpyxl.load_workbook(BytesIO(raw_bytes), read_only=True, data_only=True)
            sheet_names = list(probe.sheetnames)
            probe.close()
    except Exception:
        return 0, 0, "Format file tidak valid. Unggah file Excel berekstensi .xlsx."

    try:
        if "MATRIKS KEPUTUSAN" in sheet_names and "INPUT_DATA_MENTAH" not in sheet_names:
            records = parse_group_excel_workbook(BytesIO(raw_bytes))
        else:
            records = parse_raw_template_workbook(BytesIO(raw_bytes))
        ins, upd = upsert_records_to_db(records, mark_modified=True)
        return ins, upd, None
    except ValueError as exc:
        db.session.rollback()
        return 0, 0, str(exc)
    except Exception as exc:
        db.session.rollback()
        return 0, 0, f"Gagal memproses file Excel: {exc}"


def sync_ahp_comparisons(ahp_session: AhpSession, pairwise_5x5):
    """Simpan 25 sel matriks perbandingan berpasangan 5x5 ke tabel ahp_comparisons SQLite."""
    criteria = Criterion.query.order_by(Criterion.id.asc()).all()
    if len(criteria) != 5:
        return
    AhpComparison.query.filter_by(session_id=ahp_session.id).delete()
    for r_idx, r_crit in enumerate(criteria):
        for c_idx, c_crit in enumerate(criteria):
            db.session.add(
                AhpComparison(
                    session_id=ahp_session.id,
                    row_criterion_id=r_crit.id,
                    col_criterion_id=c_crit.id,
                    value=float(pairwise_5x5[r_idx][c_idx]),
                )
            )


def seed_database_if_empty():
    """Inisialisasi tabel SQLite dan seed pengguna RBAC, 5 kriteria tetap, sesi AHP, & 106 alternatif."""
    db.create_all()
    _ensure_sqlite_columns()

    # 1. Users (RBAC 2 Role)
    if User.query.count() == 0:
        u1 = User(
            username="giatops.admin@racana",
            full_name="Operator Tekpram & Giat Ops",
            role="operator_data",
            unit_label="Tekpram & Giat Ops (Semi-Admin Privasi)",
        )
        u1.set_password("pramuka2026")

        u2 = User(
            username="formatur.ketua@racana",
            full_name="Ketua Tim Formatur / BPH",
            role="tim_formatur",
            unit_label="BPH & Ketua Bidang",
        )
        u2.set_password("pramuka2026")
        db.session.add_all([u1, u2])
        db.session.flush()

    # 2. 5 Kriteria Tetap (C1..C5)
    if Criterion.query.count() == 0:
        for item in FIXED_CRITERIA_SEED:
            db.session.add(Criterion(**item))
        db.session.flush()

    # 3. PrivacySetting Global
    if PrivacySetting.query.count() == 0:
        db.session.add(PrivacySetting(anon_global=False, hide_npm=False, dataset_verified=False))
        db.session.flush()

    # 4. Sesi AHP Default
    if AhpSession.query.count() == 0:
        formatur_user = User.query.filter_by(role="tim_formatur").first()
        mat = build_pairwise_from_sliders(2.0, 3.0, 3.0, 1.0)
        res = compute_ahp_matrix(mat)
        sess = AhpSession(
            created_by=formatur_user.id if formatur_user else None,
            respondent_name="Tim Formatur MUSDEGA 2026",
            slider_c1_c2=2.0,
            slider_c1_c3=3.0,
            slider_c1_c4=3.0,
            slider_c2_c5=1.0,
            lambda_max=res["lambda_max"],
            ci=res["ci"],
            cr=res["cr"],
            is_consistent=res["is_consistent"],
            is_locked=False,
            saw_computed=False,
            is_active=True,
        )
        db.session.add(sess)
        db.session.flush()
        sync_ahp_comparisons(sess, mat)

    # 5. Seed 106 Alternatif dari bundled JSON hasil ekstraksi Excel (cepat & portabel) atau langsung dari file .xlsx
    if Alternative.query.count() == 0:
        records = []
        if os.path.exists(BUNDLED_SEED_JSON):
            with open(BUNDLED_SEED_JSON, encoding="utf-8") as fp:
                records = json.load(fp)
        elif os.path.exists(DEFAULT_GROUP_XLSX):
            records = parse_group_excel_workbook(DEFAULT_GROUP_XLSX)
        if records:
            upsert_records_to_db(records)

    db.session.commit()
