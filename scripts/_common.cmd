@echo off
rem ============================================================================
rem  _common.cmd - resolver tooling terpusat.
rem
rem  Dipanggil oleh seluruh script lain dengan:
rem      call "%~dp0_common.cmd"
rem
rem  Mengekspor variabel berikut ke pemanggil:
rem      REPO_ROOT        root repository
rem      TOOLS_DIR        %REPO_ROOT%\tools
rem      JAVA_HOME        JDK yang dipakai Maven
rem      SDK_ROOT         Android SDK yang dipakai
rem      MVN_CMD          mvn.cmd
rem      ADB_EXE          adb.exe
rem      NPX_CMD          npx.cmd
rem      EMULATOR_EXE     emulator.exe        (kosong bila belum diinstal)
rem      SDKMANAGER_CMD   sdkmanager.bat      (kosong bila belum diinstal)
rem      AVDMANAGER_CMD   avdmanager.bat      (kosong bila belum diinstal)
rem
rem  Urutan pencarian selalu: tools/ lokal repo -> environment variable -> PATH.
rem  Tidak ada path absolut milik mesin tertentu di file ini; itu disengaja
rem  supaya script berjalan sama di laptop developer maupun di server.
rem ============================================================================
setlocal EnableDelayedExpansion

for %%I in ("%~dp0..") do set "REPO_ROOT=%%~fI"
set "TOOLS_DIR=%REPO_ROOT%\tools"

rem ------------------------------------------------------------------------ JDK
rem  JDK portable di tools/ diprioritaskan supaya server tidak bergantung pada
rem  JDK sistem maupun JetBrains Runtime bawaan Android Studio.
set "JDK_HOME="
for /d %%J in ("%TOOLS_DIR%\jdk-*") do if exist "%%J\bin\java.exe" set "JDK_HOME=%%~fJ"
if not defined JDK_HOME if defined JAVA_HOME if exist "%JAVA_HOME%\bin\java.exe" set "JDK_HOME=%JAVA_HOME%"
if not defined JDK_HOME for %%I in (java.exe) do if not "%%~$PATH:I"=="" (
    for %%K in ("%%~dpI..") do set "JDK_HOME=%%~fK"
)

rem ---------------------------------------------------------------- Android SDK
set "SDK_ROOT="
if exist "%TOOLS_DIR%\android-sdk" set "SDK_ROOT=%TOOLS_DIR%\android-sdk"
if not defined SDK_ROOT if defined ANDROID_SDK_ROOT if exist "%ANDROID_SDK_ROOT%" set "SDK_ROOT=%ANDROID_SDK_ROOT%"
if not defined SDK_ROOT if defined ANDROID_HOME if exist "%ANDROID_HOME%" set "SDK_ROOT=%ANDROID_HOME%"
if not defined SDK_ROOT set "SDK_ROOT=%TOOLS_DIR%\android-sdk"

set "ADB_EXE="
if exist "%SDK_ROOT%\platform-tools\adb.exe" set "ADB_EXE=%SDK_ROOT%\platform-tools\adb.exe"
if not defined ADB_EXE for %%I in (adb.exe) do if not "%%~$PATH:I"=="" set "ADB_EXE=%%~$PATH:I"

rem  SDK repo hanya berisi platform-tools sampai "setup.cmd emulator" dijalankan.
rem  Karena itu emulator, sdkmanager, dan avdmanager dicari terpisah dan boleh
rem  berasal dari SDK lain yang sudah ada di mesin ini.
set "ALT_SDK="
if defined ANDROID_SDK_ROOT if exist "%ANDROID_SDK_ROOT%\emulator\emulator.exe" set "ALT_SDK=%ANDROID_SDK_ROOT%"
if not defined ALT_SDK if defined ANDROID_HOME if exist "%ANDROID_HOME%\emulator\emulator.exe" set "ALT_SDK=%ANDROID_HOME%"
if not defined ALT_SDK if exist "%LOCALAPPDATA%\Android\Sdk\emulator\emulator.exe" set "ALT_SDK=%LOCALAPPDATA%\Android\Sdk"

set "EMULATOR_EXE="
if exist "%SDK_ROOT%\emulator\emulator.exe" set "EMULATOR_EXE=%SDK_ROOT%\emulator\emulator.exe"
if not defined EMULATOR_EXE if defined ALT_SDK set "EMULATOR_EXE=%ALT_SDK%\emulator\emulator.exe"

rem  EMULATOR_SDK adalah SDK tempat emulator berada; emulator.exe wajib dijalankan
rem  dengan ANDROID_SDK_ROOT yang menunjuk ke sana agar menemukan system image.
set "EMULATOR_SDK=%SDK_ROOT%"
if not exist "%SDK_ROOT%\emulator\emulator.exe" if defined ALT_SDK set "EMULATOR_SDK=%ALT_SDK%"

set "SDKMANAGER_CMD="
if exist "%SDK_ROOT%\cmdline-tools\latest\bin\sdkmanager.bat" set "SDKMANAGER_CMD=%SDK_ROOT%\cmdline-tools\latest\bin\sdkmanager.bat"
if not defined SDKMANAGER_CMD if defined ALT_SDK if exist "%ALT_SDK%\cmdline-tools\latest\bin\sdkmanager.bat" set "SDKMANAGER_CMD=%ALT_SDK%\cmdline-tools\latest\bin\sdkmanager.bat"

