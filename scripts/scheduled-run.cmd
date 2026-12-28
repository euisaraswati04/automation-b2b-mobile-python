@echo off
rem ============================================================================
rem  scheduled-run.cmd - entry point untuk Windows Task Scheduler.
rem
rem  Pemakaian:
rem      scripts\scheduled-run.cmd            profil emulator (default)
rem      scripts\scheduled-run.cmd device
rem
rem  Bedanya dengan run.cmd: berkas ini menyiapkan prasyarat yang di laptop
rem  dikerjakan manusia - memastikan emulator hidup dan APK terbaru terpasang -
rem  lalu mencatat hasilnya ke target\schedule.log. run.cmd sendiri tidak
rem  melakukan itu supaya tetap ringan saat dipakai berulang kali saat ngoding.
rem
rem  Kegagalan dilaporkan lewat exit code; Task Scheduler menampilkannya sebagai
rem  "Last Run Result" pada daftar task.
rem ============================================================================
setlocal EnableDelayedExpansion

set "SCRIPT_DIR=%~dp0"
call "%SCRIPT_DIR%_common.cmd"

set "PROFILE=%~1"
if "%PROFILE%"=="" set "PROFILE=emulator"

if not exist "%REPO_ROOT%\target" mkdir "%REPO_ROOT%\target"
set "SCHEDULE_LOG=%REPO_ROOT%\target\schedule.log"
set "LOCK=%REPO_ROOT%\target\run.lock"
set "STAMP=%DATE% %TIME%"

rem  Suite tidak thread-safe - driver disimpan di field static - sehingga dua run
rem  bersamaan akan saling merebut sesi Appium. Kunci berkas ini melengkapi
rem  -MultipleInstances IgnoreNew pada task, yang hanya menjaga antar task.
if exist "%LOCK%" (
    echo %STAMP% SKIP run sebelumnya masih berjalan>> "%SCHEDULE_LOG%"
    echo [SKIP] Run sebelumnya masih berjalan. Hapus %LOCK% bila itu sisa run yang mati.
    exit /b 0
)
echo %STAMP%> "%LOCK%"

rem  Emulator TIDAK dinyalakan dari sini. Di server ini emulator dijalankan bermode
rem  jendela dari sesi login, sedangkan task terjadwal berjalan di session 0 yang tidak
rem  bisa menggambar jendela - menyalakannya dari sini hanya akan menghasilkan emulator
rem  headless kedua yang tidak dikehendaki. Karena itu ketiadaan device dilaporkan
rem  sebagai kegagalan dengan tindakan yang jelas, bukan ditambal diam-diam.
call "%ADB_EXE%" devices | findstr /R /C:"	device$" >nul
if errorlevel 1 (
    echo [ERROR] Tidak ada device di adb. Nyalakan emulator dari sesi login:
    echo         scripts\emulator.cmd window
    echo %STAMP% FAIL emulator tidak aktif>> "%SCHEDULE_LOG%"
    del "%LOCK%" >nul 2>&1
    exit /b 1
)

rem  Selesai dalam hitungan detik bila isi folder apk\ tidak berubah.
call "%SCRIPT_DIR%app.cmd" sync

call "%SCRIPT_DIR%run.cmd" %PROFILE%
set "RESULT=%errorlevel%"

del "%LOCK%" >nul 2>&1
if "%RESULT%"=="0" (
    echo %STAMP% OK>> "%SCHEDULE_LOG%"
) else (
    echo %STAMP% FAIL exit=%RESULT%>> "%SCHEDULE_LOG%"
)
exit /b %RESULT%
