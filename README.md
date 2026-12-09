# SPK Pemilihan Ketua UKM Pramuka (Metode Hybrid AHP–SAW)

Aplikasi Sistem Pendukung Keputusan (SPK) untuk seleksi **Anggota Terbaik & Kandidat Bakal Calon Ketua UKM Pramuka UPN "Veteran" Jawa Timur** menggunakan metode **AHP** (*Analytical Hierarchy Process*) dan **SAW** (*Simple Additive Weighting*).

## Fitur Utama & Arsitektur UI/UX
- **Brand Design System *Coklat Pramuka Heritage***: Sidebar *Espresso Bark* (`#1F140E`), aksen *Kwarnas Amber Gold* (`#F59E0B`), warna primer *Coklat Pramuka* (`#7C441E`), dan kanvas *Warm Ivory* (`#FAF6F0`).
- **RBAC Praktis 2 Role**:
  - **Role 1 — Operator Data** (*Giat Ops / Tekpram / Sekretaris*): Manajemen & validasi dataset C1–C5.
  - **Role 2 — Tim Formatur** (*BPH & Ketua Bidang*): Pembobotan prioritas AHP, pemeringkatan SAW + Breakdown, uji sensitivitas, plotting 10/4 Putra & Putri, mode privasi pleno, dan menu audit rumus.
- **UX Berlapis (*Progressive Disclosure*)**:
  - Layar harian menampilkan hasil akhir, persentase bobot, serta slider bahasa sehari-hari agar pengurus tidak terbebani rumus mentah.
  - Tombol **`[Breakdown]`** per kandidat memunculkan laci kontribusi $R_{ij} \times w_j$.
  - Menu terpisah **`Audit Rumus AHP–SAW`** menyajikan seluruh langkah matriks 5×5, $\lambda_{\text{maks}}$, CI, CR, normalisasi $R$, dan skor akhir $V_i$.

## Cara Menjalankan Secara Lokal
```powershell
pip install -r requirements.txt
python app.py
```
Atau klik dua kali file `jalankan_spk.bat`, lalu buka `http://127.0.0.1:5000`.
