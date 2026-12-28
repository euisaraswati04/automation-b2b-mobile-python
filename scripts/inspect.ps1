<#
.SYNOPSIS
    Melihat isi layar emulator headless tanpa Android Studio.

.DESCRIPTION
    Dipakai saat skenario gagal karena APK diperbarui dan elemen berubah.
    Karena emulator berjalan tanpa jendela, layar diperiksa lewat adb: screenshot
    diambil sebagai PNG dan hierarki elemen ditarik sebagai XML. XML itu memuat
    resource-id, text, content-desc, class, dan bounds setiap elemen - dari situ
    locator baru dicari.

    Seluruh keluaran disimpan di target\inspect\.

.PARAMETER Action
    shot     ambil screenshot layar saat ini
    dump     simpan hierarki elemen (XML)
    both     screenshot + XML sekaligus (default)
    find     cari teks/id di hierarki elemen, butuh -Needle
    remote   aktifkan akses adb dari laptop lain
    current  tampilkan activity yang sedang aktif dan versi APK terpasang

.PARAMETER Needle
    Teks yang dicari saat Action = find.

.EXAMPLE
    scripts\inspect.cmd both
    scripts\inspect.cmd find "Tambah Ke Troli"
    scripts\inspect.cmd current
#>
param(
    [ValidateSet('shot', 'dump', 'both', 'find', 'remote', 'current')]
    [string]$Action = 'both',

    [string]$Needle = ''
)

# Windows PowerShell 5.1 mengubah stderr program native menjadi ErrorRecord.
# adb menulis kemajuan transfer ke stderr, jadi 'Stop' akan salah menganggapnya
# sebagai kegagalan. Perintah adb yang tidak butuh keluaran dijalankan lewat
# Invoke-AdbQuiet supaya stderr tidak pernah masuk ke pipeline PowerShell.
$ErrorActionPreference = 'Continue'

$repoRoot = Split-Path -Parent $PSScriptRoot
$outDir   = Join-Path $repoRoot 'target\inspect'
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

# Resolusi adb mengikuti urutan yang sama dengan _common.cmd.
$adb = Join-Path $repoRoot 'tools\android-sdk\platform-tools\adb.exe'
if (-not (Test-Path $adb)) {
    foreach ($candidate in @($env:ANDROID_SDK_ROOT, $env:ANDROID_HOME, "$env:LOCALAPPDATA\Android\Sdk")) {
        if ($candidate) {
            $probe = Join-Path $candidate 'platform-tools\adb.exe'
            if (Test-Path $probe) { $adb = $probe; break }
        }
    }
}
if (-not (Test-Path $adb)) {
    Write-Host '[ERROR] adb tidak ditemukan. Jalankan: scripts\setup.cmd platform-tools'
    exit 1
}

$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'

function Invoke-AdbQuiet {
    param([string]$Arguments)
    cmd /c "`"$adb`" $Arguments >nul 2>&1"
    return $LASTEXITCODE
}

function Get-Screenshot {
    $path = Join-Path $outDir "layar_$stamp.png"
    # Redireksi dilakukan lewat cmd: pipeline PowerShell memperlakukan keluaran
    # sebagai teks dan merusak berkas PNG. exec-out dipakai agar adb tidak
    # menyisipkan CR pada aliran biner.
    cmd /c "`"$adb`" exec-out screencap -p > `"$path`"" | Out-Null
    if (-not (Test-Path $path) -or (Get-Item $path).Length -lt 1000) {
        Write-Host '[ERROR] Screenshot kosong - pastikan emulator sudah boot penuh.'
        exit 1
    }
    Write-Host "[OK]   Screenshot: $path"
    return $path
}

