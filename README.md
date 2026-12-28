# Automation B2B Mobile (Python) — Astra Otoshop Bisnis

Suite otomasi UI berbasis **Python + Appium + pytest** untuk aplikasi Android
Astra Otoshop Bisnis (`com.Bisnis.AstraOtoshop`). Hasil migrasi penuh dari project Java
`automation-b2b-mobile` untuk kemudahan handover ke developer Python.

## Cakupan Test
- **Suite Harian (`-m daily`)**: `test_login.py`, `test_home.py`, `test_search.py`
- **Suite Cart & Report (`-m full`)**: `test_cart.py`, `test_report.py`
- **29 Skenario Transaksi (`-m scenarios`)**:
  - `test_order_scenarios.py` — `ORD01` s/d `ORD10` (Order CBD & TOP `C003`)
  - `test_invoice_payment_scenarios.py` — `ARE01` s/d `ARE19` (Bayar Faktur / AR ePayment, 1 & 2 invoice, CN, Point, Permata vs OVO)
- **Unit Test Offline (`-m unit`)**: Validasi config, filter 29 skenario, dan parser Rupiah tanpa butuh emulator/DB.

## Struktur Project
```text
config/
  config.properties                 # Konfigurasi default bersama
  config.emulator.properties        # Override profil emulator (VM tanpa GPU)
  config.device.properties          # Override profil device fisik USB
  config.local.properties.example   # Template kredensial lokal (salin ke config.local.properties)
resources/report/                   # Template HTML & aset logo
scripts/                            # Wrapper setup, run, emulator, appium, adb, app, scheduled-run
src/b2b_mobile/
  base/                             # ConfigLoader, DriverManager, UiTimeouts, AppGuard, FallbackLog, waits
  reporting/                        # ScenarioReporter, ReportDbWriter (pyodbc), EmailSender (smtplib)
  services/                         # CartDataService, CartUploadFileBuilder (openpyxl), InvoicePaymentDataService, TransactionScenario
  screens/                          # Page Objects & komponen reusable (BottomNav, PinPad, PaymentChannel, dll.)
  utils/                            # ScreenshotUtil
tests/
  conftest.py                       # Session-scoped Appium driver, ensure_at_home, failure artifacts, report finalizer
  test_*.py                         # End-to-end tests
  unit/                             # Offline unit tests
```

## Quick Start
```bat
:: 1. Setup virtual environment & install dependency Python
scripts\setup.cmd

:: 2. Siapkan config/config.local.properties (sudah gitignored)
::    Isi app.username, app.password, app.pin, db.server (pakai \\ untuk named instance), db.user, db.password

:: 3. Jalankan unit test offline (tanpa emulator/DB)
.venv\Scripts\python.exe -m pytest -m unit

:: 4. Jalankan suite harian di emulator (window mode)
scripts\emulator.cmd start
scripts\run.cmd emulator

:: 5. Jalankan 29 skenario transaksi (atau filter sebagian)
scripts\run.cmd emulator -m scenarios
scripts\run.cmd emulator -m scenarios --scenarios=1-10
scripts\run.cmd emulator -m scenarios --scenarios=11-29
scripts\run.cmd emulator -m scenarios --scenarios=ORD03,ARE04
```

## Prasyarat Mesin
- **Python 3.10+**
- **ODBC Driver 17 for SQL Server** (untuk `pyodbc` koneksi ke `AOPPORTAL` & `Automation_Report`)
- **Appium Server** & **Android SDK platform-tools (`adb`)** (bisa memakai folder `tools/` / `node_modules/` yang sama seperti repo Java atau diinstal global).

## Konfigurasi & Prioritas Override
Urutan prioritas `config_loader.py`:
`CLI (--profile / --scenarios / --pin)` → `Environment Variable` → `config.local.properties` → `config.<profile>.properties` → `config.properties`.

> **Catatan SQL Server Named Instance**: Untuk server seperti `CBTSVR-B2BDVDB\B2BDEV`, tulis `CBTSVR-B2BDVDB\\B2BDEV` di file `.properties` (escape backslash). `build_odbc_connection_string()` otomatis menghilangkan port ketika server mengandung `\`.