set "AVDMANAGER_CMD="
if exist "%SDK_ROOT%\cmdline-tools\latest\bin\avdmanager.bat" set "AVDMANAGER_CMD=%SDK_ROOT%\cmdline-tools\latest\bin\avdmanager.bat"
if not defined AVDMANAGER_CMD if defined ALT_SDK if exist "%ALT_SDK%\cmdline-tools\latest\bin\avdmanager.bat" set "AVDMANAGER_CMD=%ALT_SDK%\cmdline-tools\latest\bin\avdmanager.bat"

rem ---------------------------------------------------------------------- Maven
set "MVN_CMD="
if exist "%TOOLS_DIR%\apache-maven-3.9.9\bin\mvn.cmd" set "MVN_CMD=%TOOLS_DIR%\apache-maven-3.9.9\bin\mvn.cmd"
if not defined MVN_CMD if defined MAVEN_HOME if exist "%MAVEN_HOME%\bin\mvn.cmd" set "MVN_CMD=%MAVEN_HOME%\bin\mvn.cmd"
if not defined MVN_CMD if defined M2_HOME if exist "%M2_HOME%\bin\mvn.cmd" set "MVN_CMD=%M2_HOME%\bin\mvn.cmd"
if not defined MVN_CMD for %%I in (mvn.cmd) do if not "%%~$PATH:I"=="" set "MVN_CMD=%%~$PATH:I"

rem ----------------------------------------------------------------------- Node
set "NPX_CMD="
for %%I in (npx.cmd) do if not "%%~$PATH:I"=="" set "NPX_CMD=%%~$PATH:I"

rem ------------------------------------------------- Penyimpanan di dalam repo
rem  Semua berkas besar yang dihasilkan tooling diarahkan ke drive tempat repo ini
rem  berada, bukan ke profil pengguna di C:. Di server automation, C: hanya menyisakan
rem  beberapa GB sementara AVD berikut snapshot Quick Boot-nya saja bisa memakan belasan
rem  GB - cukup untuk membuat sistem operasinya sendiri kehabisan ruang.
rem
rem  ANDROID_USER_HOME menggantikan ANDROID_SDK_HOME yang sudah usang; ANDROID_AVD_HOME
rem  menentukan letak berkas AVD; ANDROID_EMULATOR_HOME menampung berkas kerja emulator.
set "ANDROID_USER_HOME=%REPO_ROOT%\.android"
set "ANDROID_EMULATOR_HOME=%REPO_ROOT%\.android"
set "ANDROID_AVD_HOME=%REPO_ROOT%\.android\avd"
if not exist "%ANDROID_AVD_HOME%" mkdir "%ANDROID_AVD_HOME%" >nul 2>&1

rem  Berkas sementara: emulator, adb, dan Java sama-sama memakai TMP/TEMP.
rem  Sengaja bukan di dalam target\ karena "mvn clean" menghapus folder itu di awal
rem  setiap run - tepat saat berkas sementaranya masih dipakai.
set "TMP=%REPO_ROOT%\tmp"
set "TEMP=%REPO_ROOT%\tmp"
if not exist "%TMP%" mkdir "%TMP%" >nul 2>&1

rem  Cache npm dan repositori lokal Maven juga menumpuk di profil pengguna bila dibiarkan.
set "npm_config_cache=%REPO_ROOT%\.npm-cache"
set "MAVEN_REPO_LOCAL=%REPO_ROOT%\.m2\repository"

if /I "%~1"=="print" (
    echo REPO_ROOT      = !REPO_ROOT!
    echo TOOLS_DIR      = !TOOLS_DIR!
    echo JAVA_HOME      = !JDK_HOME!
    echo SDK_ROOT       = !SDK_ROOT!
    echo EMULATOR_SDK   = !EMULATOR_SDK!
    echo ADB_EXE        = !ADB_EXE!
    echo EMULATOR_EXE   = !EMULATOR_EXE!
    echo SDKMANAGER_CMD = !SDKMANAGER_CMD!
    echo AVDMANAGER_CMD = !AVDMANAGER_CMD!
    echo MVN_CMD        = !MVN_CMD!
    echo NPX_CMD        = !NPX_CMD!
)

endlocal & (
    set "REPO_ROOT=%REPO_ROOT%"
    set "TOOLS_DIR=%TOOLS_DIR%"
    set "JAVA_HOME=%JDK_HOME%"
    set "SDK_ROOT=%SDK_ROOT%"
    set "EMULATOR_SDK=%EMULATOR_SDK%"
    set "ADB_EXE=%ADB_EXE%"
    set "EMULATOR_EXE=%EMULATOR_EXE%"
    set "SDKMANAGER_CMD=%SDKMANAGER_CMD%"
    set "AVDMANAGER_CMD=%AVDMANAGER_CMD%"
    set "MVN_CMD=%MVN_CMD%"
    set "NPX_CMD=%NPX_CMD%"
    set "ANDROID_USER_HOME=%ANDROID_USER_HOME%"
    set "ANDROID_EMULATOR_HOME=%ANDROID_EMULATOR_HOME%"
    set "ANDROID_AVD_HOME=%ANDROID_AVD_HOME%"
    set "TMP=%TMP%"
    set "TEMP=%TEMP%"
    set "npm_config_cache=%npm_config_cache%"
    set "MAVEN_REPO_LOCAL=%MAVEN_REPO_LOCAL%"
)
exit /b 0
