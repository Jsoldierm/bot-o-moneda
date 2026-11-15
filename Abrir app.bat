@echo off
rem ============================================================
rem  Abre la app "Bot o moneda?" con doble clic.
rem  La primera vez prepara Python y las librerias (tarda unos minutos).
rem ============================================================
chcp 65001 > nul
cd /d "%~dp0"
title Bot o moneda - app

if not exist ".venv\Scripts\python.exe" (
    echo Preparando el entorno por primera vez. Puede tardar unos minutos...
    where py > nul 2>&1 && (py -3 -m venv .venv) || (python -m venv .venv)
    if not exist ".venv\Scripts\python.exe" (
        echo.
        echo No encuentro Python. Instala Python 3.12 desde https://www.python.org
        echo y marca la casilla "Add Python to PATH". Luego vuelve a abrir este archivo.
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)

echo.
echo Abriendo la app en tu navegador: http://localhost:8501
echo Para cerrarla, cierra esta ventana negra.
echo.
rem Abre el navegador a los 5 segundos, cuando la app ya esta lista
start "" /min cmd /c "ping -n 6 127.0.0.1 > nul & start http://localhost:8501"
".venv\Scripts\python.exe" -m streamlit run app.py
pause
