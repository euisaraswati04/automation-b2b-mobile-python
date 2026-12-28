<#
.SYNOPSIS
    Kelola APK aplikasi B2B di perangkat uji.

.DESCRIPTION
    Menghilangkan pekerjaan manual memasang dan memperbarui aplikasi di server.

    Aplikasi Astra Otoshop Bisnis didistribusikan sebagai Android App Bundle,
    sehingga di perangkat ia tersimpan sebagai base.apk plus beberapa split
    (bahasa, kepadatan layar, arsitektur). Karena itu pemasangan memakai
    "adb install-multiple", bukan "adb install" biasa - memasang base.apk saja
    akan menghasilkan aplikasi yang crash atau kehilangan sumber daya.

.PARAMETER Action
    status    tampilkan versi terpasang dan daftar berkas APK di perangkat
    pull      tarik seluruh APK terpasang ke target\apk\<versionName>\
    install   pasang atau perbarui dari folder/berkas lokal (-Source)
    sync      pasang isi folder app.source.dir bila berbeda dari pemasangan terakhir
    freeze    matikan Play Store di perangkat agar versi tidak berubah sendiri
    unfreeze  hidupkan kembali Play Store

.PARAMETER Source
    Untuk "install": folder berisi base.apk + split, atau satu berkas .apk/.apks.
    Untuk "sync": isi "force" untuk memasang ulang meskipun isi folder tidak berubah.

.PARAMETER Package
    Nama paket aplikasi. Default: com.Bisnis.AstraOtoshop.

.EXAMPLE
    scripts\app.cmd status
    scripts\app.cmd pull
    scripts\app.cmd install D:\rilis\b2b-2.8.1
    scripts\app.cmd sync
    scripts\app.cmd sync force
    scripts\app.cmd freeze
#>
param(
    [ValidateSet('status', 'pull', 'install', 'sync', 'freeze', 'unfreeze')]
    [string]$Action = 'status',

    [string]$Source = '',

    [string]$Package = 'com.Bisnis.AstraOtoshop',

    [switch]$Force
)

# adb menulis kemajuan transfer ke stderr; di Windows PowerShell 5.1 itu menjadi
# ErrorRecord. Perintah yang tidak butuh keluaran dijalankan lewat cmd.
$ErrorActionPreference = 'Continue'

$repoRoot = Split-Path -Parent $PSScriptRoot
$apkRoot  = Join-Path $repoRoot 'target\apk'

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

function Invoke-AdbQuiet {
    param([string]$Arguments)
    cmd /c "`"$adb`" $Arguments >nul 2>&1"
    return $LASTEXITCODE
}

function Invoke-AdbText {
    param([string]$Arguments)
    return (cmd /c "`"$adb`" $Arguments 2>nul")
}

function Get-InstalledVersion {
    $dump = Invoke-AdbText "shell dumpsys package $Package"
    if (-not $dump) { return $null }
    $name = ($dump | Select-String 'versionName=(\S+)'  | Select-Object -First 1)
    $code = ($dump | Select-String 'versionCode=(\d+)'  | Select-Object -First 1)
    if (-not $name) { return $null }
    return [pscustomobject]@{
        VersionName = [regex]::Match($name.Line, 'versionName=(\S+)').Groups[1].Value
        VersionCode = if ($code) { [regex]::Match($code.Line, 'versionCode=(\d+)').Groups[1].Value } else { '' }
    }
}

function Get-DeviceApkPaths {
    $lines = Invoke-AdbText "shell pm path $Package"
    if (-not $lines) { return @() }
    return @($lines | Where-Object { $_ -match '^package:' } | ForEach-Object { $_ -replace '^package:', '' } | ForEach-Object { $_.Trim() })
}

