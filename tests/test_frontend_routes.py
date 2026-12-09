"""Smoke tests untuk seluruh route frontend Flask, proteksi RBAC 2 Role, CRUD kandidat, dan aset SVG."""

import glob
import os
import re
import pytest

from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_static_svg_assets_complete():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    icon_dir = os.path.join(root, "static", "icons")

    for pattern in ("templates/*.html", "static/js/*.js", "static/css/*.css", "*.py"):
        for fp in glob.glob(os.path.join(root, pattern)):
            content = open(fp, encoding="utf-8").read()
            assert "figma.com/api/mcp/asset" not in content, f"URL sementara Figma masih ada di {fp}"

    referenced = set()
    for fp in glob.glob(os.path.join(root, "templates", "*.html")) + glob.glob(os.path.join(root, "static", "js", "*.js")):
        content = open(fp, encoding="utf-8").read()
        for match in re.findall(r"([a-z0-9_-]+\.svg)", content):
            referenced.add(match)

    assert len(referenced) > 0
    for svg_name in referenced:
        svg_path = os.path.join(icon_dir, svg_name)
        assert os.path.exists(svg_path), f"Ikon tidak ditemukan: {svg_name}"
        assert os.path.getsize(svg_path) > 50, f"Ikon kosong: {svg_name}"


def test_unauthenticated_redirects_to_login(client):
    assert client.get("/").status_code == 302
    assert client.get("/dashboard").status_code == 302
    assert client.get("/login").status_code == 200


def test_role2_formatur_screens_and_clean_ui_removals(client):
    resp = client.post("/login", data={"role": "tim_formatur"}, follow_redirects=False)
    assert resp.status_code == 302

    routes = [
        ("/dashboard", b"Dashboard Ringkasan Seleksi Ketua UKM"),
        ("/data", b"Manajemen &amp; Validasi Data Kandidat"),
        ("/ahp", b"Pengaturan Prioritas Kriteria Seleksi"),
        ("/saw", b"Hasil Peringkat Kandidat Ketua UKM"),
        ("/audit", b"Menu Audit &amp; Tahapan Perhitungan AHP"),
        ("/sensitivity", b"Evaluasi Kohort &amp; Uji Simulasi Kepekaan Bobot"),
        ("/plotting", b"Plotting Kandidat 10 Besar"),
        ("/privacy", b"Mode Privasi Pleno &amp; Cetak Berita Acara Resmi"),
    ]
    for path, expected_bytes in routes:
        res = client.get(path)
        assert res.status_code == 200, f"Gagal membuka {path}"
        assert expected_bytes in res.data, f"Konten tidak cocok di {path}"
        assert b"Keluar Akun" in res.data

    assert b"Forum Mubes (Di Luar SPK)" not in client.get("/dashboard").data
    assert b"User-Friendly UX" not in client.get("/ahp").data
    saw_html = client.get("/saw").data
    assert b"Tampilan Bersih (Tanpa Rumus)" not in saw_html
    assert b"saw-cohort-filter" in saw_html


def test_role1_operator_blocked_from_plotting(client):
    client.post("/login", data={"role": "operator_data"}, follow_redirects=False)
    assert client.get("/data").status_code == 200
    assert client.get("/plotting").status_code == 403


def test_candidate_crud_workflow_and_validation(client):
    # Login sebagai Operator Data untuk full Create -> Edit -> Delete
    client.post("/login", data={"role": "operator_data"}, follow_redirects=False)

    # Create invalid (> 100%)
    res_bad = client.post(
        "/data/create",
        data={"code": "A999", "name": "Test Invalid", "npm": "24999999999", "angkatan": "2024", "unit": "Putra", "c1": "150", "c2": "80", "c3": "2", "c4": "3", "c5": "90"},
        follow_redirects=True,
    )
    assert b"A999" not in res_bad.data

    # Create valid
    res_create = client.post(
        "/data/create",
        data={"code": "A107", "name": "Bagus Uji CRUD", "npm": "24011010999", "angkatan": "2024", "unit": "Putra", "c1": "87.5", "c2": "90", "c3": "6", "c4": "4", "c5": "95", "status": "Sah & Lengkap"},
        follow_redirects=True,
    )
    assert res_create.status_code == 200
    assert b"Bagus Uji CRUD" in res_create.data

    # Edit
    res_edit = client.post(
        "/data/A107/edit",
        data={"name": "Bagus Uji Diedit", "npm": "24011010999", "angkatan": "2025", "unit": "Putri", "c1": "90", "c2": "80", "c3": "8", "c4": "5", "c5": "100", "status": "Sah & Lengkap"},
        follow_redirects=True,
    )
    assert res_edit.status_code == 200
    assert b"Bagus Uji Diedit" in res_edit.data

    # Role 2 tidak boleh hapus via POST delete
    client.get("/switch-role/tim_formatur")
    res_forbidden = client.post("/data/A107/delete")
    assert res_forbidden.status_code == 403

    # Switch kembali ke Role 1 dan hapus A107 agar state tabel bersih kembali
    client.get("/switch-role/operator_data")
    res_del = client.post("/data/A107/delete", follow_redirects=True)
    assert res_del.status_code == 200
    assert b"telah dihapus." in res_del.data
    res_clean = client.get("/data")
    assert b"Bagus Uji Diedit" not in res_clean.data
