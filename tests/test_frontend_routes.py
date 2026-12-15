"""Tests menyeluruh untuk SPK Pemilihan Ketua UKM Pramuka sesuai 6 kesepakatan tim."""

import glob
import io
import os
import re
import openpyxl
import pytest

from app import create_app


@pytest.fixture
def client(tmp_path):
    db_file = tmp_path / "test_routes_spk.db"
    test_app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_file}",
    })
    with test_app.test_client() as c:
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
    assert client.get("/switch-role/tim_formatur").status_code == 404
    login_res = client.get("/login")
    assert login_res.status_code == 200
    login_html = login_res.data.decode("utf-8")
    assert "logo-pramuka-upnvjt.png" in login_html
    assert "login-right-surface" in login_html
    assert "toggleLoginPassword" in login_html
    assert "bg-gradient-to-r" not in login_html
    assert "Portal Pengurus" not in login_html
    assert "Racana UPN" not in login_html
    assert "Hak Akses Role" not in login_html
    assert "no-store" in login_res.headers.get("Cache-Control", "")
    assert 'value="formatur.ketua@racana"' not in login_html
    assert 'value="giatops.admin@racana"' not in login_html
    assert 'value="pramuka2026"' not in login_html
    assert "user.value =" not in login_html
    assert 'autocomplete="new-password"' in login_html
    assert "pageshow" in login_html
    assert client.get("/ganti-password").status_code == 302