# Membaca satu key dari config.properties. Dipakai agar sumber APK resmi
# dikonfigurasi di tempat yang sama dengan setelan lain, bukan di dalam script.
function Get-ConfigValue {
    param([string]$Key, [string]$Default = '')
    $file = Join-Path $repoRoot 'src\test\resources\config.properties'
    if (-not (Test-Path $file)) { return $Default }
    $line = Get-Content $file | Where-Object { $_ -match "^\s*$([regex]::Escape($Key))\s*=" } | Select-Object -First 1
    if (-not $line) { return $Default }
    return ($line -split '=', 2)[1].Trim()
}

# Folder rilis bisa berupa folder yang langsung berisi .apk, atau folder induk
# yang berisi beberapa subfolder rilis. Bentuk pertama dipakai tim support
# (ganti isi folder apk/); bentuk kedua berguna bila rilis diarsipkan per versi.
function Resolve-ReleaseFolder {
    param([string]$Root)

    $direct = @(Get-ChildItem -Path $Root -Filter '*.apk' -File -ErrorAction SilentlyContinue)
    if ($direct.Count -gt 0) { return $Root }

    $subfolders = @(Get-ChildItem -Path $Root -Directory -ErrorAction SilentlyContinue |
                    Where-Object { @(Get-ChildItem -Path $_.FullName -Filter '*.apk' -File).Count -gt 0 } |
                    Sort-Object LastWriteTime -Descending)
    if ($subfolders.Count -gt 0) { return $subfolders[0].FullName }

    return $null
}

# Sidik jari isi folder: nama dan ukuran seluruh APK, ditambah hash base.apk.
# Ini yang membuat "ganti berkas di folder" terdeteksi tanpa perlu membaca versi
# dari dalam APK (butuh aapt2 yang tidak selalu terpasang).
function Get-FolderFingerprint {
    param([string]$Folder)

    $apks = @(Get-ChildItem -Path $Folder -Filter '*.apk' -File | Sort-Object Name)
    $parts = $apks | ForEach-Object { "$($_.Name):$($_.Length)" }

    $base = $apks | Where-Object { $_.Name -ieq 'base.apk' } | Select-Object -First 1
    if (-not $base) { $base = $apks | Select-Object -First 1 }
    if ($base) {
        $parts += 'sha:' + (Get-FileHash -Path $base.FullName -Algorithm SHA256).Hash
    }
    return ($parts -join '|')
}

function Get-FingerprintFile {
    $dir = Join-Path $repoRoot 'tools\state'
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    return (Join-Path $dir 'apk-install.txt')
}

function Get-LastInstalledFingerprint {
    $file = Get-FingerprintFile
    if (Test-Path $file) { return (Get-Content -Raw $file).Trim() }
    return ''
}

function Save-InstalledFingerprint {
    param([string]$Fingerprint)
    Set-Content -Path (Get-FingerprintFile) -Value $Fingerprint -Encoding ascii
}

