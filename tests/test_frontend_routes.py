"""Tests menyeluruh untuk SPK Pemilihan Ketua UKM Pramuka sesuai 6 kesepakatan tim."""

import glob
import io
import os
import re
import openpyxl
import pytest

from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def _login_and_unlock_saw(client):
    """Helper untuk login Tim Formatur, mengunci AHP, dan menghitung SAW."""
    client.post("/login", data={"role": "tim_formatur"}, follow_redirects=False)
    client.post("/ahp/lock", data={}, follow_redirects=True)
    client.post("/saw/compute", data={}, follow_redirects=True)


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


def test_role1_operator_isolation_dual_tables_and_raw_template(client):
    resp = client.post("/login", data={"role": "operator_data"}, follow_redirects=False)
    assert resp.status_code == 302
    assert "/data" in resp.headers.get("Location", "")

    data_res = client.get("/data")
    assert data_res.status_code == 200
    html = data_res.data.decode("utf-8")
    assert "section-raw-table" in html
    assert "section-criteria-table" in html
    assert "openCandidateCreateModal" in html
    assert "/data/template.xlsx" in html
    assert "Keluar Akun" in html

    assert client.get("/panduan").status_code == 200

    # Role 1 dilarang melihat AHP, SAW, Audit, Sensitivitas, Plotting, Privasi, Ringkasan
    for blocked in (
        "/dashboard",
        "/ahp",
        "/saw",
        "/audit",
        "/sensitivity",
        "/plotting",
        "/privacy",
        "/privacy/export.xlsx",
    ):
        assert client.get(blocked).status_code == 403, f"Role 1 seharusnya diblokir dari {blocked}"

    assert client.post("/ahp/lock").status_code == 403
    assert client.post("/saw/compute").status_code == 403

    # Template .xlsx untuk Giops & Tekpram
    tpl_res = client.get("/data/template.xlsx")
    assert tpl_res.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(tpl_res.data))
    ws = wb.active
    sheet_text = " ".join(
        str(cell) for row in ws.iter_rows(values_only=True) for cell in row if cell is not None
    )
    assert "Hadir Latihan" in sheet_text
    assert "Poin SKU Pandega" in sheet_text


def test_role1_raw_crud_converts_to_criteria_and_role2_readonly(client):
    client.post("/login", data={"role": "operator_data"}, follow_redirects=False)

    # Validasi input mentah tidak sah (>16 hadir atau kategori prestasi tidak valid)
    res_bad = client.post(
        "/data/create",
        data={
            "code": "A999",
            "name": "Uji Gagal",
            "npm": "24011019999",
            "angkatan": "2024",
            "unit": "Putra",
            "status": "Sah & Lengkap",
            "raw_hadir": "20",
            "raw_proker": "10",
            "del_internal": "1",
            "del_univ": "0",
            "del_kwarcab": "0",
            "del_kwarda": "0",
            "del_kwarnas": "0",
            "raw_prestasi": "Juara 3",
            "raw_sku": "20",
        },
        follow_redirects=True,
    )
    assert b"A999" not in res_bad.data

    # Create valid dengan data mentah -> konversi C1=75.00, C2=50.00, C3=7 (2*1+1*2+1*3), C4=4, C5=75.00
    res_ok = client.post(
        "/data/create",
        data={
            "code": "A107",
            "name": "Bagus Uji Raw CRUD",
            "npm": "24011010999",
            "angkatan": "2024",
            "unit": "Putra",
            "status": "Sah & Lengkap",
            "raw_hadir": "12",
            "raw_proker": "6",
            "del_internal": "2",
            "del_univ": "1",
            "del_kwarcab": "1",
            "del_kwarda": "0",
            "del_kwarnas": "0",
            "raw_prestasi": "Juara 2",
            "raw_sku": "18",
        },
        follow_redirects=True,
    )
    assert res_ok.status_code == 200
    assert b"Bagus Uji Raw CRUD" in res_ok.data
    assert b"75,0%" in res_ok.data
    assert b"50,0%" in res_ok.data
    assert b"7 Poin" in res_ok.data

    # Edit data mentah
    res_edit = client.post(
        "/data/A107/edit",
        data={
            "name": "Bagus Uji Raw Diedit",
            "npm": "24011010999",
            "angkatan": "2025",
            "unit": "Putri",
            "status": "Sah & Lengkap",
            "raw_hadir": "16",
            "raw_proker": "12",
            "del_internal": "1",
            "del_univ": "1",
            "del_kwarcab": "1",
            "del_kwarda": "1",
            "del_kwarnas": "0",
            "raw_prestasi": "Juara 1",
            "raw_sku": "24",
        },
        follow_redirects=True,
    )
    assert res_edit.status_code == 200
    assert b"Bagus Uji Raw Diedit" in res_edit.data
    assert b"100,0%" in res_edit.data

    # Switch ke Role 2 -> /data read-only, aksi tulis diblokir 403
    client.get("/switch-role/tim_formatur")
    r2_data = client.get("/data")
    assert r2_data.status_code == 200
    assert b"Bagus Uji Raw Diedit" in r2_data.data
    assert b"Mode Read-Only" in r2_data.data or b"Read-Only" in r2_data.data
    assert client.post("/data/create", data={}).status_code == 403
    assert client.post("/data/A107/edit", data={}).status_code == 403
    assert client.post("/data/A107/delete").status_code == 403
    assert client.get("/data/template.xlsx").status_code == 200

    # Switch kembali ke Role 1 untuk membersihkan A107
    client.get("/switch-role/operator_data")
    res_del = client.post("/data/A107/delete", follow_redirects=True)
    assert res_del.status_code == 200
    assert b"Bagus Uji Raw Diedit" not in client.get("/data").data


