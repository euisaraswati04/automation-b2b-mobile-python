@echo off
rem ============================================================================
rem  run.cmd - entry point menjalankan pytest suite Appium Python.
rem
rem  Pemakaian:
rem      scripts\run.cmd emulator                    (suite harian: Login, Home, Search)
rem      scripts\run.cmd device                      (suite harian di HP fisik)
rem      scripts\run.cmd emulator -m scenarios       (29 skenario transaksi)
rem      scripts\run.cmd emulator -m scenarios --scenarios=1-10
rem ============================================================================
setlocal EnableDelayedExpansion
set "SCRIPT_DIR=%~dp0"
call "%SCRIPT_DIR%_common.cmd"

set "PROFILE=%~1"
if "%PROFILE%"=="" set "PROFILE=emulator"

set "PYTEST_ARGS="
set "ALL_ARGS=%*"
if defined ALL_ARGS for /f "tokens=1*" %%A in ("%ALL_ARGS%") do set "PYTEST_ARGS=%%B"
if not defined PYTEST_ARGS set "PYTEST_ARGS=-m daily"

if exist "%REPO_ROOT%\.venv\Scripts\python.exe" (
    set "PYTHON_EXE=%REPO_ROOT%\.venv\Scripts\python.exe"
) else (
    set "PYTHON_EXE=python"
)

echo === 1/3 Appium ===
call "%SCRIPT_DIR%appium.cmd" start || exit /b 1

echo.
echo === 2/3 Device ===
call "%ADB_EXE%" devices | findstr /R /C:"	device$" >nul
if errorlevel 1 (
    echo [ERROR] Tidak ada device/emulator dengan status "device" di adb.
    call "%ADB_EXE%" devices -l
    exit /b 1
)

echo.
echo === 3/3 pytest (profil: %PROFILE%^) ===
pushd "%REPO_ROOT%"
"%PYTHON_EXE%" -m pytest --profile=%PROFILE% %PYTEST_ARGS%
set "EXIT_CODE=%errorlevel%"
popd

if "%EXIT_CODE%"=="0" (
    echo [OK] Suite selesai tanpa kegagalan.
) else (
    echo [FAIL] Suite gagal (exit=%EXIT_CODE%). Screenshot: target\screenshots
)
exit /b %EXIT_CODE%
