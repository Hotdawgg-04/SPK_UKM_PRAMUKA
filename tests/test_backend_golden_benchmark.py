"""
Pengujian Backend SQLite, Flask-Login/Werkzeug Auth, Impor/Ekspor OpenPyXL,
dan Golden Benchmark Matematis terhadap Perhitungan_SPK_AHP_SAW_Kelompok_2_NEW BGT v2.xlsx (PRD Bab 7).
"""

import io
import openpyxl
import pytest

from app import create_app
from excel_service import DEFAULT_GROUP_XLSX, parse_group_excel_workbook
import os
from models import (
    AhpComparison,
    AhpSession,
    Alternative,
    CandidateShortlist,
    Criterion,
    PrivacySetting,
    SensitivityScenario,
    User,
)
from spk_engine import (
    build_pairwise_from_sliders,
    compute_ahp_matrix,
    compute_saw_pipeline,
    compute_sensitivity_analysis,
)


@pytest.fixture
def app_instance(tmp_path):
    db_file = tmp_path / "test_golden_spk.db"
    flask_app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_file}",
    })
    return flask_app


@pytest.fixture
def client(app_instance):
    with app_instance.test_client() as c:
        yield c


def test_sqlite_seeding_106_candidates_and_demographics(app_instance):
    with app_instance.app_context():
        assert User.query.count() == 2
        assert Criterion.query.count() == 5
        assert Alternative.query.count() == 106
        assert Alternative.query.filter_by(gender_group="Putra").count() == 29
        assert Alternative.query.filter_by(gender_group="Putri").count() == 77
        assert Alternative.query.filter_by(angkatan=2024).count() == 64
        assert Alternative.query.filter_by(angkatan=2025).count() == 41
        assert Alternative.query.filter_by(angkatan=2023).count() == 1

        # Anomali NPM ganda (A029 & A031) dan angkatan 2023 (A052) ditandai 'Perlu Verifikasi'
        a029 = Alternative.query.filter_by(code="A029").first()
        a031 = Alternative.query.filter_by(code="A031").first()
        a052 = Alternative.query.filter_by(code="A052").first()
        assert a029 is not None and a029.status == "Perlu Verifikasi"
        assert a031 is not None and a031.status == "Perlu Verifikasi"
        assert a052 is not None and a052.status == "Perlu Verifikasi"
        assert Alternative.query.filter(
            ~Alternative.status.in_(("Sah & Lengkap", "Perlu Verifikasi"))
        ).count() == 0

        sess = AhpSession.query.first()
        assert sess is not None
        assert AhpComparison.query.filter_by(session_id=sess.id).count() == 25

    if os.path.exists(DEFAULT_GROUP_XLSX):
        parsed_xlsx = parse_group_excel_workbook(DEFAULT_GROUP_XLSX)
        assert len(parsed_xlsx) == 106
        assert parsed_xlsx[0]["code"] == "A001"
        assert parsed_xlsx[-1]["code"] == "A106"


def test_golden_benchmark_ahp_saw_and_sensitivity_precision(app_instance):
    """Memastikan deviasi <= 10^-6 terhadap angka Golden Benchmark NEW BGT v2.xlsx (PRD Bab 7)."""
    with app_instance.app_context():
        ahp_res = compute_ahp_matrix(build_pairwise_from_sliders(2.0, 3.0, 3.0, 1.0))
        expected_weights = [0.368333, 0.206389, 0.109444, 0.109444, 0.206389]
        for w_calc, w_exp in zip(ahp_res["weights"], expected_weights):
            assert abs(w_calc - w_exp) <= 1e-6

        assert abs(ahp_res["lambda_max"] - 5.013256) <= 1e-6
        assert abs(ahp_res["ci"] - 0.003314) <= 1e-6
        assert abs(ahp_res["cr"] - 0.002959) <= 1e-6
        assert ahp_res["is_consistent"] is True

        cands = [a.to_view_dict() for a in Alternative.query.order_by(Alternative.code.asc()).all()]
        saw_res = compute_saw_pipeline(cands, ahp_res["weights"])

        assert saw_res["max_vals"] == pytest.approx([93.75, 100.0, 18.0, 5.0, 100.0], abs=1e-6)

        rows = saw_res["rows"]
        assert len(rows) == 106
        expected_top5 = [
            ("A001", 0.929120),
            ("A057", 0.878968),
            ("A005", 0.876830),
            ("A028", 0.870924),
            ("A015", 0.853665),
        ]
        for idx, (exp_code, exp_vi) in enumerate(expected_top5):
            assert rows[idx]["code"] == exp_code
            assert abs(rows[idx]["vi_val"] - exp_vi) <= 1e-6

        assert rows[-1]["code"] == "A101"
        assert abs(rows[-1]["vi_val"] - 0.182761) <= 1e-6

        # Sensitivitas S0..S10 & Kohor 2024 vs 2025
        sens = compute_sensitivity_analysis(cands, ahp_res["weights"])
        assert sens["cohort_stats"]["avg_2024_str"] == "48,18"
        assert sens["cohort_stats"]["avg_2025_str"] == "26,68"
        assert sens["cohort_stats"]["top10_2024"] == 10
        assert sens["cohort_stats"]["min_top10_overlap"] == 10

        s7 = next(s for s in sens["scenarios"] if s["id"] == "S7")
        assert s7["rank1_code"] == "A028"
        assert s7["highlight"] is True


