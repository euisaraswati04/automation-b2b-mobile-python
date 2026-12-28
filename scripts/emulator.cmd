@echo off
rem ============================================================================
rem  emulator.cmd - kelola Android emulator headless tanpa Android Studio.
rem
rem  Pemakaian:
rem      scripts\emulator.cmd create    buat AVD (idempoten, --force menimpa)
rem      scripts\emulator.cmd start     jalankan headless lalu tunggu boot selesai
rem      scripts\emulator.cmd window    sama, tetapi jendela emulator ditampilkan
rem      scripts\emulator.cmd stop      matikan emulator yang sedang jalan
rem      scripts\emulator.cmd status    tampilkan daftar AVD dan device aktif
rem
rem  Nama AVD dapat diganti lewat environment variable AVD_NAME.
rem  Flag yang dipakai saat start dipilih untuk mesin tanpa GPU:
rem      -gpu swiftshader_indirect   rendering software, tidak butuh GPU sama sekali
rem      -no-audio -no-boot-anim     hemat CPU dan mempercepat boot
rem      Quick Boot aktif: keadaan dipulihkan dari snapshot bila ada
rem      -no-window                  hanya pada mode "start"; pada mode "window"
rem                                  flag ini dilepas sehingga layar terlihat
rem
rem  "-no-window" dan "-gpu" saling bebas: yang pertama menentukan apakah jendela
rem  digambar, yang kedua menentukan siapa yang menggambar. Karena itu mode window
rem  tetap aman di mesin tanpa GPU - rendering tetap dikerjakan CPU lewat
rem  SwiftShader. Syaratnya hanya satu: harus ada sesi desktop interaktif. Di
rem  server, mode window hanya bisa dipakai saat Anda RDP; scheduled task yang
rem  berjalan tanpa sesi login wajib memakai mode headless.
rem ============================================================================
setlocal EnableDelayedExpansion

call "%~dp0_common.cmd"

if not defined AVD_NAME set "AVD_NAME=b2b-headless"
rem  API 30 (Android 11), bukan yang terbaru. Aplikasi B2B ber-minSdk 21 sehingga bebas
rem  memilih, dan citra yang lebih baru membawa banyak layanan latar - AiAi, Chimera,
rem  pembaruan Play Services - yang di server tanpa GPU ikut berebut inti dengan aplikasi
rem  saat startup. Pada mesin itu aplikasi sampai gagal menyelesaikan inisialisasinya dan
rem  dimatikan Android dengan alasan "Timed out while trying to bind".
rem  Dapat ditimpa lewat environment variable ANDROID_API bila perlu menguji versi lain.
if not defined ANDROID_API set "ANDROID_API=30"
set "SYSTEM_IMAGE=system-images;android-%ANDROID_API%;google_apis;x86_64"
rem  Profil device sengaja yang sederhana: layar 1080x1920 tanpa display cutout
rem  dan tanpa sudut membulat. Profil modern (Pixel 6/9) menggambar header
rem  aplikasi sampai ke area cutout sehingga tombol di pojok atas tidak dapat
rem  disentuh - sentuhan diserap window sistem dan test gagal tanpa sebab jelas.
set "DEVICE_PROFILE=pixel_2"
set "BOOT_TIMEOUT=300"

rem  emulator.exe harus memakai SDK tempat ia berada agar menemukan system image.
set "ANDROID_SDK_ROOT=%EMULATOR_SDK%"
set "ANDROID_HOME=%EMULATOR_SDK%"

set "ACTION=%~1"
if "%ACTION%"=="" set "ACTION=status"

rem  WINDOW_FLAGS adalah satu-satunya perbedaan antara mode headless dan window.
set "WINDOW_FLAGS="
set "MODE_LABEL=window"
set "START_STYLE="

rem  Quick Boot: emulator memulihkan keadaan dari snapshot alih-alih boot dari nol.
rem  Boot dingin pada mesin tanpa GPU memakan menit; pemulihan snapshot belasan detik.
rem  Snapshot ditulis saat emulator dimatikan lewat "emulator.cmd stop", jadi start
rem  pertama sesudah AVD dibuat tetap dingin - sesudah itu tidak lagi.
rem  Tambahkan argumen "cold" untuk memaksa boot dari nol, mis. setelah system image
rem  diganti atau bila snapshot dicurigai rusak: scripts\emulator.cmd start cold
set "SNAPSHOT_FLAGS="
if /I "%~2"=="cold" (
    set "SNAPSHOT_FLAGS=-no-snapshot-load"
    echo [INFO] Boot dingin diminta - snapshot tidak dipulihkan.
)

