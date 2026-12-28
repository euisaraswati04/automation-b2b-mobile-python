<#
.SYNOPSIS
    Menyesuaikan config.ini sebuah AVD agar cukup untuk aplikasi B2B.

.DESCRIPTION
    Menaikkan RAM dan heap, memaksa rendering software (SwiftShader) supaya emulator
    tetap jalan di mesin tanpa GPU, dan mengaktifkan keyboard fisik agar input teks
    dari Appium tidak bergantung pada keyboard layar.

    Kerapatan layar diturunkan ke 213 dpi (720x1280). Form login aplikasi B2B membutuhkan
    ruang vertikal yang cukup; pada kerapatan bawaan profil (420 dpi) tombol Login jatuh
    di bawah lipatan sehingga tidak muncul sama sekali di hierarki UI dan automation
    gagal dengan pesan "Login form tidak muncul" - padahal formnya sendiri tampil.

    Logikanya sengaja ditaruh di file terpisah, bukan sebagai perintah PowerShell satu
    baris di dalam .cmd: tanda pipe di sana harus di-escape dan hasil escape-nya ikut
    terkirim ke PowerShell sebagai karakter literal, sehingga perintahnya gagal diam-diam
    sementara script batch tetap melaporkan sukses.

.PARAMETER ConfigPath
    Lokasi config.ini milik AVD.
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$ConfigPath
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $ConfigPath)) {
    Write-Error "config.ini tidak ditemukan: $ConfigPath"
    exit 1
}

$override = [ordered]@{
    'hw.ramSize'      = '4096'
    'hw.cpu.ncore'    = '6'
    'vm.heapSize'     = '512'
    'hw.gpu.enabled'  = 'yes'
    'hw.gpu.mode'     = 'swiftshader_indirect'
    'hw.keyboard'     = 'yes'
    'hw.lcd.width'    = '720'
    'hw.lcd.height'   = '1280'
    'hw.lcd.density'  = '213'
    'fastboot.forceColdBoot' = 'no'
}

$kept = Get-Content $ConfigPath | Where-Object {
    $key = ($_ -split '=', 2)[0].Trim()
    -not $override.Contains($key)
}

$lines = @($kept) + ($override.GetEnumerator() | ForEach-Object { "$($_.Key)=$($_.Value)" })
Set-Content -Path $ConfigPath -Value $lines -Encoding ascii

foreach ($key in $override.Keys) {
    if (-not (Select-String -Path $ConfigPath -Pattern "^$([regex]::Escape($key))=" -Quiet)) {
        Write-Error "Gagal menulis $key ke $ConfigPath"
        exit 1
    }
}
exit 0
