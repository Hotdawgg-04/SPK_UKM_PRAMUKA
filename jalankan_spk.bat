@echo off
title SPK Pemilihan Ketua UKM Pramuka (AHP-SAW)
echo ============================================================
echo   SPK Pemilihan Ketua UKM Pramuka (Metode Hybrid AHP-SAW)
echo   Mode Lokal Portable (Zero-XAMPP)
echo ============================================================
echo.

if exist ".venv\Scripts\activate.bat" (
    call ".venv\Scripts\activate.bat"
)

echo Menyalakan server Flask pada http://127.0.0.1:5000 ...
start "" http://127.0.0.1:5000
python app.py
pause
