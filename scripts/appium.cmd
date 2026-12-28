@echo off
rem ============================================================================
rem  appium.cmd - kelola Appium server lokal (dari node_modules, bukan global).
rem
rem  Pemakaian:
rem      scripts\appium.cmd start    jalankan server di jendela terpisah
rem      scripts\appium.cmd stop     hentikan server
rem      scripts\appium.cmd status   cek apakah port 4723 sudah melayani
rem
rem  Log ditulis ke logs\appium-server.log - bukan ke target\ - karena "mvn clean"
rem  menghapus target di awal setiap run, tepat pada log yang justru dibutuhkan
rem  saat menelusuri kegagalan. Folder logs/ tertutup .gitignore.
rem ============================================================================
setlocal EnableDelayedExpansion

call "%~dp0_common.cmd"

set "APPIUM_PORT=4723"
set "LOG_DIR=%REPO_ROOT%\logs"
set "APPIUM_LOG=%LOG_DIR%\appium-server.log"
set "UIA2_DRIVER=appium-uiautomator2-driver@4.2.9"

set "ACTION=%~1"
if "%ACTION%"=="" set "ACTION=start"

if /I "%ACTION%"=="start"  goto :start
if /I "%ACTION%"=="stop"   goto :stop
if /I "%ACTION%"=="status" goto :status

echo [ERROR] Perintah tidak dikenal: %ACTION%
echo [INFO]  Gunakan: start ^| stop ^| status
exit /b 1

rem ---------------------------------------------------------------------------
:start
if not defined NPX_CMD (
    echo [ERROR] Node.js tidak ditemukan di PATH. Install Node.js LTS terlebih dahulu.
    exit /b 1
)
if not exist "%REPO_ROOT%\node_modules\appium" (
    echo [INFO] Dependency Appium belum terpasang, menjalankan npm install...
    call "%~dp0setup.cmd" node || exit /b 1
)

if defined SDK_ROOT (
    set "ANDROID_HOME=%SDK_ROOT%"
    set "ANDROID_SDK_ROOT=%SDK_ROOT%"
)

call :is_running
if "%RUNNING%"=="1" (
    echo [OK]   Appium sudah berjalan di port %APPIUM_PORT%.
    exit /b 0
)

echo [INFO] Memastikan driver UiAutomator2 tersedia...
pushd "%REPO_ROOT%"

rem  Appium mencatat driver terpasang di extensions.yaml lengkap dengan path
rem  absolutnya. Bila node_modules disalin dari mesin lain - yang wajar terjadi
rem  saat deploy lewat zip - manifes itu masih menunjuk folder mesin asal dan
rem  Appium menolak sesi dengan pesan "Could not find a driver installed at ...".
rem  "npm install" tidak memperbaikinya karena berkas ini bukan urusan npm.
set "APPIUM_MANIFEST=%REPO_ROOT%\node_modules\.cache\appium\extensions.yaml"
if exist "%APPIUM_MANIFEST%" (
    findstr /I /C:"installPath: %REPO_ROOT%\node_modules" "%APPIUM_MANIFEST%" >nul
    if errorlevel 1 (
        echo [INFO] Manifes driver menunjuk folder mesin lain, dibuat ulang...
        del /q "%APPIUM_MANIFEST%" >nul 2>&1
    )
)

call "%NPX_CMD%" appium driver install --source=npm "%UIA2_DRIVER%" >nul 2>&1
call "%NPX_CMD%" appium driver list --installed 2>&1 | findstr /I "uiautomator2" >nul
if errorlevel 1 (
    echo [ERROR] Driver uiautomator2 tidak tersedia.
    popd
    exit /b 1
)
rem  Terdaftar belum tentu ada berkasnya - itu justru bentuk kegagalan di atas.
if not exist "%REPO_ROOT%\node_modules\appium-uiautomator2-driver" (
    echo [ERROR] Driver uiautomator2 terdaftar tetapi foldernya tidak ada di
    echo         %REPO_ROOT%\node_modules. Hapus node_modules\.cache lalu ulangi.
    popd
    exit /b 1
)

if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"
echo [INFO] Menjalankan Appium server, log: %APPIUM_LOG%
start "Appium Server" /MIN cmd /c ""%NPX_CMD%" appium --port %APPIUM_PORT% --log "%APPIUM_LOG%" --log-timestamp"
popd

echo [INFO] Menunggu Appium siap menerima koneksi...
set /a WAITED=0
:wait_appium
call :is_running
if "%RUNNING%"=="1" (
    echo [OK]   Appium siap di http://127.0.0.1:%APPIUM_PORT%
    exit /b 0
)
if %WAITED% GEQ 60 (
    echo [ERROR] Appium tidak siap dalam 60 detik. Cek %APPIUM_LOG%
    exit /b 1
)
ping -n 4 127.0.0.1 >nul
set /a WAITED+=3
goto :wait_appium

rem ---------------------------------------------------------------------------
:stop
for /f "tokens=5" %%P in ('netstat -ano ^| findstr /R /C:"LISTENING" ^| findstr /C:":%APPIUM_PORT% "') do (
    echo [INFO] Menghentikan proses PID %%P...
    taskkill /PID %%P /T /F >nul 2>&1
)
echo [OK]   Appium dihentikan.
exit /b 0

rem ---------------------------------------------------------------------------
:status
call :is_running
if "%RUNNING%"=="1" (
    echo [OK]   Appium berjalan di port %APPIUM_PORT%.
) else (
    echo [WARN] Appium tidak berjalan di port %APPIUM_PORT%.
)
exit /b 0

rem ---------------------------------------------------------------------------
:is_running
set "RUNNING=0"
netstat -ano | findstr /R /C:"LISTENING" | findstr /C:":%APPIUM_PORT% " >nul 2>&1
if not errorlevel 1 set "RUNNING=1"
exit /b 0
