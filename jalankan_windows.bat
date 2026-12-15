@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (echo Jalankan instal_windows.bat terlebih dahulu. & pause & exit /b 1)
.venv\Scripts\python.exe -m streamlit run app.py
pause
