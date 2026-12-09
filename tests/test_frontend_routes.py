"""Smoke tests untuk seluruh route frontend, proteksi RBAC, CRUD kandidat, Mode Privasi Global, dan halaman Panduan."""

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


def test_role2_formatur_screens_and_ui_refinements(client):
    resp = client.post("/login", data={"role": "tim_formatur"}, follow_redirects=False)
    assert resp.status_code == 302

    routes = [
        ("/dashboard", b"Dashboard Ringkasan Seleksi Ketua UKM"),
        ("/data", b"Manajemen &amp; Validasi Data Kandidat"),
        ("/panduan", b"Panduan Alur Penggunaan Sistem"),
        ("/ahp", b"Pengaturan Prioritas Kriteria Seleksi"),
        ("/saw", b"Hasil Peringkat Kandidat Ketua UKM"),
        ("/audit", b"Menu Audit &amp; Tahapan Perhitungan AHP"),
        ("/sensitivity", b"Evaluasi Kohort &amp; Uji Simulasi Kepekaan Bobot"),
        ("/plotting", b"Plotting Kandidat 10 Besar"),
        ("/privacy", b"Mode Privasi Pleno Global"),
    ]
    for path, expected_bytes in routes:
        res = client.get(path)
        assert res.status_code == 200, f"Gagal membuka {path}"
        assert expected_bytes in res.data, f"Konten tidak cocok di {path}"
        assert b"Keluar Akun" in res.data

    # Verifikasi penghapusan elemen yang diminta user
    assert b"Forum Mubes (Di Luar SPK)" not in client.get("/dashboard").data

    ahp_html = client.get("/ahp").data
    assert b"User-Friendly UX" not in ahp_html
    assert b"close-x.svg" in ahp_html

    saw_html = client.get("/saw").data
    assert b"Tampilan Bersih (Tanpa Rumus)" not in saw_html
    assert b"saw-cohort-filter" in saw_html

    plot_html = client.get("/plotting").data
    assert b"Status: Pleno Siap Ditetapkan" not in plot_html
    assert b"Tahap 5: 10 Putra" not in plot_html

    priv_html = client.get("/privacy").data
    assert b"Berita Acara" not in priv_html
    assert b"Sembunyikan Rumus Matematis" not in priv_html


def test_global_privacy_mode_syncs_across_pages(client):
    client.post("/login", data={"role": "tim_formatur"}, follow_redirects=False)

    # Aktifkan Mode Anonim & Sembunyikan NPM secara global
    res_on = client.post(
        "/privacy/toggle",
        data={"privacy_anon": "on", "privacy_hide_npm": "on"},
        follow_redirects=True,
    )
    assert res_on.status_code == 200
    assert b"ANONIM AKTIF" in res_on.data

    for route in ("/dashboard", "/saw", "/audit", "/sensitivity", "/plotting"):
        page_html = client.get(route).data
        assert b"Aditya Dwi Ferdianto" not in page_html, f"Nama asli bocor di {route}"
        assert b"Teti Aisyah" not in page_html, f"Nama #106 bocor di {route}"
        assert b"Mode Anonim Aktif" in page_html

    data_html = client.get("/data").data
    assert b"Kandidat A001" in data_html
    assert b"NPM Tersembunyi" in data_html
    assert b"Imaniar" not in data_html

    # Matikan kembali Mode Privasi Global
    client.post("/privacy/toggle", data={}, follow_redirects=True)
    assert b"Aditya Dwi Ferdianto" in client.get("/dashboard").data
    assert b"Aditya Dwi Ferdianto" in client.get("/saw").data


def test_role1_operator_blocked_from_plotting_and_can_access_guide(client):
    client.post("/login", data={"role": "operator_data"}, follow_redirects=False)
    assert client.get("/data").status_code == 200
    assert client.get("/panduan").status_code == 200
    assert client.get("/plotting").status_code == 403


def test_candidate_crud_workflow_and_validation(client):
    client.post("/login", data={"role": "operator_data"}, follow_redirects=False)

    res_bad = client.post(
        "/data/create",
        data={"code": "A999", "name": "Test Invalid", "npm": "24999999999", "angkatan": "2024", "unit": "Putra", "c1": "150", "c2": "80", "c3": "2", "c4": "3", "c5": "90"},
        follow_redirects=True,
    )
    assert b"A999" not in res_bad.data

    res_create = client.post(
        "/data/create",
        data={"code": "A107", "name": "Bagus Uji CRUD", "npm": "24011010999", "angkatan": "2024", "unit": "Putra", "c1": "87.5", "c2": "90", "c3": "6", "c4": "4", "c5": "95", "status": "Sah & Lengkap"},
        follow_redirects=True,
    )
    assert res_create.status_code == 200
    assert b"Bagus Uji CRUD" in res_create.data

    res_edit = client.post(
        "/data/A107/edit",
        data={"name": "Bagus Uji Diedit", "npm": "24011010999", "angkatan": "2025", "unit": "Putri", "c1": "90", "c2": "80", "c3": "8", "c4": "5", "c5": "100", "status": "Sah & Lengkap"},
        follow_redirects=True,
    )
    assert res_edit.status_code == 200
    assert b"Bagus Uji Diedit" in res_edit.data

    client.get("/switch-role/tim_formatur")
    assert client.post("/data/A107/delete").status_code == 403

    client.get("/switch-role/operator_data")
    res_del = client.post("/data/A107/delete", follow_redirects=True)
    assert res_del.status_code == 200
    assert b"telah dihapus." in res_del.data
    assert b"Bagus Uji Diedit" not in client.get("/data").data
