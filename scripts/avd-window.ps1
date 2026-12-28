<#
.SYNOPSIS
    Menetapkan posisi dan skala jendela emulator sebelum dinyalakan.

.DESCRIPTION
    Layar device 1080x1920 lebih tinggi daripada layar kerja pada umumnya. Dengan skala
    otomatis, jendela emulator terbuka melebihi tinggi layar lalu berpindah sendiri ke atas
    sehingga sebagian jendelanya keluar dari area yang terlihat - harus digeser dan diubah
    ukurannya secara manual dulu sebelum bisa dipakai.

    Nilai ini disimpan emulator di emulator-user.ini dan ditimpa ulang setiap kali emulator
    ditutup. Karena itu penegakannya dilakukan setiap kali emulator dinyalakan, bukan sekali
    saja saat AVD dibuat.

    Hanya tiga kunci jendela yang disentuh; kunci lain seperti uuid dibiarkan apa adanya.

.PARAMETER AvdName
    Nama AVD yang akan disetel.

.PARAMETER Scale
    Skala jendela, 1.0 berarti seukuran piksel device. Default 0.35.
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$AvdName,

    [double]$Scale = 0.35,
    [int]$X = 40,
    [int]$Y = 40
)

$ErrorActionPreference = "Stop"

$avdRoot = if ($env:ANDROID_AVD_HOME) { $env:ANDROID_AVD_HOME } else { Join-Path $env:USERPROFILE ".android\avd" }
$iniPath = Join-Path $avdRoot "$AvdName.avd\emulator-user.ini"
if (-not (Test-Path $iniPath)) {
    # Emulator membuat berkas ini saat pertama kali ditutup; belum ada berarti AVD baru.
    New-Item -ItemType File -Path $iniPath -Force | Out-Null
}

$windowKeys = @('window.x', 'window.y', 'window.scale')
$kept = Get-Content $iniPath | Where-Object {
    $key = ($_ -split '=', 2)[0].Trim()
    $windowKeys -notcontains $key
}

$header = @(
    "window.x = $X"
    "window.y = $Y"
    "window.scale = $($Scale.ToString('F6', [Globalization.CultureInfo]::InvariantCulture))"
)

Set-Content -Path $iniPath -Value (@($header) + @($kept)) -Encoding ascii
exit 0
