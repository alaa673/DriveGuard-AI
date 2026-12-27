@echo off
cd /d "%~dp0"
python -m venv .venv || goto fail
.venv\Scripts\python.exe -m pip install --upgrade pip || goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto fail
echo Installation complete. Run start.bat.
pause
exit /b 0
:fail
echo Installation failed. Check Python and internet connection.
pause
exit /b 1
