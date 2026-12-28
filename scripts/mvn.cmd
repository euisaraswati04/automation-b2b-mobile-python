@echo off
rem  mvn.cmd - jalankan Maven portable dari tools/, unduh otomatis bila belum ada.
rem  Contoh: scripts\mvn.cmd -version
setlocal
call "%~dp0_common.cmd"
if not defined MVN_CMD (
    echo [INFO] Maven belum ada, menyiapkan versi portable...
    call "%~dp0setup.cmd" maven || exit /b 1
    call "%~dp0_common.cmd"
)
if not defined MVN_CMD (
    echo [ERROR] Maven tetap tidak ditemukan.
    exit /b 1
)
"%MVN_CMD%" -Dmaven.repo.local="%MAVEN_REPO_LOCAL%" %*
exit /b %errorlevel%
