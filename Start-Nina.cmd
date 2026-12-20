@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "NINA_PY=.venv\Scripts\python.exe"
if exist "%NINA_PY%" goto check
where py >nul 2>&1
if errorlevel 1 (
    python -m venv .venv
) else (
    py -3 -m venv .venv
)
if errorlevel 1 goto problem
:check
"%NINA_PY%" -c "import sys; sys.exit(sys.version_info < (3, 11))"
if errorlevel 1 goto problem
"%NINA_PY%" -c "import nina, keyring, webrtcvad, PySide6.QtMultimedia, PySide6.QtQuick" >nul 2>&1
if not errorlevel 1 goto launch
"%NINA_PY%" -m pip install -e ".[desktop]"
if errorlevel 1 goto problem
:launch
if defined NINA_OLLAMA_EXECUTABLE "%NINA_PY%" scripts\start_local_ollama.py
"%NINA_PY%" -m nina
if errorlevel 1 goto problem
popd
exit /b 0
:problem
echo Nina could not start. Check Python 3.11 or later and the error above.
popd
pause
exit /b 1