def test_role2_ahp_lock_then_saw_compute_gate_and_audit_excel(client):
    client.post("/login", data={"role": "tim_formatur"}, follow_redirects=False)
    client.post("/ahp/unlock", data={}, follow_redirects=True)

    # Saat belum terkunci, /saw & /plotting menampilkan gate penguncian AHP
    saw_locked_gate = client.get("/saw")
    assert saw_locked_gate.status_code == 200
    assert b"Bobot AHP Belum Dikunci" in saw_locked_gate.data
    assert b'id="saw-tbody"' not in saw_locked_gate.data

    # Kunci bobot AHP (5 kriteria tetap)
    ahp_html = client.get("/ahp").data.decode("utf-8")
    assert "User-Friendly UX" not in ahp_html
    assert "close-x.svg" in ahp_html
    assert client.post("/ahp/lock", follow_redirects=True).status_code == 200

    # Setelah AHP terkunci, sebelum menekan Hitung SAW -> tampil gate tombol Hitung SAW
    saw_ready_gate = client.get("/saw")
    assert saw_ready_gate.status_code == 200
    assert b"Hitung Peringkat SAW Sekarang" in saw_ready_gate.data
    assert b'id="saw-tbody"' not in saw_ready_gate.data

    # Tekan tombol Hitung SAW
    res_calc = client.post("/saw/compute", follow_redirects=True)
    assert res_calc.status_code == 200
    saw_html = res_calc.data.decode("utf-8")
    assert 'id="saw-tbody"' in saw_html
    assert "Tampilan Bersih (Tanpa Rumus)" not in saw_html
    assert "saw-angkatan-filter" in saw_html
    assert 'data-unit-filter="putra"' in saw_html
    assert 'data-unit-filter="putri"' in saw_html
    assert "%%" not in saw_html
    assert "++" not in saw_html

    # Cek Audit sesuai Excel
    audit_html = client.get("/audit").data.decode("utf-8")
    assert "PERHITUNGAN AHP" in audit_html
    assert "Matriks Perbandingan Berpasangan" in audit_html
    assert "Matriks Normalisasi" in audit_html
    assert "Tabel Random Index (RI)" in audit_html
    assert "PERHITUNGAN SAW" in audit_html
    assert "Matriks Keputusan Awal (X)" in audit_html
    assert "Matriks Normalisasi" in audit_html
    assert "Perkalian Terbobot" in audit_html
    assert "%%" not in audit_html

    # Dashboard tanpa Forum Mubes AI slop
    dash_html = client.get("/dashboard").data
    assert b"Forum Mubes (Di Luar SPK)" not in dash_html

    # Plotting 8 Besar Final terpadu Putra + Putri tanpa split 10/4
    plot_html = client.get("/plotting").data.decode("utf-8")
    assert "Shortlist 8 Besar Final" in plot_html
    assert "Status: Pleno Siap Ditetapkan" not in plot_html
    assert "Tahap 5: 10 Putra" not in plot_html
    assert "0 Putra + 0 Putri" not in plot_html
    assert plot_html.count('data-top8="true"') == 8

    # Reset gate kembali via unlock agar bersih
    client.post("/ahp/unlock", follow_redirects=True)


def test_global_privacy_masks_web_but_xlsx_stays_open(client):
    _login_and_unlock_saw(client)

    priv_html = client.get("/privacy").data.decode("utf-8")
    assert "Berita Acara" not in priv_html
    assert "Sembunyikan Rumus Matematis" not in priv_html
    assert "%%" not in priv_html
    assert "&amp;amp;" not in priv_html

    # Ambil satu nama asli yang pasti ada pada dataset saat non-anonim
    saw_public = client.get("/saw").data.decode("utf-8")
    assert "Aditya Dwi Ferdianto" in saw_public
    assert "A065" in saw_public

    # Aktifkan Mode Anonim Global via form checkbox
    res_on = client.post(
        "/privacy/toggle",
        data={"privacy_anon": "on", "privacy_hide_npm": "on"},
        follow_redirects=True,
    )
    assert res_on.status_code == 200
    assert b"Mode Anonim Pleno AKTIF" in res_on.data

    # Di seluruh halaman web, nama tersamarkan jadi "Kandidat Axxx" & nama/NPM asli tidak bocor
    for route in ("/dashboard", "/data", "/saw", "/audit", "/plotting", "/sensitivity"):
        html = client.get(route).data.decode("utf-8")
        assert "Aditya Dwi Ferdianto" not in html, f"Nama asli bocor di {route}"
        assert "24012010288" not in html, f"NPM asli bocor di {route}"
        assert "Mode Anonim Aktif" in html, f"Status anonim tidak aktif di {route}"
        if route in ("/dashboard", "/data", "/saw", "/audit", "/plotting"):
            assert "Kandidat A001" in html, f"Label anonim A001 tidak tampil di {route}"

    # Ekspor .xlsx saat Mode Anonim AKTIF tetap TERBUKA (memuat nama asli & NPM!)
    xlsx_res = client.get("/privacy/export.xlsx")
    assert xlsx_res.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(xlsx_res.data))
    all_cells = " ".join(
        str(c)
        for name in wb.sheetnames
        for row in wb[name].iter_rows(values_only=True)
        for c in row
        if c is not None
    )
    assert "Kandidat A001" not in all_cells, "File .xlsx tidak boleh dianonimkan!"
    assert "Kandidat A065" not in all_cells, "File .xlsx tidak boleh dianonimkan!"
    assert "Aditya Dwi Ferdianto" in all_cells
    assert "24012010288" in all_cells
    assert "A065" in all_cells

    # Matikan Mode Anonim agar state bersih
    client.post("/privacy/toggle", data={}, follow_redirects=True)
    client.post("/ahp/unlock", follow_redirects=True)
