@echo off
rem  app.cmd - kelola APK aplikasi B2B di perangkat uji.
rem
rem  Pemakaian:
rem      scripts\app.cmd status                  versi terpasang + status Play Store
rem      scripts\app.cmd pull                    arsipkan APK terpasang ke target\apk
rem      scripts\app.cmd install <folder>        pasang/perbarui dari folder tertentu
rem      scripts\app.cmd sync                    pasang isi folder apk\ bila berubah
rem      scripts\app.cmd sync force              pasang ulang walau isi folder sama
rem      scripts\app.cmd freeze                  kunci versi (matikan Play Store)
rem      scripts\app.cmd unfreeze                buka kunci versi
rem
rem  Logikanya ada di app.ps1; berkas ini hanya pembungkus.
setlocal
set "ACTION=%~1"
if "%ACTION%"=="" set "ACTION=status"

set "PS1=%~dp0app.ps1"
if /I "%~2"=="force" (
    powershell -NoProfile -ExecutionPolicy Bypass -File "%PS1%" -Action "%ACTION%" -Force
) else (
    powershell -NoProfile -ExecutionPolicy Bypass -File "%PS1%" -Action "%ACTION%" -Source "%~2"
)
exit /b %errorlevel%