function Get-Hierarchy {
    $path = Join-Path $outDir "elemen_$stamp.xml"
    Invoke-AdbQuiet 'shell uiautomator dump /sdcard/window_dump.xml' | Out-Null
    Invoke-AdbQuiet "pull /sdcard/window_dump.xml `"$path`"" | Out-Null
    Invoke-AdbQuiet 'shell rm /sdcard/window_dump.xml' | Out-Null
    if (-not (Test-Path $path)) {
        Write-Host '[ERROR] Gagal mengambil hierarki elemen.'
        exit 1
    }
    Write-Host "[OK]   Hierarki elemen: $path"
    return $path
}

function Show-Matches {
    param([string]$XmlPath, [string]$Text)

    $xml   = Get-Content -Raw $XmlPath
    $nodes = [regex]::Matches($xml, '<node[^>]*>') |
             ForEach-Object { $_.Value } |
             Where-Object   { $_ -like "*$Text*" }

    if (-not $nodes) {
        Write-Host "[WARN] Tidak ada elemen yang memuat `"$Text`"."
        Write-Host '[INFO] Coba potongan teks yang lebih pendek, atau buka XML lengkapnya.'
        return
    }

    Write-Host "[INFO] $($nodes.Count) elemen memuat `"$Text`":"
    Write-Host ''
    foreach ($node in $nodes) {
        $get = {
            param($pattern)
            $m = [regex]::Match($node, $pattern)
            if ($m.Success) { $m.Groups[1].Value } else { '' }
        }
        $id   = & $get 'resource-id="([^"]*)"'
        $txt  = & $get ' text="([^"]*)"'
        $desc = & $get 'content-desc="([^"]*)"'
        $cls  = & $get ' class="([^"]*)"'
        $bnd  = & $get ' bounds="([^"]*)"'

        Write-Host "  class        : $cls"
        Write-Host "  resource-id  : $id"
        Write-Host "  text         : $txt"
        Write-Host "  content-desc : $desc"
        Write-Host "  bounds       : $bnd"

        # Saran locator, diurutkan sesuai prioritas di docs/07-coding-standard.md.
        if     ($id)   { Write-Host "  -> By.id(`"$id`")" }
        elseif ($desc) { Write-Host "  -> AppiumBy.accessibilityId(`"$desc`")" }
        elseif ($txt)  { Write-Host "  -> AppiumBy.androidUIAutomator(`"new UiSelector().text(\`"$txt\`")`")" }
        else           { Write-Host '  -> tidak ada identitas stabil; pakai hubungan antar elemen' }
        Write-Host ''
    }
}

switch ($Action) {

    'shot' { Get-Screenshot | Out-Null }

    'dump' {
        Get-Hierarchy | Out-Null
        Write-Host '[INFO] Cari locator baru dengan: scripts\inspect.cmd find "Tambah Ke Troli"'
    }

    'both' {
        Get-Screenshot  | Out-Null
        Get-Hierarchy   | Out-Null
        Write-Host '[INFO] Cari locator baru dengan: scripts\inspect.cmd find "Tambah Ke Troli"'
    }

    'find' {
        if (-not $Needle) {
            Write-Host '[ERROR] Sertakan teks yang dicari. Contoh: scripts\inspect.cmd find "Tambah Ke Troli"'
            exit 1
        }
        $xmlPath = Get-Hierarchy
        Write-Host ''
        Show-Matches -XmlPath $xmlPath -Text $Needle
    }

    'remote' {
        Write-Host '[INFO] Mengaktifkan adb over TCP agar perangkat bisa diperiksa dari laptop lain.'
        Invoke-AdbQuiet 'tcpip 5555' | Out-Null
        Write-Host ''
        Write-Host '[OK]   Dari laptop Anda:'
        Write-Host '         adb connect <ip-server>:5555'
        Write-Host '         scrcpy                       (melihat layar secara langsung)'
        Write-Host '       Atau arahkan Appium Inspector ke http://<ip-server>:4723'
        Write-Host ''
        Write-Host '[WARN] Port 5555 memberi akses penuh ke perangkat. Buka hanya di jaringan'
        Write-Host '       internal dan tutup kembali setelah selesai.'
    }

    'current' {
        # Penyaringan dilakukan di sisi Windows: shell Android tidak punya findstr,
        # dan pipa di dalam "adb shell" akan dieksekusi di perangkat.
        Write-Host '=== Activity aktif ==='
        & $adb shell dumpsys activity activities 2>$null |
            Select-String 'ResumedActivity|mCurrentFocus' |
            ForEach-Object { $_.Line.Trim() }

        Write-Host ''
        Write-Host '=== Paket aplikasi B2B ==='
        $pkg = & $adb shell pm list packages 2>$null | Select-String 'AstraOtoshop'
        if ($pkg) { $pkg | ForEach-Object { $_.Line.Trim() } }
        else      { Write-Host '[WARN] Aplikasi com.Bisnis.AstraOtoshop belum terpasang di perangkat ini.' }

        if ($pkg) {
            Write-Host ''
            Write-Host '=== Versi terpasang ==='
            & $adb shell dumpsys package com.Bisnis.AstraOtoshop 2>$null |
                Select-String 'versionName|versionCode' |
                ForEach-Object { $_.Line.Trim() }
        }
    }
}