function Install-FromFolder {
    param([string]$Folder)

    $apks = @(Get-ChildItem -Path $Folder -Filter '*.apk' -File | Sort-Object Name)
    if ($apks.Count -eq 0) {
        Write-Host "[ERROR] Tidak ada berkas .apk di $Folder"
        exit 1
    }

    # base.apk harus disebut lebih dulu agar split dikenali sebagai miliknya.
    $base   = $apks | Where-Object { $_.Name -ieq 'base.apk' }
    $splits = $apks | Where-Object { $_.Name -ine 'base.apk' }
    $ordered = @()
    if ($base) { $ordered += $base }
    $ordered += $splits

    $quoted = ($ordered | ForEach-Object { "`"$($_.FullName)`"" }) -join ' '

    if ($ordered.Count -eq 1) {
        Write-Host "[INFO] Memasang 1 berkas APK..."
        $exit = Invoke-AdbQuiet "install -r -g $quoted"
    } else {
        Write-Host "[INFO] Memasang App Bundle: $($ordered.Count) berkas (base + split)..."
        $exit = Invoke-AdbQuiet "install-multiple -r -g $quoted"
    }

    if ($exit -ne 0) {
        Write-Host '[ERROR] Pemasangan gagal. Jalankan ulang tanpa -r bila versi lama bertentangan,'
        Write-Host '        atau hapus dulu: scripts\adb.cmd uninstall ' + $Package
        exit 1
    }

    $after = Get-InstalledVersion
    if ($after) { Write-Host "[OK]   Terpasang: $($after.VersionName) (versionCode $($after.VersionCode))" }
    else        { Write-Host '[WARN] Pemasangan selesai tetapi versi tidak terbaca.' }
}

switch ($Action) {

    'status' {
        $v = Get-InstalledVersion
        if (-not $v) {
            Write-Host "[WARN] $Package belum terpasang di perangkat ini."
            exit 0
        }
        Write-Host "[OK]   $Package"
        Write-Host "       versionName : $($v.VersionName)"
        Write-Host "       versionCode : $($v.VersionCode)"

        $paths = Get-DeviceApkPaths
        Write-Host "       berkas APK  : $($paths.Count)"
        foreach ($p in $paths) { Write-Host "         - $(Split-Path $p -Leaf)" }
        if ($paths.Count -gt 1) {
            Write-Host '[INFO] Aplikasi ini App Bundle; pemasangan memakai install-multiple.'
        }

        # Keberadaan paket com.android.vending saja tidak cukup untuk menyimpulkan Play Store
        # aktif: citra sistem google_apis memasang paket bernama sama yang isinya hanya stub
        # LicenseChecker, tanpa antarmuka toko dan tanpa pembaruan otomatis. Yang membedakan
        # adalah lokasi berkasnya - Play Store sungguhan dipaketkan sebagai Phonesky.
        $playPath = Invoke-AdbText 'shell pm path com.android.vending'
        if (-not $playPath) {
            Write-Host '[INFO] Play Store tidak terpasang - versi aplikasi terkunci.'
        }
        elseif ($playPath -notmatch 'Phonesky') {
            Write-Host '[INFO] Play Store tidak tersedia (hanya stub LicenseChecker) - versi aplikasi terkunci.'
        }
        elseif (Invoke-AdbText 'shell pm list packages -d' | Select-String 'com.android.vending') {
            Write-Host '[INFO] Play Store dinonaktifkan - versi aplikasi terkunci.'
        }
        else {
            Write-Host '[WARN] Play Store aktif - aplikasi bisa diperbarui sendiri sewaktu-waktu.'
        }
    }

    'pull' {
        $v = Get-InstalledVersion
        if (-not $v) {
            Write-Host "[ERROR] $Package belum terpasang, tidak ada yang bisa ditarik."
            exit 1
        }
        $paths = Get-DeviceApkPaths
        if ($paths.Count -eq 0) {
            Write-Host '[ERROR] Tidak menemukan berkas APK di perangkat.'
            exit 1
        }

        $dest = Join-Path $apkRoot "$($v.VersionName)_$($v.VersionCode)"
        New-Item -ItemType Directory -Force -Path $dest | Out-Null

        foreach ($p in $paths) {
            $name = Split-Path $p -Leaf
            $out  = Join-Path $dest $name
            Invoke-AdbQuiet "pull `"$p`" `"$out`"" | Out-Null
            if (Test-Path $out) {
                $kb = [math]::Round((Get-Item $out).Length / 1KB)
                Write-Host "  - $name ($kb KB)"
            } else {
                Write-Host "[WARN] Gagal menarik $name"
            }
        }
        Write-Host "[OK]   Tersimpan di $dest"
        Write-Host '[INFO] Folder ini bisa dipasang di mesin lain dengan:'
        Write-Host "         scripts\app.cmd install `"$dest`""
    }

    'install' {
        if (-not $Source) {
            Write-Host '[ERROR] Sertakan sumbernya. Contoh: scripts\app.cmd install D:\rilis\b2b-2.8.1'
            exit 1
        }
        if (-not (Test-Path $Source)) {
            Write-Host "[ERROR] Sumber tidak ditemukan: $Source"
            exit 1
        }

        $before = Get-InstalledVersion
        if ($before) { Write-Host "[INFO] Versi terpasang sekarang: $($before.VersionName) ($($before.VersionCode))" }

        if (Test-Path $Source -PathType Container) {
            Install-FromFolder -Folder $Source
        } else {
            $ext = [System.IO.Path]::GetExtension($Source)
            if ($ext -ieq '.apks' -or $ext -ieq '.aab') {
                Write-Host "[ERROR] Berkas $ext perlu dibongkar dulu dengan bundletool."
                Write-Host '        Sediakan folder berisi base.apk + split, lalu jalankan install ke folder itu.'
                exit 1
            }
            Install-FromFolder -Folder (Split-Path $Source -Parent)
        }
    }

    'sync' {
        # Sumber APK dikonfigurasi lewat app.source.dir di config.properties.
        # Nilai relatif dihitung dari root repo, sehingga default "apk" menunjuk
        # folder drop tempat tim support mengganti berkas saat ada pembaruan.
        $configured = Get-ConfigValue -Key 'app.source.dir' -Default 'apk'
        if (-not $configured) { $configured = 'apk' }
        $sourceDir = if ([System.IO.Path]::IsPathRooted($configured)) { $configured }
                     else { Join-Path $repoRoot $configured }

        if (-not (Test-Path $sourceDir)) {
            Write-Host "[ERROR] Folder sumber APK tidak ditemukan: $sourceDir"
            Write-Host '        Buat foldernya lalu salin seluruh berkas .apk ke dalamnya.'
            exit 1
        }

        $release = Resolve-ReleaseFolder -Root $sourceDir
        if (-not $release) {
            Write-Host "[WARN] Tidak ada berkas .apk di $sourceDir"
            Write-Host '       Salin seluruh berkas APK versi terbaru ke folder itu'
            Write-Host '       (base.apk beserta seluruh split), lalu jalankan lagi.'
            exit 0
        }

        $fingerprint = Get-FolderFingerprint -Folder $release
        $previous    = Get-LastInstalledFingerprint
        $installed   = Get-InstalledVersion

        Write-Host "[INFO] Sumber APK      : $release"
        if ($installed) { Write-Host "[INFO] Versi terpasang : $($installed.VersionName) ($($installed.VersionCode))" }
        else            { Write-Host '[INFO] Versi terpasang : belum ada' }

        if ($installed -and $previous -eq $fingerprint -and -not $Force) {
            Write-Host '[OK]   Isi folder APK tidak berubah sejak pemasangan terakhir - tidak ada yang dipasang.'
            Write-Host '[INFO] Paksa pasang ulang dengan: scripts\app.cmd sync force'
            exit 0
        }

        if ($Force) { Write-Host '[INFO] Mode paksa: memasang ulang meskipun isi folder sama.' }
        else        { Write-Host '[INFO] Isi folder APK berbeda dari pemasangan terakhir - memasang.' }

        Install-FromFolder -Folder $release
        Save-InstalledFingerprint -Fingerprint $fingerprint
    }

    'freeze' {
        Write-Host '[INFO] Menonaktifkan Play Store agar aplikasi tidak diperbarui sendiri...'
        $exit = Invoke-AdbQuiet 'shell pm disable-user --user 0 com.android.vending'
        if ($exit -ne 0) {
            Write-Host '[WARN] Gagal menonaktifkan Play Store. Pada image google_apis_playstore hal ini'
            Write-Host '       kadang dibatasi; alternatifnya matikan auto-update dari dalam aplikasi'
            Write-Host '       Play Store: Settings > Network preferences > Auto-update apps > Don''t.'
            exit 1
        }
        Write-Host '[OK]   Play Store dinonaktifkan. Versi aplikasi kini terkunci.'
        Write-Host '[INFO] Hidupkan lagi bila perlu memasang dari Play Store: scripts\app.cmd unfreeze'
    }

    'unfreeze' {
        Invoke-AdbQuiet 'shell pm enable com.android.vending' | Out-Null
        Write-Host '[OK]   Play Store diaktifkan kembali.'
    }
}
