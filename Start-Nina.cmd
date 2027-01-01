@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "PYTHONHOME="
set "PYTHONPATH="
set "NINA_PY=.venv\Scripts\python.exe"
set "NINA_CHECK=import sys,struct; sys.exit(not ((3,11) <= sys.version_info[:2] <= (3,13) and struct.calcsize('P') == 8))"
if exist "%NINA_PY%" (
    "%NINA_PY%" -c "%NINA_CHECK%" >nul 2>&1
    if not errorlevel 1 goto setup
)
if exist .venv set "NINA_PY=.nina-data\desktop-env\Scripts\python.exe"
if exist "%NINA_PY%" (
    "%NINA_PY%" -c "%NINA_CHECK%" >nul 2>&1
    if not errorlevel 1 goto setup
)
set "NINA_ENV=.venv"
if exist .venv set "NINA_ENV=.nina-data\desktop-env"
for %%V in (3.12 3.11 3.13) do (
    py -%%V -c "%NINA_CHECK%" >nul 2>&1
    if not errorlevel 1 (
        py -%%V -m venv "%NINA_ENV%"
        if not errorlevel 1 goto setup
    )
)
set "BOOT_PY=%LocalAppData%\Programs\Python\Python312\python.exe"
if exist "%BOOT_PY%" goto create
for /f "delims=" %%P in ('where python.exe 2^>nul ^| findstr /i /v /l "WindowsApps"') do (
    "%%P" -c "%NINA_CHECK%" >nul 2>&1
    if not errorlevel 1 (
        "%%P" -m venv "%NINA_ENV%"
        if not errorlevel 1 goto setup
    )
)
echo Installing Python 3.12 for this Windows user...
powershell.exe -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; $p=Join-Path $env:TEMP (([guid]::NewGuid().ToString())+'.exe'); try { Invoke-WebRequest -UseBasicParsing 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe' -OutFile $p; if((Get-FileHash $p -Algorithm SHA256).Hash -ne '67b5635e80ea51072b87941312d00ec8927c4db9ba18938f7ad2d27b328b95fb'){throw 'Python installer checksum failed'}; $r=Start-Process $p -ArgumentList '/quiet InstallAllUsers=0 Include_launcher=0 Include_test=0 PrependPath=0 Include_pip=1' -Wait -PassThru; if($r.ExitCode -ne 0){throw 'Python installation failed'} } finally { Remove-Item $p -Force -ErrorAction SilentlyContinue }"
if errorlevel 1 goto problem
:create
"%BOOT_PY%" -m venv "%NINA_ENV%"
if errorlevel 1 goto problem
:setup
if not defined PLAYWRIGHT_BROWSERS_PATH set "PLAYWRIGHT_BROWSERS_PATH=%LOCALAPPDATA%\Nina\runtime\browsers"
echo Nina - checking desktop tools, browser, Git worktrees, voice profiles and models...
"%NINA_PY%" scripts\bootstrap_desktop.py
if errorlevel 1 goto problem
popd
exit /b 0
:problem
echo Nina stopped. Check the message above and relaunch to retry.
popd
pause
exit /b 1