if /I "%ACTION%"=="create" goto :create
if /I "%ACTION%"=="start"  goto :start
if /I "%ACTION%"=="stop"   goto :stop
if /I "%ACTION%"=="status" goto :status
if /I "%ACTION%"=="window" goto :start
if /I "%ACTION%"=="headless" (
    set "WINDOW_FLAGS=-no-window"
    set "MODE_LABEL=headless"
    set "START_STYLE=/MIN"
    goto :start
)

echo [ERROR] Perintah tidak dikenal: %ACTION%
echo [INFO]  Gunakan: create ^| start ^| window ^| headless ^| stop ^| status
exit /b 1

rem ---------------------------------------------------------------------------
:create
if not defined AVDMANAGER_CMD (
    echo [ERROR] avdmanager belum ada. Jalankan dulu: scripts\setup.cmd emulator
    exit /b 1
)
echo [INFO] Membuat AVD "%AVD_NAME%" dari %SYSTEM_IMAGE%...
echo no | call "%AVDMANAGER_CMD%" create avd --name "%AVD_NAME%" --package "%SYSTEM_IMAGE%" --device "%DEVICE_PROFILE%" --force
if errorlevel 1 echo [ERROR] Gagal membuat AVD. & exit /b 1

rem Naikkan RAM dan heap supaya aplikasi B2B tidak kehabisan memori.
set "AVD_CONFIG=%ANDROID_AVD_HOME%\%AVD_NAME%.avd\config.ini"
if exist "%AVD_CONFIG%" (
    powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0avd-config.ps1" -ConfigPath "%AVD_CONFIG%"
    if errorlevel 1 echo [ERROR] Gagal menyesuaikan config.ini AVD. & exit /b 1
    echo [OK]   config.ini disesuaikan: RAM 4096 MB, heap 512 MB, GPU swiftshader.
)
echo [OK]   AVD "%AVD_NAME%" siap. Jalankan: scripts\emulator.cmd start
exit /b 0

rem ---------------------------------------------------------------------------
:start
if not defined EMULATOR_EXE (
    echo [ERROR] emulator.exe belum ada. Jalankan dulu: scripts\setup.cmd emulator
    exit /b 1
)
if not defined ADB_EXE (
    echo [ERROR] adb tidak ditemukan. Jalankan dulu: scripts\setup.cmd platform-tools
    exit /b 1
)

echo [INFO] Menghidupkan adb server...
call "%ADB_EXE%" start-server >nul

rem  Posisi dan skala jendela ditegakkan ulang setiap start: emulator menimpa
rem  emulator-user.ini saat ditutup, jadi setelan ini tidak bertahan bila hanya ditulis
rem  sekali. Tanpa ini, jendela terbuka melebihi tinggi layar lalu berpindah ke atas
rem  sehingga sebagian keluar dari area yang terlihat.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0avd-window.ps1" -AvdName "%AVD_NAME%"
if errorlevel 1 echo [WARN] Gagal menyetel posisi jendela emulator; lanjut tanpa itu.

echo [INFO] Menjalankan emulator "%AVD_NAME%" dalam mode !MODE_LABEL!...
start "Android Emulator (%AVD_NAME%)" !START_STYLE! "%EMULATOR_EXE%" -avd "%AVD_NAME%" ^
    !WINDOW_FLAGS! !SNAPSHOT_FLAGS! -gpu swiftshader_indirect -no-audio -no-boot-anim ^
    -netdelay none -netspeed full

echo [INFO] Menunggu device terdaftar di adb...
call "%ADB_EXE%" wait-for-device
if errorlevel 1 echo [ERROR] Emulator tidak pernah terdaftar di adb. & exit /b 1

echo [INFO] Menunggu boot selesai (maksimal %BOOT_TIMEOUT% detik)...
set /a WAITED=0
:wait_boot
for /f "usebackq tokens=* delims=" %%B in (`call "%ADB_EXE%" shell getprop sys.boot_completed 2^>nul`) do set "BOOTED=%%B"
set "BOOTED=%BOOTED: =%"
if "%BOOTED%"=="1" goto :booted
if %WAITED% GEQ %BOOT_TIMEOUT% (
    echo [ERROR] Timeout menunggu boot. Jalankan scripts\diagnose.cmd untuk detail.
    exit /b 1
)
ping -n 6 127.0.0.1 >nul
set /a WAITED+=5
goto :wait_boot

