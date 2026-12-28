# Tutorial Lengkap Handover — Automation B2B Mobile (Python)

Dokumen ini adalah panduan lengkap untuk menjalankan, mengonfigurasi, dan mengembangkan
project **`automation-b2b-mobile-python`** (Appium + pytest + SQL Server) di laptop
developer atau di server automation Windows.

---

## 1. Gambaran Umum Project

Suite otomasi UI Android untuk aplikasi **Astra Otoshop Bisnis (`com.Bisnis.AstraOtoshop`)**
hasil migrasi dari project Java (`automation-b2b-mobile`) ke **Python 3.10+**.

Cakupan test:
| Marker pytest | File Test | Deskripsi |
|---|---|---|
| `-m unit` | `tests/unit/*.py` | Unit test offline (tanpa emulator & tanpa DB) |
| `-m daily` | `test_login.py`, `test_home.py`, `test_search.py` | Suite harian ringan (Login → Home Poin/Koin → Search & Add to Cart) |
| `-m full` | `test_cart.py`, `test_report.py` | Suite Cart (upload Excel dari DB + checkout CBD) & Laporan |
| `-m scenarios` | `test_order_scenarios.py`, `test_invoice_payment_scenarios.py` | **29 skenario transaksi**: `ORD01`–`ORD10` (Order CBD & TOP) dan `ARE01`–`ARE19` (Bayar Faktur / AR ePayment) |

---

## 2. Prasyarat yang Perlu Diinstal

Di mesin baru, siapkan:
1. **Python 3.10+** (saat install centang **Add Python to PATH**).
2. **Node.js LTS** + **Appium Server** (`npm install -g appium && appium driver install uiautomator2`).
3. **Android SDK `platform-tools` (`adb`)** — atau pakai folder `tools\android-sdk` dari mesin automation.
4. **ODBC Driver 17 for SQL Server** — wajib untuk library `pyodbc` agar bisa konek ke database `AOPPORTAL` dan menulis report ke `Automation_Report`.
5. **VS Code** *(disarankan)* + extension **Python** (Microsoft).
6. **Perangkat Android**:
   - HP fisik Android via USB (aktifkan *Developer Options* → *USB Debugging*), **atau**
   - Emulator Android (`scripts\emulator.cmd start` — butuh WHPX/Hyper-V aktif di Windows).

> **Catatan Akses Admin:** Untuk menjalankan `scripts\setup.cmd`, `pytest`, dan test via **HP Android fisik**, **tidak perlu akses Administrator**. Admin hanya diperlukan bila ingin mengaktifkan fitur Windows *Hyper-V / WHPX* untuk emulator.

---

## 3. Langkah Setup Pertama Kali

Buka **Command Prompt / PowerShell** di folder `automation-b2b-mobile-python`:

```bat
:: 1. Buat virtual environment (.venv) dan install seluruh dependency Python
scripts\setup.cmd
```

Script ini otomatis:
- Membuat folder `.venv\`
- Menginstal semua package dari `requirements.txt` (`Appium-Python-Client`, `selenium`, `pytest`, `allure-pytest`, `openpyxl`, `pyodbc`)
- Menyalin `config\config.local.properties.example` menjadi `config\config.local.properties` jika belum ada.

---

## 4. Konfigurasi (`config\`)

Urutan prioritas pembacaan konfigurasi oleh `src/b2b_mobile/base/config_loader.py`:
```text
CLI (--profile / --scenarios / --pin)
  → Environment Variable (mis. DB_PASSWORD, APP_PIN)
  → config\config.local.properties      (lokal & gitignored - tempat kredensial)
  → config\config.<profile>.properties  (emulator / device)
  → config\config.properties            (default bersama)
```

Buka **`config\config.local.properties`** lalu sesuaikan:
```properties
# Akun uji aplikasi Staging
app.username=1000029185
app.password=ISI_PASSWORD_STAGING
app.pin=123456

# Koneksi SQL Server Staging (AOPPORTAL)
# PENTING: Untuk named instance pakai double backslash (\\) di file .properties Java/Python
db.server=CBTSVR-B2BDVDB\\B2BDEV
db.database=AOPPORTAL
db.user=portalb2bstg
db.password=ISI_PASSWORD_DB

