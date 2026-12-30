@echo off
setlocal
set "ROOT=%~dp0"
set "PYTHON=%ROOT%.venv\Scripts\python.exe"

if not exist "%PYTHON%" (
    echo MARVIN's project environment is missing.
    echo Create it with: py -3.12 -m venv .venv
    echo Then install dependencies with: .venv\Scripts\python.exe -m pip install -r requirements-desktop.txt
    pause
    exit /b 1
)

"%PYTHON%" -c "import sounddevice, vosk, pyttsx3" >nul 2>nul
if errorlevel 1 (
    echo Voice packages are not installed in MARVIN's project environment.
    echo Run: .venv\Scripts\python.exe -m pip install -r requirements-desktop.txt
    pause
    exit /b 1
)

pushd "%ROOT%"
"%PYTHON%" main.py
set "EXIT_CODE=%ERRORLEVEL%"
popd
exit /b %EXIT_CODE%
