@echo off
setlocal
rem Capstone v4 - lanceur rapide (application Streamlit, modele local embarque)
rem Utilise des chemins relatifs a ce fichier (%~dp0).
cd /d "%~dp0"

set "API_URL="
set "VENV_PY=.venv\Scripts\python.exe"

if not exist "%VENV_PY%" (
  echo.
  echo [!] Environnement .venv absent : creation en cours...
  py -3.13 -m venv .venv >nul 2>nul
  if not exist "%VENV_PY%" (
    python -m venv .venv
  )
  if not exist "%VENV_PY%" goto :fail
)

if not exist ".venv\Scripts\streamlit.exe" (
  echo.
  echo [i] Installation des dependances ^(requirements.txt^)...
  "%VENV_PY%" -m pip install -r requirements.txt
  if errorlevel 1 goto :fail
)

echo.
echo  Capstone v4 - Estimation des prix des voitures d'occasion
echo  Application : http://localhost:8501   (Ctrl+C pour arreter)
echo.

"%VENV_PY%" -m streamlit run app\app.py --server.port 8501 --server.address localhost --browser.gatherUsageStats false
if errorlevel 1 goto :fail
exit /b 0

:fail
echo.
echo [!] Le lancement a echoue. Verifiez Python 3.13 puis relancez :
echo     python -m venv .venv
echo     .venv\Scripts\python -m pip install -r requirements.txt
pause
exit /b 1