# Standar QA Staging
order.top.code=C003
payment.channel.noFee=Permata
payment.channel.withFee=OVO

# Opsional: aktifkan export HTML/email report
report.output.enabled=false
report.email.enabled=false
```

> **Kenapa `db.server` ditulis `\\`?**  
> Karena parser `.properties` memperlakukan `\` sebagai *escape character*. Menulis `\\` memastikan nilai yang dibaca runtime adalah 1 backslash: `CBTSVR-B2BDVDB\B2BDEV`. Saat server mengandung `\`, `config_loader.build_odbc_connection_string()` otomatis menghilangkan port (`1433`).

---

## 5. Cara Menjalankan Test

### A. Unit Test Offline (Tanpa Emulator & Tanpa DB)
```bat
.venv\Scripts\python.exe -m pytest -m unit
```

### B. Suite Harian (Login, Home, Search)
Pastikan perangkat/emulator terhubung (`adb devices` menampilkan status `device`), lalu:
```bat
:: Di Emulator (mode window)
scripts\emulator.cmd start
scripts\run.cmd emulator

:: Di HP Android Fisik (USB Debugging)
scripts\run.cmd device
```

### C. Suite 29 Skenario Transaksi (`ORD01`–`ORD10` & `ARE01`–`ARE19`)
```bat
:: Jalankan semua 29 skenario
scripts\run.cmd emulator -m scenarios

:: Filter hanya Order CBD & TOP (Skema 1-10)
scripts\run.cmd emulator -m scenarios --scenarios=1-10

:: Filter hanya Bayar Faktur (Skema 11-29)
scripts\run.cmd emulator -m scenarios --scenarios=11-29

