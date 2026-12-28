<#
.SYNOPSIS
    Mengukur kemampuan mesin yang menjalankan emulator.

.DESCRIPTION
    Emulator Android tanpa GPU sangat bergantung pada tiga hal: kecepatan satu inti CPU
    (SwiftShader merender secara berurutan), ketersediaan inti bebas, dan kecepatan disk
    saat menulis image. Menebak-nebak konfigurasi tanpa mengukur ketiganya berarti
    menambal di tempat yang belum tentu jadi hambatan.

    Script ini tidak mengubah apa pun. Jalankan di mesin mana pun untuk dibandingkan.
#>
$ErrorActionPreference = "Continue"

function Judul($teks) { "`n=== $teks ===" }

Judul "Identitas mesin"
$cs = Get-CimInstance Win32_ComputerSystem
$os = Get-CimInstance Win32_OperatingSystem
[PSCustomObject]@{
    Nama          = $env:COMPUTERNAME
    Model         = "$($cs.Manufacturer) $($cs.Model)"
    OS            = $os.Caption
    RAM_GB        = [math]::Round($cs.TotalPhysicalMemory / 1GB, 1)
    RAM_Bebas_GB  = [math]::Round($os.FreePhysicalMemory / 1MB, 1)
} | Format-List

Judul "CPU"
Get-CimInstance Win32_Processor | Select-Object -First 1 Name,
    @{n='Soket';e={(Get-CimInstance Win32_Processor).Count}},
    NumberOfCores, NumberOfLogicalProcessors, MaxClockSpeed, CurrentClockSpeed |
    Format-List

Judul "Beban CPU saat ini"
$sampel = (Get-Counter '\Processor(_Total)\% Processor Time' -SampleInterval 1 -MaxSamples 3).CounterSamples
"Rata-rata pemakaian CPU: {0:N1}%" -f (($sampel | Measure-Object CookedValue -Average).Average)

Judul "Sepuluh proses paling boros CPU"
Get-Process | Sort-Object CPU -Descending | Select-Object -First 10 Name, Id,
    @{n='CPU_detik';e={[math]::Round($_.CPU,0)}},
    @{n='RAM_MB';e={[math]::Round($_.WorkingSet64/1MB,0)}} | Format-Table -AutoSize

Judul "Benchmark satu inti (makin kecil makin cepat)"
# Perkalian bilangan bulat dalam loop ketat - meniru sifat kerja SwiftShader yang
# berurutan dan tidak bisa dibagi ke banyak inti.
$satuInti = Measure-Command {
    $x = 0
    for ($i = 0; $i -lt 8000000; $i++) { $x = ($x + $i) % 1000003 }
}
"Satu inti : {0:N0} ms" -f $satuInti.TotalMilliseconds

Judul "Benchmark empat inti paralel"
$mulai = Get-Date
$jobs = 1..4 | ForEach-Object {
    Start-Job -ScriptBlock {
        $x = 0
        for ($i = 0; $i -lt 8000000; $i++) { $x = ($x + $i) % 1000003 }
    }
}
$jobs | Wait-Job | Out-Null
$jobs | Remove-Job
"Empat inti paralel : {0:N0} ms" -f ((Get-Date) - $mulai).TotalMilliseconds

Judul "Kecepatan tulis disk tempat AVD berada"
$uji = Join-Path $PSScriptRoot "..\tmp\benchmark.bin"
$dir = Split-Path $uji
if (-not (Test-Path $dir)) { New-Item -ItemType Directory $dir -Force | Out-Null }
$data = New-Object byte[] (64MB)
(New-Object Random).NextBytes($data)
$tulis = Measure-Command { [IO.File]::WriteAllBytes($uji, $data) }
# Hasil baca dibuang ke variabel, bukan lewat pipeline: menyalurkan array 64 MB ke
# Out-Null memaksa PowerShell menelusuri isinya byte demi byte dan yang terukur
# jadi kecepatan pipeline, bukan kecepatan disk.
$baca  = Measure-Command { $null = [IO.File]::ReadAllBytes($uji) }
Remove-Item $uji -Force -ErrorAction SilentlyContinue
"Tulis 64 MB : {0:N0} ms  ({1:N0} MB/s)" -f $tulis.TotalMilliseconds, (64 / $tulis.TotalSeconds)
"Baca  64 MB : {0:N0} ms  ({1:N0} MB/s)" -f $baca.TotalMilliseconds, (64 / $baca.TotalSeconds)

Judul "Virtualization-based Security"
# VBS menjalankan Windows sendiri di atas hypervisor. Bila aktif, WHPX yang dipakai
# emulator menjadi virtualisasi bertingkat dua dan biayanya terasa nyata.
try {
    $dg = Get-CimInstance -ClassName Win32_DeviceGuard `
          -Namespace root\Microsoft\Windows\DeviceGuard -ErrorAction Stop
    [PSCustomObject]@{
        VBS_Status      = switch ($dg.VirtualizationBasedSecurityStatus) {
                              0 { "tidak aktif" } 1 { "aktif tapi tidak berjalan" }
                              2 { "AKTIF dan berjalan" } default { $dg.VirtualizationBasedSecurityStatus } }
        Layanan_Berjalan = ($dg.SecurityServicesRunning -join ', ')
    } | Format-List
} catch {
    "Tidak dapat membaca status Device Guard: $($_.Exception.Message)"
}

Judul "Skema daya"
powercfg /getactivescheme