:booted
echo [OK]   Emulator siap.
call "%ADB_EXE%" shell settings put global window_animation_scale 0 >nul 2>&1
call "%ADB_EXE%" shell settings put global transition_animation_scale 0 >nul 2>&1
call "%ADB_EXE%" shell settings put global animator_duration_scale 0 >nul 2>&1
echo [INFO] Animasi sistem dimatikan agar test lebih deterministik.

rem  Proses Bluetooth pada system image google_apis kerap crash di emulator yang jalan
rem  di atas VM tanpa perangkat Bluetooth. Dialog "Bluetooth keeps stopping" yang muncul
rem  bersifat modal dan menutupi seluruh aplikasi, sehingga setiap locator gagal - bukan
rem  sekadar mengganggu tampilan. Layanan ini tidak dipakai aplikasi B2B, jadi dimatikan.
call "%ADB_EXE%" shell pm disable-user --user 0 com.android.bluetooth >nul 2>&1
call "%ADB_EXE%" shell pm disable-user --user 0 com.google.android.bluetooth >nul 2>&1
call "%ADB_EXE%" shell settings put global bluetooth_on 0 >nul 2>&1
echo [INFO] Layanan Bluetooth dimatikan agar dialog crash-nya tidak menutupi aplikasi.

rem  Dialog kesalahan sistem ("... isn't responding", "... keeps stopping") bersifat
rem  modal dan menutupi seluruh layar. Pada run terjadwal tidak ada yang bisa menekan
rem  "Wait", jadi dialognya harus tidak pernah muncul - bukan ditangani belakangan.
rem  Aplikasi yang macet tetap membuat test gagal, tetapi gagal pada langkahnya sendiri
rem  dengan bukti screenshot, bukan tertutup kotak dialog yang menelan semua locator.
call "%ADB_EXE%" shell settings put global hide_error_dialogs 1 >nul 2>&1
call "%ADB_EXE%" shell settings put secure anr_show_background 0 >nul 2>&1

rem  Layar tidak boleh padam atau terkunci di tengah run yang tidak ditunggui.
call "%ADB_EXE%" shell settings put system screen_off_timeout 2147483647 >nul 2>&1
call "%ADB_EXE%" shell settings put global stay_on_while_plugged_in 3 >nul 2>&1
call "%ADB_EXE%" shell locksettings set-disabled true >nul 2>&1

rem  Pemakai CPU yang tidak dibutuhkan aplikasi B2B. Google Play Services (gms) TIDAK
rem  disentuh - aplikasi memakainya. Yang dimatikan hanya etalase Play Store dan
rem  aplikasi pencarian Google, keduanya rutin bangun sendiri di latar belakang.
call "%ADB_EXE%" shell pm disable-user --user 0 com.android.vending >nul 2>&1
call "%ADB_EXE%" shell pm disable-user --user 0 com.google.android.googlequicksearchbox >nul 2>&1
call "%ADB_EXE%" shell settings put global wifi_scan_always_enabled 0 >nul 2>&1
echo [INFO] Dialog kesalahan sistem, layar padam, dan layanan latar tak terpakai dimatikan.
call "%ADB_EXE%" devices -l
exit /b 0

rem ---------------------------------------------------------------------------
:stop
if not defined ADB_EXE echo [ERROR] adb tidak ditemukan. & exit /b 1
for /f "skip=1 tokens=1" %%D in ('call "%ADB_EXE%" devices') do (
    echo %%D | findstr /B /C:"emulator-" >nul && (
        echo [INFO] Mematikan %%D...
        call "%ADB_EXE%" -s %%D emu kill >nul 2>&1
    )
)
echo [OK]   Perintah shutdown terkirim.
exit /b 0

rem ---------------------------------------------------------------------------
:status
echo === AVD tersedia ===
rem  emulator -list-avds cukup untuk sekadar melihat daftar; avdmanager hanya
rem  dibutuhkan saat membuat AVD baru.
if defined EMULATOR_EXE (
    "%EMULATOR_EXE%" -list-avds
) else if defined AVDMANAGER_CMD (
    call "%AVDMANAGER_CMD%" list avd -c
) else (
    echo [WARN] emulator dan avdmanager belum terinstal.
)
echo.
echo === Device terhubung ===
if defined ADB_EXE (
    call "%ADB_EXE%" devices -l
) else (
    echo [WARN] adb belum terinstal.
)
exit /b 0