:: Filter skenario spesifik dengan kode atau angka
scripts\run.cmd emulator -m scenarios --scenarios=ORD03,ARE04
```

### D. Override PIN / Profil Tanpa Mengubah File Config
```bat
scripts\run.cmd emulator -m scenarios --scenarios=ORD03 --pin=123456
```

### E. Suite Cart & Laporan Lama (`test_cart.py`, `test_report.py`)
```bat
scripts\run.cmd emulator -m full
```

### F. Mematikan Emulator Setelah Selesai
```bat
scripts\emulator.cmd stop
```

---

## 6. Prasyarat Data Uji 29 Skenario (Staging)

1. **Order CBD (`ORD01`–`ORD08`)**:
   - Akun `1000029185` tidak dalam status suspend (otomatis di-unsuspend via DB oleh `CartDataService`).
   - Skenario `+ Voucher`: ada voucher aktif yang eligible di `Web_Voucher`.
   - Skenario `+ Point`: saldo `PointGeneral` / `PointShopping` > 0 dan `app.pin` 6 digit valid.
   - Channel standar: **Permata** (tanpa fee) dan **OVO** (dengan fee).
2. **Order TOP (`ORD09`–`ORD10`)**:
   - Menggunakan kode TOP **`C003`**. Untuk `ORD10`, `C003` harus terdaftar di `MasterPath` `eCommerce.InputOrder.TOPEligibleVoucher`.
3. **Bayar Faktur (`ARE01`–`ARE19`)**:
   - Memilih faktur `AR_Invoice.Status = 1` (faktur yang sudah jadi VA otomatis berstatus `2`, jadi tidak terpilih ulang).
   - "Banyak Invoice" memilih tepat **2 invoice**.
   - Skenario **Full Point / Full CN**: pastikan `MasterPath` `ARePayment.Point.MaximumUsePercentage = 100` dan `ARePayment.MinimumTransactionAmount = 0`.
   - Jika data faktur / CN / Point di DB Staging habis, skenario terkait otomatis ditandai **SKIPPED** (`pytest.skip(...)`) tanpa menggagalkan skenario lainnya.

---

## 7. Melihat Hasil & Report

- **Console pytest**: Ringkasan `passed`, `failed`, `skipped`.
- **SQL Server (`Automation_Report`)**: Setiap step dicatat otomatis oleh `report_db_writer.py` saat akhir sesi test.
- **Screenshot**: Tersimpan di `target\screenshots\` (`login.png`, `home.png`, `search.png`, `skema_01.png` s/d `skema_29.png`, serta `fail_*.png` bila gagal).
- **Page Source XML (saat gagal)**: Tersimpan di `target\page-source\` untuk memudahkan pengecekan locator yang berubah.
- **HTML Report & Email**: Aktifkan `report.output.enabled=true` (dan `report.email.enabled=true` jika perlu email) di `config.local.properties`. Hasil HTML ada di `target\report\automation-report.html`.

---

## 8. Peta Kode (Untuk Developer yang Melanjutkan)

```text
src/b2b_mobile/
  base/
    config_loader.py              # Loader *.properties, env var, CLI override, ODBC conn string
    driver_manager.py             # Singleton Appium AndroidDriver (UiAutomator2Options)
    ui_timeouts.py                # Scaling timeout untuk VM/emulator lambat
    app_guard.py                  # Cek foreground & restart otomatis bila ANR
    fallback_log.py               # Penampung log fallback (hanya dicetak saat gagal)
    waits.py                      # wait_gone, wait_steady, click_safely, hide_keyboard
  reporting/
    scenario_reporter.py          # run_step(), Allure step, HTML report, finalizer
    report_db_writer.py           # Batch INSERT ke dbo.automation_report (pyodbc)
    email_sender.py               # SMTP TLS attachment sender (smtplib)
  services/
    models.py                     # Dataclass DTO
    transaction_scenario.py       # Enum 29 skema (ORD01-ORD10, ARE01-ARE19) & filter parser
    cart_data_service.py          # Query DB SKU, voucher, TOP, Point V2, channel pembayaran
    cart_upload_file_builder.py   # Generator XLSX upload cart (openpyxl)
    invoice_payment_data_service.py # Planner faktur, CN, Point, Permata/OVO (Skema 11-29)
  screens/
    screen_actions.py             # Helper bersama wait, tap, dialog, scroll, parser Rupiah
    bottom_nav.py                 # Navigasi bawah: Home, Laporan, Troli, Payment
    header_back.py                # Tombol back di header kiri atas
    runtime_permission.py         # Auto-allow dialog izin Android
    pin_pad_component.py          # Keypad PIN 6 digit (PagePIN)
    payment_channel_component.py  # Selector channel pembayaran (PagePaymentMethod)
    login_screen.py               # Flow login & device conflict
    home_screen.py                # Home, Poin Saya, Koin Saya, Search entry
    search_screen.py              # Pencarian SKU & tambah ke troli
    cart_screen.py                # Troli, clear cart, download template, upload XLSX, TOP
    checkout_screen.py            # Voucher, Point+PIN, Metode Pembayaran, Ringkasan, Submit
    invoice_payment_screen.py     # Bayar Faktur: pilih invoice, CN, Point, Bayar -> VA
    report_screen.py              # Laporan -> Pesanan Saya -> Detail order
  utils/
    screenshot_util.py            # Simpan PNG + attach ke Allure
```

---

## 9. Troubleshooting Singkat

| Gejala | Penyebab & Solusi |
|---|---|
| `No module named 'pyodbc'` / `'pytest'` | Jalankan `scripts\setup.cmd` atau pastikan memakai `.venv\Scripts\python.exe` |
| `IM002: Data source name not found` | Install **ODBC Driver 17 for SQL Server** di Windows |
| `FAIL emulator tidak aktif` | Jalankan `scripts\emulator.cmd start` dulu (atau cek `adb devices`) |
| Emulator layar hitam lama | Normal saat boot karena flag `-no-boot-anim`; tunggu 1–3 menit. Bila > 5 menit, jalankan `scripts\emulator.cmd stop` lalu `scripts\emulator.cmd start cold` |
| `app.pin harus berisi 6 digit` | Isi `app.pin=123456` di `config\config.local.properties` atau lewat `--pin=123456` |
| Warning `ANDROID_UIAUTOMATOR is deprecated` | Hanya *DeprecationWarning* dari `Appium-Python-Client` versi baru; tetap berfungsi normal |
| Elemen berubah setelah update APK | Cek XML di `target\page-source\*.xml` atau sesuaikan locator di `src/b2b_mobile/screens/` |
