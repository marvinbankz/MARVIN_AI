@echo off
setlocal
set "ROOT=%~dp0"
set "PYTHON=%ROOT%.venv\Scripts\python.exe"
set "MODEL=%ROOT%models\vosk-model-small-en-us-0.15"

if not exist "%PYTHON%" (
    echo Create .venv and install requirements-desktop.txt first.
    exit /b 1
)

pushd "%ROOT%"
if exist "%MODEL%\am" (
    "%PYTHON%" -m PyInstaller --clean --noconfirm --windowed --onedir --name MARVIN_AI --hidden-import sounddevice --hidden-import vosk --collect-all _sounddevice_data --collect-all vosk --collect-all pyttsx3 --add-data "%MODEL%;models\vosk-model-small-en-us-0.15" main.py
) else (
    "%PYTHON%" -m PyInstaller --clean --noconfirm --windowed --onedir --name MARVIN_AI --hidden-import sounddevice --hidden-import vosk --collect-all _sounddevice_data --collect-all vosk --collect-all pyttsx3 main.py
)
if errorlevel 1 (
    popd
    exit /b 1
)

where ISCC.exe >nul 2>nul
if errorlevel 1 (
    echo Portable app built at dist\MARVIN_AI. Install Inno Setup to also create the Setup.exe installer.
    popd
    exit /b 0
)

ISCC.exe installer.iss
if errorlevel 1 (
    popd
    exit /b 1
)
popd
endlocal
