# SPK Pemilihan Ketua UKM Pramuka (Metode Hybrid AHP–SAW)

Aplikasi Sistem Pendukung Keputusan (SPK) berbasis **Python Flask + SQLite + Flask-Login + OpenPyXL** untuk seleksi **Kandidat Ketua & Anggota Terbaik UKM Pramuka UPN "Veteran" Jawa Timur** menggunakan metode **AHP** (*Analytical Hierarchy Process*) dan **SAW** (*Simple Additive Weighting*).

## Arsitektur & Fitur Utama
- **Design System *Coklat Pramuka Heritage* (Selaras Hi-Fi Figma)**: Sidebar *Espresso Bark* (`#1F140E`), aksen *Kwarnas Amber Gold* (`#F59E0B`), warna primer *Coklat Pramuka* (`#7C441E`), kanvas *Warm Ivory* (`#FAF6F0`), dan *Progressive Disclosure* (hasil harian bersih + *Breakdown Drawer* + halaman *Audit Rumus* persis lembar Excel).
- **Database Lokal Portable SQLite (`spk_pramuka.db`)**: Otomatis men-*seed* **106 kandidat aktif (`A001–A106`)**, 5 kriteria tetap (`C1–C5`), 2 akun RBAC terenkripsi (*Werkzeug password hash*), sesi AHP (`25` sel perbandingan), skenario sensitivitas (`S0–S10`), dan daftar `Shortlist 8 Besar Final`.
- **RBAC Praktis 2 Role Ketat**:
  - **Role 1 — Operator Data & Semi-Admin Privasi** (`giatops.admin@racana` / `pramuka2026`): Input/edit/hapus & **Impor Excel (`.xlsx`) data mentah** dengan konversi otomatis ke skala `C1–C5`, unduh `Template .xlsx (Raw)`, tampil Dual Tabel (Mentah & Kriteria), serta kontrol eksklusif **Mode Privasi Global** (berdampak ke Role 1 & Role 2). Terkunci (`403`) dari AHP, SAW, Audit, Sensitivitas, 8 Besar, & Ekspor hasil `.xlsx`.
  - **Role 2 — Tim Formatur / BPH** (`formatur.ketua@racana` / `pramuka2026`): *Read-Only* data mentah/kriteria & sensor privasi, atur lalu **Kunci Bobot AHP** (`CR <= 10%`) $\rightarrow$ tekan **Hitung Peringkat SAW Sekarang** $\rightarrow$ Audit Rumus Excel $\rightarrow$ Uji Sensitivitas (`S0–S10`) $\rightarrow$ Konfirmasi **Shortlist 8 Besar Final** (gabungan Putra & Putri untuk 1 Ketua UKM) $\rightarrow$ **Ekspor Rekapitulasi `.xlsx` Terbuka**.

## Cara Menjalankan Secara Lokal (Zero-XAMPP)
```powershell
pip install -r requirements.txt
python app.py
```
Atau klik dua kali `jalankan_spk.bat`, lalu buka `http://127.0.0.1:5000`.

## Menjalankan Unit Test & Golden Benchmark
```powershell
pytest -v
```
