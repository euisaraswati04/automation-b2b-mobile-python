@echo off
rem  diagnose.cmd - kumpulkan diagnostik environment ke target\diagnostics\<timestamp>.
rem  Contoh: scripts\diagnose.cmd            (AVD default b2b-headless)
rem          scripts\diagnose.cmd nama-avd
setlocal
set "AVD=%~1"
if "%AVD%"=="" set "AVD=b2b-headless"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0diagnose.ps1" -AvdName "%AVD%"
exit /b %errorlevel%
