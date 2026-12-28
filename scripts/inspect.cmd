@echo off
rem  inspect.cmd - lihat isi layar emulator headless tanpa Android Studio.
rem
rem  Pemakaian:
rem      scripts\inspect.cmd                     screenshot + hierarki elemen
rem      scripts\inspect.cmd shot                screenshot saja
rem      scripts\inspect.cmd dump                hierarki elemen saja
rem      scripts\inspect.cmd find "Tambah Ke Troli"   cari elemen dan usulkan locator
rem      scripts\inspect.cmd current             activity aktif + versi APK
rem      scripts\inspect.cmd remote              aktifkan adb over TCP
rem
rem  Logikanya ada di inspect.ps1; berkas ini hanya pembungkus.
setlocal
set "ACTION=%~1"
if "%ACTION%"=="" set "ACTION=both"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0inspect.ps1" -Action "%ACTION%" -Needle "%~2"
exit /b %errorlevel%
