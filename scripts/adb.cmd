@echo off
rem  adb.cmd - jalankan adb dari SDK yang di-resolve _common.cmd.
rem  Contoh: scripts\adb.cmd devices -l
setlocal
call "%~dp0_common.cmd"
if not defined ADB_EXE (
    echo [ERROR] adb tidak ditemukan. Jalankan: scripts\setup.cmd platform-tools
    exit /b 1
)
"%ADB_EXE%" %*
exit /b %errorlevel%
