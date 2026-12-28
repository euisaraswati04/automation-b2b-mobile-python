<#
.SYNOPSIS
    Kumpulkan diagnostik environment automation B2B Mobile.

.DESCRIPTION
    Menulis satu folder laporan di target\diagnostics\<timestamp> berisi kondisi
    Java, Node, Android SDK, dukungan virtualisasi, daftar AVD, device adb, dan
    potongan akhir log Appium. Dipakai saat emulator gagal boot atau session
    Appium gagal dibuat di server.

.PARAMETER AvdName
    Nama AVD yang diperiksa. Default: b2b-headless.

.EXAMPLE
    scripts\diagnose.cmd
    scripts\diagnose.cmd nama-avd-lain
#>
param(
    [string]$AvdName = "b2b-headless"
)

$ErrorActionPreference = "Continue"

$repoRoot = Split-Path -Parent $PSScriptRoot
$stamp    = Get-Date -Format "yyyyMMdd_HHmmss"
$outDir   = Join-Path $repoRoot "target\diagnostics\$stamp"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

function Write-Report {
    param([string]$Name, [scriptblock]$Body)
    $path = Join-Path $outDir "$Name.txt"
    try   { & $Body *>&1 | Out-File -FilePath $path -Encoding utf8 }
    catch { $_ | Out-String | Out-File -FilePath $path -Encoding utf8 }
    Write-Host "  - $Name.txt"
}

# Resolusi SDK mengikuti urutan yang sama dengan _common.cmd.
$sdkRoot = Join-Path $repoRoot "tools\android-sdk"
if (-not (Test-Path $sdkRoot)) {
    foreach ($candidate in @($env:ANDROID_SDK_ROOT, $env:ANDROID_HOME)) {
        if ($candidate -and (Test-Path $candidate)) { $sdkRoot = $candidate; break }
    }
}
$adb        = Join-Path $sdkRoot "platform-tools\adb.exe"
$emulator   = Join-Path $sdkRoot "emulator\emulator.exe"
$avdManager = Join-Path $sdkRoot "cmdline-tools\latest\bin\avdmanager.bat"

Write-Host "Menulis diagnostik ke $outDir"

Write-Report "00-ringkasan" {
    "Repo root   : $repoRoot"
    "SDK root    : $sdkRoot"
    "adb         : $adb (ada: $(Test-Path $adb))"
    "emulator    : $emulator (ada: $(Test-Path $emulator))"
    "avdmanager  : $avdManager (ada: $(Test-Path $avdManager))"
    "AVD diperiksa: $AvdName"
    "Waktu       : $(Get-Date -Format o)"
}

Write-Report "01-runtime" {
    "==== java -version ===="   ; java -version
    "==== node -v ===="         ; node -v
    "==== npm -v ===="          ; npm.cmd -v
}

Write-Report "02-environment" {
    Get-ChildItem Env:ANDROID_HOME, Env:ANDROID_SDK_ROOT, Env:JAVA_HOME, Env:MAVEN_HOME -ErrorAction SilentlyContinue |
        Format-List Name, Value
    "==== PATH ===="
    $env:Path -split ';'
}

# Bagian paling menentukan di server tanpa GPU: apakah akselerasi hardware ada.
Write-Report "03-virtualisasi" {
    "==== Win32_ComputerSystem ===="
    Get-CimInstance Win32_ComputerSystem | Format-List Manufacturer, Model, HypervisorPresent
    "==== Win32_Processor ===="
    Get-CimInstance Win32_Processor |
        Format-List Name, NumberOfCores, VirtualizationFirmwareEnabled, VMMonitorModeExtensions, SecondLevelAddressTranslationExtensions
    "==== Fitur Hyper-V / WHPX ===="
    try {
        Get-WindowsOptionalFeature -Online |
            Where-Object FeatureName -match 'Hyper-V|HypervisorPlatform' |
            Format-Table FeatureName, State -AutoSize
    } catch { "Get-WindowsOptionalFeature tidak tersedia: $($_.Exception.Message)" }
    "==== Memori ===="
    Get-CimInstance Win32_OperatingSystem |
        Format-List TotalVisibleMemorySize, FreePhysicalMemory
}

Write-Report "04-avd" {
    if (Test-Path $avdManager) { & $avdManager list avd }
    else { "avdmanager belum terinstal - jalankan scripts\setup.cmd emulator" }
    "==== Isi config.ini AVD ===="
    $avdRoot = if ($env:ANDROID_AVD_HOME) { $env:ANDROID_AVD_HOME } else { Join-Path $env:USERPROFILE ".android\avd" }
    $cfg = Join-Path $avdRoot "$AvdName.avd\config.ini"
    if (Test-Path $cfg) { Get-Content $cfg } else { "config.ini tidak ditemukan: $cfg" }
}

Write-Report "05-adb" {
    if (Test-Path $adb) {
        "==== adb version ===="  ; & $adb version
        "==== adb devices ====" ; & $adb devices -l
        "==== properti boot ===="
        & $adb shell getprop sys.boot_completed
        & $adb shell getprop ro.build.version.release
    } else { "adb belum terinstal - jalankan scripts\setup.cmd platform-tools" }
}

Write-Report "06-appium-log" {
    $log = Join-Path $repoRoot "logs\appium-server.log"
    if (Test-Path $log) { Get-Content $log -Tail 300 }
    else { "Belum ada log Appium di $log" }
}

Write-Report "07-proses-port" {
    "==== Proses terkait ===="
    Get-Process -Name emulator, qemu-system-x86_64, adb, node -ErrorAction SilentlyContinue |
        Format-Table Id, ProcessName, StartTime, WorkingSet -AutoSize
    "==== Port 4723 / 5554 / 5555 ===="
    netstat -ano | Select-String ':4723|:5554|:5555'
}

Write-Host ""
Write-Host "Selesai. Lampirkan seluruh isi folder berikut saat melaporkan masalah:"
Write-Host "  $outDir"
