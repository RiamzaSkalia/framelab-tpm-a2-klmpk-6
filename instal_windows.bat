@echo off
cd /d "%~dp0"
python --version || (echo Python belum tersedia. Instal Python dan centang Add Python to PATH. & pause & exit /b 1)
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if not exist ".venv\Scripts\python.exe" (echo Gagal membuat virtual environment. & pause & exit /b 1)
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (echo Instalasi gagal. Periksa koneksi internet dan pesan error. & pause & exit /b 1)
echo Instalasi selesai. Buka jalankan_windows.bat.
pause