def test_role1_operator_isolation_dual_tables_and_raw_template(client):
    resp = client.post("/login", data={"role": "operator_data"}, follow_redirects=False)
    assert resp.status_code == 302
    assert "/data" in resp.headers.get("Location", "")

    data_res = client.get("/data")
    assert data_res.status_code == 200
    html = data_res.data.decode("utf-8")
    assert "section-raw-table" in html
    assert "section-criteria-table" in html
    assert "raw-table-pager" in html
    assert "criteria-table-pager" in html
    assert "raw-select-all" in html
    assert "raw-row-checkbox" in html
    assert "raw-bulk-bar" in html
    assert "raw-select-all-matching-btn" not in html
    assert "Batal pilih" not in html
    assert "Duplikat NPM" not in html
    assert "Cek Angkatan" not in html
    assert "Cek Angk." not in html
    assert "Status: Perlu Verifikasi" in html
    assert 'data-next-code="A107"' in html
    assert 'id="crud-auto-code"' in html
    assert "/data/bulk-delete" in html
    assert "raw-preview-pill" not in html
    assert "Otomatis dihitung oleh sistem dari Data Mentah:" not in html
    assert '<option value="Duplikat NPM">' not in html
    assert '<option value="Cek Angk. \'23">' not in html
    assert '<option value="Sah &amp; Lengkap">' in html
    assert '<option value="Perlu Verifikasi">' in html
    assert "openCandidateCreateModal" in html
    assert "/data/template.xlsx" in html
    assert "Keluar Akun" in html
    assert "Uji Role:" not in html
    assert "logo-pramuka-upnvjt.png" in html

    guide_r1 = client.get("/panduan")
    assert guide_r1.status_code == 200
    guide_r1_html = guide_r1.data.decode("utf-8")
    assert "PERSIAPAN EXCEL RAW" in guide_r1_html
    assert "SHORTLIST 8 BESAR FINAL" not in guide_r1_html
    assert "guide-tab-role" not in guide_r1_html

    # Role 1 Semi-Admin Privasi boleh mengakses /privacy (tanpa skor SAW & tanpa link ekspor hasil .xlsx)
    priv_r1 = client.get("/privacy")
    assert priv_r1.status_code == 200
    priv_r1_html = priv_r1.data.decode("utf-8")
    assert "Semi-Admin Role 1" in priv_r1_html
    assert priv_r1_html.count("SEMI-ADMIN PRIVASI") == 1
    assert "92,91" not in priv_r1_html
    assert "/privacy/export.xlsx" not in priv_r1_html

    # Role 1 dilarang melihat AHP, SAW, Audit, Sensitivitas, Plotting, Ringkasan, serta Ekspor Hasil Excel Terbuka
    for blocked in (
        "/dashboard",
        "/ahp",
        "/saw",
        "/audit",
        "/sensitivity",
        "/plotting",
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

    # Switch ke Role 2 via login resmi -> /data read-only, aksi tulis diblokir 403
    client.post(
        "/login",
        data={"role": "tim_formatur", "username": "formatur.ketua@racana", "password": "pramuka2026"},
        follow_redirects=False,
    )
    r2_data = client.get("/data")
    assert r2_data.status_code == 200
    assert b"Bagus Uji Raw Diedit" in r2_data.data
    assert b"Read-Only Tim Formatur" not in r2_data.data
    assert b"openCandidateCreateModal" not in r2_data.data
    assert b"AKSI DATA MENTAH" not in r2_data.data
    assert b"raw-select-all" not in r2_data.data
    assert b"raw-row-checkbox" not in r2_data.data
    assert client.post("/data/create", data={}).status_code == 403
    assert client.post("/data/A107/edit", data={}).status_code == 403
    assert client.post("/data/A107/delete").status_code == 403
    assert client.post("/data/bulk-delete", data={"codes": ["A107"]}).status_code == 403
    assert client.get("/data/template.xlsx").status_code == 200

    # Login kembali ke Role 1 untuk membersihkan A107 serta menguji validasi status & bulk delete
    client.post(
        "/login",
        data={"role": "operator_data", "username": "giatops.admin@racana", "password": "pramuka2026"},
        follow_redirects=False,
    )
    res_bad_status = client.post(
        "/data/create",
        data={
            "code": "A998",
            "name": "Uji Status Invalid",
            "npm": "24011019998",
            "angkatan": "2024",
            "unit": "Putra",
            "status": "Duplikat NPM",
            "raw_hadir": "10",
            "raw_proker": "5",
            "del_internal": "1",
            "del_univ": "0",
            "del_kwarcab": "0",
            "del_kwarda": "0",
            "del_kwarnas": "0",
            "raw_prestasi": "Juara 3",
            "raw_sku": "12",
        },
        follow_redirects=True,
    )
    assert b"A998" not in res_bad_status.data

    res_del = client.post("/data/A107/delete", follow_redirects=True)
    assert res_del.status_code == 200
    assert b"Bagus Uji Raw Diedit" not in client.get("/data").data

    # Uji hapus massal (bulk delete) 2 kandidat baru sekaligus
    for code, name, npm in (("A108", "Uji Massal Satu", "24011010801"), ("A109", "Uji Massal Dua", "24011010802")):
        client.post(
            "/data/create",
            data={
                "code": code,
                "name": name,
                "npm": npm,
                "angkatan": "2024",
                "unit": "Putri",
                "status": "Perlu Verifikasi",
                "raw_hadir": "8",
                "raw_proker": "4",
                "del_internal": "1",
                "del_univ": "0",
                "del_kwarcab": "0",
                "del_kwarda": "0",
                "del_kwarnas": "0",
                "raw_prestasi": "Juara 2",
                "raw_sku": "10",
            },
            follow_redirects=True,
        )
    bulk_check = client.get("/data").data
    assert b"Uji Massal Satu" in bulk_check and b"Uji Massal Dua" in bulk_check

    bulk_res = client.post("/data/bulk-delete", data={"codes": ["A108", "A109"]}, follow_redirects=True)
    assert bulk_res.status_code == 200
    assert b"2 kandidat terpilih telah dihapus" in bulk_res.data
    after_bulk = client.get("/data").data
    assert b"Uji Massal Satu" not in after_bulk and b"Uji Massal Dua" not in after_bulk

    # Regression: Operator Data mengedit A052 (Angkatan 2023) dari 'Perlu Verifikasi' -> 'Sah & Lengkap' langsung tersimpan
    assert b"3 Data" in after_bulk
    res_a052 = client.post(
        "/data/A052/edit",
        data={
            "name": "Nur Lissa Lilin Syafaroh Anwar",
            "npm": "23011010111",
            "angkatan": "2023",
            "unit": "Putri",
            "status": "Sah & Lengkap",
            "raw_hadir": "2",
            "raw_proker": "1",
            "del_internal": "0",
            "del_univ": "1",
            "del_kwarcab": "0",
            "del_kwarda": "0",
            "del_kwarnas": "0",
            "raw_prestasi": "Tidak Ada / Peserta",
            "raw_sku": "19",
        },
        follow_redirects=True,
    )
    assert res_a052.status_code == 200
    assert b"2 Data" in res_a052.data
    assert b"3 Data" not in res_a052.data


def test_role2_ahp_lock_then_saw_compute_gate_and_audit_excel(client):
    client.post("/login", data={"role": "tim_formatur"}, follow_redirects=False)
    client.post("/ahp/unlock", data={}, follow_redirects=True)

    # Saat belum terkunci, /saw & /plotting menampilkan gate penguncian AHP
    saw_locked_gate = client.get("/saw")
    assert saw_locked_gate.status_code == 200
    assert b"Bobot AHP Belum Dikunci" in saw_locked_gate.data
    assert b'id="saw-tbody"' not in saw_locked_gate.data

    # Kunci bobot AHP (5 kriteria tetap via matriks dropdown Saaty 5x5)
    ahp_html = client.get("/ahp").data.decode("utf-8")
    assert "User-Friendly UX" not in ahp_html
    assert "pramuka-slider" not in ahp_html
    assert 'type="range"' not in ahp_html
    assert "Kembalikan Matriks Awal" in ahp_html
    assert "Klik <button" not in ahp_html
    assert 'id="ahp-sel-1-2"' in ahp_html
    assert 'name="m_4_5"' in ahp_html
    assert ahp_html.count('data-ahp-select="1"') == 10
    assert "1: Sama penting" in ahp_html
    assert "2: Mendekati sedikit lebih penting" in ahp_html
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
    assert "saw-table-pager" in saw_html
    assert "%%" not in saw_html
    assert "++" not in saw_html

    # Panduan khusus Role 2 saja (tanpa switcher / kartu Role 1)
    guide_r2_html = client.get("/panduan").data.decode("utf-8")
    assert "SHORTLIST 8 BESAR FINAL" in guide_r2_html
    assert "PERSIAPAN EXCEL RAW" not in guide_r2_html
    assert "guide-tab-role" not in guide_r2_html

    # Cek Audit sesuai Excel + pager ketiga tabel
    audit_html = client.get("/audit").data.decode("utf-8")
    assert "PERHITUNGAN AHP" in audit_html
    assert "Matriks Perbandingan Berpasangan" in audit_html
    assert "Matriks Normalisasi" in audit_html
    assert "Tabel Random Index (RI)" in audit_html
    assert "PERHITUNGAN SAW" in audit_html
    assert "Matriks Keputusan Awal (X)" in audit_html
    assert "audit-x-pager" in audit_html
    assert "audit-r-pager" in audit_html
    assert "audit-wr-pager" in audit_html
    sens_html = client.get("/sensitivity").data.decode("utf-8")
    assert "sens-table-pager" in sens_html
    assert "sens-matrix-table" in sens_html
    assert "S5 (C3 -0,06)" in sens_html
    assert "Total Bobot" in sens_html
    assert "1,0000" in sens_html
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
    assert "plotting-table-pager" in plot_html
    assert plot_html.count('data-top8="true"') == 8

    # Reset gate kembali via unlock agar bersih & pastikan Role 2 diblokir dari kontrol privasi Role 1
    assert client.get("/privacy").status_code == 403
    assert client.post("/privacy/toggle", data={}).status_code == 403
    client.post("/ahp/unlock", follow_redirects=True)


def test_ahp_dropdown_matrix_draft_consistency_and_reset(client):
    # Role 1 diblokir dari /ahp/draft
    client.post("/login", data={"role": "operator_data"}, follow_redirects=False)
    assert client.post("/ahp/draft", data={}).status_code == 403

    # Login Role 2 dan buka kunci
    client.post("/login", data={"role": "tim_formatur"}, follow_redirects=False)
    client.post("/ahp/unlock", follow_redirects=True)

    # 1. Simpan draf matriks kontradiktif (C1 >> C2 >> C3 tetapi C1 << C3) -> CR > 10%, tolak kunci
    bad_matrix = {
        "m_1_2": "9", "m_1_3": "1/9", "m_1_4": "1", "m_1_5": "1",
        "m_2_3": "9", "m_2_4": "1", "m_2_5": "1",
        "m_3_4": "1", "m_3_5": "1",
        "m_4_5": "1",
    }
    draft_bad = client.post("/ahp/draft", data=bad_matrix)
    assert draft_bad.status_code == 200
    bad_json = draft_bad.get_json()
    assert bad_json["ok"] is True
    assert bad_json["is_consistent"] is False
    assert bad_json["cr"] > 0.10

    lock_bad = client.post("/ahp/lock", data=bad_matrix, follow_redirects=True)
    assert lock_bad.status_code == 200
    lock_bad_html = lock_bad.data.decode("utf-8")
    assert "Tidak Konsisten" in lock_bad_html
    assert "Status: Belum Dikunci" in lock_bad_html
    assert "Bobot AHP Belum Dikunci" in client.get("/saw").data.decode("utf-8")

    # 2. Simpan & kunci matriks konsisten prioritas UKM (Proker > SKU > Prestasi > Latihan > Delegasi)
    good_matrix = {
        "m_1_2": "1/4", "m_1_3": "2", "m_1_4": "1/2", "m_1_5": "1/3",
        "m_2_3": "7", "m_2_4": "2", "m_2_5": "2",
        "m_3_4": "1/4", "m_3_5": "1/5",
        "m_4_5": "1/2",
    }
    draft_good = client.post("/ahp/draft", data=good_matrix)
    assert draft_good.status_code == 200
    good_json = draft_good.get_json()
    assert good_json["ok"] is True and good_json["is_consistent"] is True

    lock_good = client.post("/ahp/lock", data=good_matrix, follow_redirects=True)
    assert lock_good.status_code == 200
    lock_good_html = lock_good.data.decode("utf-8")
    assert "Status: Bobot Terkunci" in lock_good_html
    assert "Bobot AHP Terkunci" in lock_good_html

    # Saat terkunci, /ahp/draft menolak perubahan (HTTP 409)
    assert client.post("/ahp/draft", data=good_matrix).status_code == 409

    # Audit Formula tersinkron dengan bobot matriks dropdown (C2 > C5 > C4 > C1 > C3)
    w_c1, w_c2, w_c3, w_c4, w_c5 = good_json["weights"]
    assert w_c2 > w_c5 > w_c4 > w_c1 > w_c3
    audit_html = client.get("/audit").data.decode("utf-8")
    assert f"{w_c2 * 100:.2f}%" in audit_html

    # 3. Kembalikan Matriks Awal -> kembali ke benchmark Excel C1 = 36,83%, CR = 0,30%
    reset_res = client.post("/ahp/reset", follow_redirects=True)
    assert reset_res.status_code == 200
    reset_html = reset_res.data.decode("utf-8")
    assert "Status: Belum Dikunci" in reset_html
    assert "36,83%" in reset_html
    assert "0,30%" in reset_html

    # 4. Pastikan nilai pecahan lama non-Saaty (mis. 0.4, 2.5, 0.8 dari slider lama) tetap terbaca akurat tanpa jatuh ke 1/9
    legacy_form = {
        "m_1_2": "0.2", "m_1_3": "2", "m_1_4": "0.5", "m_1_5": "0.4",
        "m_2_3": "9", "m_2_4": "2.5", "m_2_5": "2",
        "m_3_4": "0.25", "m_3_5": "0.2",
        "m_4_5": "0.8",
    }
    assert client.post("/ahp/draft", data=legacy_form).status_code == 200
    legacy_html = client.get("/ahp").data.decode("utf-8")
    assert ">0,4 (lama)</option>" in legacy_html
    assert ">2,5 (lama)</option>" in legacy_html
    assert ">0,8 (lama)</option>" in legacy_html
    assert 'value="1/9" selected' not in legacy_html


def test_role1_semi_admin_privacy_masks_role1_and_role2_while_xlsx_stays_open(client):
    # Pastikan kondisi awal non-anonim pada Role 2
    _login_and_unlock_saw(client)
    saw_public = client.get("/saw").data.decode("utf-8")
    assert "Aditya Dwi Ferdianto" in saw_public
    assert "A065" in saw_public

    # Role 1 (Semi-Admin Privasi) mengaktifkan Mode Anonim Global & Sembunyikan NPM
    client.post("/login", data={"role": "operator_data"}, follow_redirects=False)
    priv_html = client.get("/privacy").data.decode("utf-8")
    assert "Berita Acara" not in priv_html
    assert "Sembunyikan Rumus Matematis" not in priv_html
    assert "%%" not in priv_html
    assert "&amp;amp;" not in priv_html
    assert "/privacy/export.xlsx" not in priv_html

    res_on = client.post(
        "/privacy/toggle",
        data={"privacy_anon": "on", "privacy_hide_npm": "on"},
        follow_redirects=True,
    )
    assert res_on.status_code == 200
    assert b"Mode Anonim Pleno AKTIF" in res_on.data
    assert "Aditya Dwi Ferdianto" not in client.get("/data").data.decode("utf-8")
    assert "Kandidat A001" in client.get("/data").data.decode("utf-8")

    # Logout lalu login sebagai Role 2 -> sensor dari Role 1 tetap berdampak global & tidak bisa dimatikan Role 2
    client.get("/logout")
    _login_and_unlock_saw(client)
    assert client.get("/privacy").status_code == 403
    assert client.post("/privacy/toggle", data={}).status_code == 403

    # Di seluruh halaman Role 2, nama tersamarkan jadi "Kandidat Axxx" & nama/NPM asli tidak bocor
    for route in ("/dashboard", "/data", "/saw", "/audit", "/plotting", "/sensitivity"):
        html = client.get(route).data.decode("utf-8")
        assert "Aditya Dwi Ferdianto" not in html, f"Nama asli bocor di {route}"
        assert "24012010288" not in html, f"NPM asli bocor di {route}"
        assert "Mode Anonim Aktif" in html, f"Status anonim tidak aktif di {route}"
        if route in ("/dashboard", "/data", "/saw", "/audit", "/plotting"):
            assert "Kandidat A001" in html, f"Label anonim A001 tidak tampil di {route}"

    # Ekspor .xlsx oleh Role 2 saat Mode Anonim AKTIF tetap TERBUKA (memuat nama asli & NPM!)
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

    # Kembalikan state bersih via Role 1 (privasi off) & Role 2 (AHP unlock)
    client.post("/ahp/unlock", follow_redirects=True)
    client.post(
        "/login",
        data={"role": "operator_data", "username": "giatops.admin@racana", "password": "pramuka2026"},
        follow_redirects=False,
    )
    client.post("/privacy/toggle", data={}, follow_redirects=True)


def test_change_password_for_both_roles(client):
    # Role 1 (Operator Data)
    client.post(
        "/login",
        data={"role": "operator_data", "username": "giatops.admin@racana", "password": "pramuka2026"},
        follow_redirects=False,
    )
    page_r1 = client.get("/ganti-password")
    assert page_r1.status_code == 200
    page_r1_html = page_r1.data.decode("utf-8")
    assert "Ganti Kata Sandi" in page_r1_html
    assert "giatops.admin@racana" in page_r1_html
    assert "bg-gradient-to-r" not in page_r1_html

    # Validasi error: sandi lama salah, terlalu pendek, sama dengan lama, konfirmasi tidak cocok
    assert client.post(
        "/ganti-password",
        data={"current_password": "salah", "new_password": "passwordBaru1", "confirm_password": "passwordBaru1"},
    ).status_code == 400
    assert client.post(
        "/ganti-password",
        data={"current_password": "pramuka2026", "new_password": "123", "confirm_password": "123"},
    ).status_code == 400
    assert client.post(
        "/ganti-password",
        data={"current_password": "pramuka2026", "new_password": "pramuka2026", "confirm_password": "pramuka2026"},
    ).status_code == 400
    assert client.post(
        "/ganti-password",
        data={"current_password": "pramuka2026", "new_password": "passwordBaru1", "confirm_password": "beda"},
    ).status_code == 400

    # Ganti berhasil -> sandi lama ditolak, sandi baru diterima, Role 2 tidak terpengaruh
    ok_r1 = client.post(
        "/ganti-password",
        data={"current_password": "pramuka2026", "new_password": "operatorBaru2026", "confirm_password": "operatorBaru2026"},
        follow_redirects=True,
    )
    assert ok_r1.status_code == 200
    assert b"Kata sandi berhasil diperbarui" in ok_r1.data
    client.get("/logout")

    assert client.post(
        "/login",
        data={"role": "operator_data", "username": "giatops.admin@racana", "password": "pramuka2026"},
    ).status_code == 401
    assert client.post(
        "/login",
        data={"role": "operator_data", "username": "giatops.admin@racana", "password": "operatorBaru2026"},
    ).status_code == 302
    client.get("/logout")

    # Role 2 (Tim Formatur) tetap memakai sandi lamanya dan bisa mengganti sandi sendiri
    assert client.post(
        "/login",
        data={"role": "tim_formatur", "username": "formatur.ketua@racana", "password": "pramuka2026"},
    ).status_code == 302
    page_r2 = client.get("/ganti-password")
    assert page_r2.status_code == 200
    assert "formatur.ketua@racana" in page_r2.data.decode("utf-8")

    ok_r2 = client.post(
        "/ganti-password",
        data={"current_password": "pramuka2026", "new_password": "formaturBaru2026", "confirm_password": "formaturBaru2026"},
        follow_redirects=True,
    )
    assert ok_r2.status_code == 200
    assert b"Kata sandi berhasil diperbarui" in ok_r2.data
    client.get("/logout")

    assert client.post(
        "/login",
        data={"role": "tim_formatur", "username": "formatur.ketua@racana", "password": "formaturBaru2026"},
    ).status_code == 302


def test_live_notification_bell_verification_and_role2_readiness(client):
    # Role 1 awal: ada 3 data Perlu Verifikasi + dataset belum ditandai terverifikasi
    client.post("/login", data={"role": "operator_data"}, follow_redirects=False)
    r1_html = client.get("/data").data.decode("utf-8")
    assert 'id="notif-bell-btn"' in r1_html
    assert "3 data kandidat perlu verifikasi" in r1_html
    assert "Dataset belum ditandai terverifikasi" in r1_html
    assert "Kata sandi masih default" not in r1_html
    assert "Mode Anonim belum aktif" not in r1_html

    # Role 1 menandai terverifikasi via AJAX -> mengembalikan daftar notifikasi terbaru
    ver = client.post("/data/verify", headers={"X-Requested-With": "XMLHttpRequest"})
    assert ver.status_code == 200
    vj = ver.get_json()
    assert vj["ok"] is True and vj["issue_count"] == 3 and vj["notif_count"] == 1

    # Role 2 sebelum kunci AHP -> lihat verifikasi data + AHP belum dikunci
    client.post("/login", data={"role": "tim_formatur"}, follow_redirects=False)
    r2_init = client.get("/dashboard").data.decode("utf-8")
    assert "3 data kandidat belum terverifikasi" in r2_init
    assert "Bobot AHP belum dikunci" in r2_init

    # Role 2 memasukkan matriks kontradiktif -> notifikasi CR tidak konsisten
    bad_mat = {
        "m_1_2": "9", "m_1_3": "1/9", "m_1_4": "1", "m_1_5": "1",
        "m_2_3": "9", "m_2_4": "1", "m_2_5": "1",
        "m_3_4": "1", "m_3_5": "1", "m_4_5": "1",
    }
    client.post("/ahp/draft", data=bad_mat)
    assert "Matriks AHP tidak konsisten" in client.get("/dashboard").data.decode("utf-8")

    # Reset & kunci AHP -> notifikasi berubah menjadi "SAW belum dihitung"
    client.post("/ahp/reset", follow_redirects=True)
    client.post("/ahp/lock", follow_redirects=True)
    assert "SAW belum dihitung" in client.get("/dashboard").data.decode("utf-8")

    # Hitung SAW -> notifikasi berubah menjadi "Shortlist 8 Besar belum dikonfirmasi"
    client.post("/saw/compute", follow_redirects=True)
    assert "Shortlist 8 Besar belum dikonfirmasi" in client.get("/dashboard").data.decode("utf-8")

    # Konfirmasi Shortlist 8 Besar -> notifikasi shortlist hilang
    client.post("/plotting/confirm", headers={"X-Requested-With": "XMLHttpRequest"})
    assert "Shortlist 8 Besar belum dikonfirmasi" not in client.get("/dashboard").data.decode("utf-8")

    # Role 1 mengedit kandidat SETELAH SAW dihitung -> Role 2 langsung mendapat peringatan Data Berubah Pasca-SAW
    client.post("/login", data={"role": "operator_data"}, follow_redirects=False)
    client.post(
        "/data/A001/edit",
        data={
            "name": "Aditya Dwi Ferdianto",
            "npm": "24012010288",
            "angkatan": "2024",
            "unit": "Putra",
            "status": "Sah & Lengkap",
            "raw_hadir": "15",
            "raw_proker": "11",
            "del_internal": "2",
            "del_univ": "2",
            "del_kwarcab": "2",
            "del_kwarda": "0",
            "del_kwarnas": "0",
            "raw_prestasi": "Juara 1",
            "raw_sku": "22",
        },
        follow_redirects=True,
    )
    client.post("/login", data={"role": "tim_formatur"}, follow_redirects=False)
    r2_stale = client.get("/saw").data.decode("utf-8")
    assert "Data berubah setelah Hitung SAW" in r2_stale
    assert "Data Berubah Pasca-Hitung SAW" in r2_stale
    assert "Dataset belum disahkan Operator Data" not in r2_stale  # masih ada 3 Perlu Verifikasi
    assert "3 data kandidat belum terverifikasi" in r2_stale

    # Hitung ulang SAW -> peringatan stale hilang
    client.post("/saw/compute", follow_redirects=True)
    assert "Data berubah setelah Hitung SAW" not in client.get("/saw").data.decode("utf-8")


def test_role1_auto_increment_manual_and_excel_opsi_a(client):
    client.post("/login", data={"role": "operator_data"}, follow_redirects=False)

    # 1. Template .xlsx Raw mencantumkan petunjuk Opsi A (Kosongkan = Otomatis)
    tpl_res = client.get("/data/template.xlsx")
    assert tpl_res.status_code == 200
    tpl_wb = openpyxl.load_workbook(io.BytesIO(tpl_res.data))
    assert "Kode Alternatif (Kosongkan = Otomatis)" in str(tpl_wb["INPUT_DATA_MENTAH"].cell(1, 1).value)

    # 2. Input manual dengan auto_code=1 dan kode kosong otomatis mendapat A107 lalu A108
    base_form = {
        "npm": "24011011107",
        "angkatan": "2024",
        "unit": "Putra",
        "status": "Sah & Lengkap",
        "raw_hadir": "14",
        "raw_proker": "10",
        "del_internal": "1",
        "del_univ": "1",
        "del_kwarcab": "0",
        "del_kwarda": "0",
        "del_kwarnas": "0",
        "raw_prestasi": "Juara 3",
        "raw_sku": "20",
    }
    res1 = client.post(
        "/data/create",
        data={**base_form, "auto_code": "1", "code": "A001", "name": "Kandidat Otomatis Satu"},
        follow_redirects=True,
    )
    assert res1.status_code == 200
    assert b"A107" in res1.data and b"Kandidat Otomatis Satu" in res1.data
    assert b'data-next-code="A108"' in res1.data

    res2 = client.post(
        "/data/create",
        data={**base_form, "code": "", "npm": "24011011108", "name": "Kandidat Otomatis Dua"},
        follow_redirects=True,
    )
    assert res2.status_code == 200
    assert b"A108" in res2.data and b"Kandidat Otomatis Dua" in res2.data
    assert b'data-next-code="A109"' in res2.data

    # 3. Import Excel Raw Opsi A: baris kosong & 'AUTO' auto-increment menghindari kode eksplisit A110, tetap update A002
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "INPUT_DATA_MENTAH"
    ws.append([
        "Kode Alternatif (Kosongkan = Otomatis)", "NPM", "Nama Lengkap", "Angkatan", "Satuan (Putra/Putri)",
        "Hadir Latihan (0-16)", "Proker Diikuti (0-12)", "Delegasi Internal (x1)",
        "Delegasi Univ Lain (x2)", "Delegasi Kwarcab/Ran (x3)", "Delegasi Kwarda (x4)",
        "Delegasi Kwarnas (x5)", "Prestasi Tertinggi", "Poin SKU Pandega (0-24)",
    ])
    ws.append([None, "24011011109", "Impor Kosong Auto", 2024, "Putri", 12, 8, 1, 0, 0, 0, 0, "Juara 3", 18])
    ws.append(["AUTO", "24011011111", "Impor Keyword Auto", 2025, "Putra", 10, 6, 0, 1, 0, 0, 0, "Tidak Ada / Peserta", 16])
    ws.append(["A110", "24011011110", "Impor Eksplisit A110", 2024, "Putri", 15, 11, 1, 1, 1, 0, 0, "Juara 2", 22])

    bio = io.BytesIO()
    wb.save(bio)
    bio.seek(0)
    imp = client.post(
        "/data/import",
        data={"excel_file": (bio, "uji_auto_opsi_a.xlsx")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert imp.status_code == 200
    imp_html = imp.data.decode("utf-8")
    assert "3 kandidat baru" in imp_html
    assert "Impor Kosong Auto" in imp_html
    assert "Impor Keyword Auto" in imp_html
    assert "Impor Eksplisit A110" in imp_html
    assert 'data-next-code="A113"' in imp_html