def test_werkzeug_authentication_and_sqlite_persistence_workflows(app_instance, client):
    # Password salah ditolak dengan HTTP 401
    bad_login = client.post(
        "/login",
        data={"role": "operator_data", "username": "giatops.admin@racana", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401

    # Password benar diterima dengan Flask-Login
    ok_login = client.post(
        "/login",
        data={"role": "operator_data", "username": "giatops.admin@racana", "password": "pramuka2026"},
    )
    assert ok_login.status_code == 302

    # Role 1 verifikasi dataset -> tersimpan di SQLite
    ver_res = client.post("/data/verify", headers={"X-Requested-With": "XMLHttpRequest"})
    assert ver_res.status_code == 200
    assert ver_res.get_json()["verified"] is True
    with app_instance.app_context():
        assert PrivacySetting.query.first().dataset_verified is True

    # Role 1 unggah file Excel (.xlsx) berformat INPUT_DATA_MENTAH -> masuk ke SQLite
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "INPUT_DATA_MENTAH"
    ws.append([
        "Kode Alternatif", "NPM", "Nama Lengkap", "Angkatan", "Satuan (Putra/Putri)",
        "Hadir Latihan (0-16)", "Proker Diikuti (0-12)", "Delegasi Internal (x1)",
        "Delegasi Univ Lain (x2)", "Delegasi Kwarcab/Ran (x3)", "Delegasi Kwarda (x4)",
        "Delegasi Kwarnas (x5)", "Prestasi Tertinggi", "Poin SKU Pandega (0-24)",
    ])
    ws.append([
        "A108", "24081019999", "Raka Pratama Impor", 2024, "Putra",
        16, 12, 1, 2, 1, 0, 0, "Juara 2", 24,
    ])
    bio = io.BytesIO()
    wb.save(bio)
    bio.seek(0)

    imp_res = client.post(
        "/data/import",
        data={"excel_file": (bio, "uji_impor_mentah.xlsx")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert imp_res.status_code == 200
    assert b"Raka Pratama Impor" in imp_res.data
    with app_instance.app_context():
        assert Alternative.query.count() == 107
        a108 = Alternative.query.filter_by(code="A108").first()
        assert a108 is not None
        assert a108.c1 == 100.0 and a108.c3 == 8 and a108.c4 == 4

    # Beralih ke Role 2 -> dilarang impor / verifikasi data (403), namun bisa Lock AHP -> Hitung SAW -> Konfirmasi 8 Besar
    client.post(
        "/login",
        data={"role": "tim_formatur", "username": "formatur.ketua@racana", "password": "pramuka2026"},
        follow_redirects=False,
    )
    assert client.post("/data/verify").status_code == 403
    assert client.post("/data/import").status_code == 403

    assert client.post("/ahp/lock", follow_redirects=True).status_code == 200
    assert client.post("/saw/compute", follow_redirects=True).status_code == 200
    conf_res = client.post("/plotting/confirm", headers={"X-Requested-With": "XMLHttpRequest"})
    assert conf_res.status_code == 200
    assert conf_res.get_json()["count"] == 8

    with app_instance.app_context():
        sess = AhpSession.query.first()
        assert sess.is_locked is True and sess.saw_computed is True
        assert SensitivityScenario.query.filter_by(session_id=sess.id).count() == 11
        assert CandidateShortlist.query.filter_by(session_id=sess.id, stage="top8_final").count() == 8
