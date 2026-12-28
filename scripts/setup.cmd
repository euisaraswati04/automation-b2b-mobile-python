@echo off
rem ============================================================================
rem  setup.cmd - siapkan virtual environment Python & dependency pytest/Appium.
rem ============================================================================
setlocal
for %%I in ("%~dp0..") do set "REPO_ROOT=%%~fI"

pushd "%REPO_ROOT%"
if not exist ".venv\Scripts\python.exe" (
    echo [INFO] Membuat virtual environment .venv...
    python -m venv .venv || (popd & exit /b 1)
)
echo [INFO] Menginstal dependency Python dari requirements.txt...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt || (popd & exit /b 1)

if not exist "config\config.local.properties" if exist "config\config.local.properties.example" (
    copy "config\config.local.properties.example" "config\config.local.properties" >nul
    echo [INFO] config\config.local.properties dibuat dari example - silakan sesuaikan kredensial.
)
popd
echo [OK] Setup Python selesai.
exit /b 0
