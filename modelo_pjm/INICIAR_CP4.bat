@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv
  if errorlevel 1 goto error
)
if not exist ".venv\libs-cp4-v1" (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto error
  type nul > ".venv\libs-cp4-v1"
)
".venv\Scripts\python.exe" narrative.py
if errorlevel 1 goto error
echo Abre en Chrome http://127.0.0.1:7860
".venv\Scripts\python.exe" app.py
if errorlevel 1 goto error
exit /b 0
:error
echo Revisa que Python 3.12 este instalado y que tengas conexion a Internet.
pause
exit /b 1
