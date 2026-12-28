"""Page Object for Cart (Troli): clear, download template, upload XLSX, TOP, and checkout."""

from __future__ import annotations

import base64
import time
from pathlib import Path
from typing import List

from appium.webdriver.common.appiumby import AppiumBy
from appium.webdriver.webdriver import WebDriver

from b2b_mobile.base import app_guard, config_loader
from b2b_mobile.screens import bottom_nav, runtime_permission, screen_actions
from b2b_mobile.services.models import CartSkuRow

_HOME_MARKER = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().textContains("Cari Produk Anda")',
)
_DELETE_BUTTON = (AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("Hapus")')
_DOWNLOAD_TEMPLATE = (AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("Download Template")')
_UPLOAD_FILE_BUTTON = (AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("Upload File")')
_CHECKOUT_BUTTON = (AppiumBy.XPATH, "//android.widget.Button[contains(@text,'Check')]")
_VOUCHER_ENTRY = (AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().textContains("Voucher")')
_VOUCHER_INPUT = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().className("android.widget.EditText").textContains("Kode Voucher")',
)
_VOUCHER_APPLY = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().className("android.widget.Button").text("Gunakan")',
)
_VOUCHER_SELECTED = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().textContains("Voucher Terpilih")',
)
_CONTINUE_ORDER = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().className("android.widget.Button").text("Lanjutkan Pesanan")',
)
_TERM_OF_PAYMENT_FIELD = (AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().textContains("Term")')
_TERM_FIELD_CBD = (AppiumBy.XPATH, "//android.widget.EditText[@text='Cash Before Delivery']")
_TERM_OPTION_CBD = (AppiumBy.XPATH, "//android.widget.CheckedTextView[@text='Cash Before Delivery']")
_PAYMENT_METHOD_ENTRY = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().textContains("Metode Pembayaran")',
)
_PAYMENT_METHOD_BCA = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().className("android.widget.TextView").textContains("BCA")',
)
_COMPLETE_ORDER_BUTTON = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().className("android.widget.Button").text("Kirim Pesanan")',
)
_PAYMENT_PAGE_MARKER = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().textContains("No Transaksi")',
)
_BACK_TO_HOME_BUTTON = (
    AppiumBy.XPATH,
    "//*[contains(@text,'Kembali') and contains(@text,'Beranda')]",
)
_SUSPEND_MESSAGE = (AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().textContains("mohon maaf")')
_NO_APP_SHEET = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().textContains("No apps can perform")',
)
_DOCUMENTS_TOOLBAR = (AppiumBy.ID, "com.android.documentsui:id/toolbar")
_DOCUMENTS_TOOLBAR_GOOGLE = (AppiumBy.ID, "com.google.android.documentsui:id/toolbar")
_DOCUMENTS_SHOW_ROOTS = (AppiumBy.ACCESSIBILITY_ID, "Show roots")
_DOCUMENTS_DOWNLOADS_ROOT = (AppiumBy.XPATH, "//*[@text='Downloads']")
_STOCK_CONFIRM_BUTTON = (
    AppiumBy.XPATH,
    "//android.widget.Button[contains(@text,'Lakukan Pembayaran')]",
)


class CartScreen:
    def __init__(self, driver: WebDriver) -> None:
        self.driver = driver
        self.remote_dir = config_loader.get_optional("cart.upload.remoteDir", "/sdcard/Download")

    def _recover_if_app_died(self) -> None:
        if app_guard.restart_if_dead(self.driver, _HOME_MARKER):
            print("[CartScreen] Aplikasi sempat mati - buka ulang Troli")
            self.open_cart()

    def open_cart(self) -> None:
        print("[CartScreen] Buka halaman Troli")
        bottom_nav.tap(self.driver, bottom_nav.TROLI)
        if screen_actions.find_optional(self.driver, _UPLOAD_FILE_BUTTON, 10.0) is None:
            raise RuntimeError("Halaman Troli tidak terbuka - tombol Upload File tidak muncul")

    def clear_cart_if_needed(self) -> None:
        delete_btn = screen_actions.find_optional(self.driver, _DELETE_BUTTON, 5.0)
        if delete_btn is None:
            print("[CartScreen] Troli sudah kosong")
            return
        print("[CartScreen] Hapus seluruh item di troli")
        screen_actions.tap_center(self.driver, delete_btn)
        screen_actions.tap_required(
            self.driver, screen_actions.DIALOG_CONFIRM_PRIMARY, 5.0, "konfirmasi hapus item"
        )
        time.sleep(1.5)

    def download_template_if_needed(self) -> None:
        dl = screen_actions.find_optional(self.driver, _DOWNLOAD_TEMPLATE, 5.0)
        if dl is None:
            return
        screen_actions.tap_center(self.driver, dl)
        screen_actions.dismiss_dialogs(self.driver, 2, 15.0)
        if screen_actions.find_optional(self.driver, _NO_APP_SHEET, 3.0) is not None:
            self.driver.back()
            time.sleep(1.0)

    def upload_cart_file(self, local_file: Path) -> None:
        if not local_file or not local_file.is_file():
            raise FileNotFoundError(f"File upload tidak ditemukan: {local_file}")
        file_name = local_file.name
        remote_path = f"{self.remote_dir.rstrip('/')}/{file_name}"
        print(f"[CartScreen] Push file ke device: {remote_path}")
        self.driver.push_file(remote_path, base64.b64encode(local_file.read_bytes()).decode("ascii"))
        self._recover_if_app_died()
        screen_actions.tap_required(self.driver, _UPLOAD_FILE_BUTTON, 10.0, "tombol Upload File")
        self._select_file_in_picker(file_name)

    def _select_file_in_picker(self, file_name: str) -> None:
        toolbar = screen_actions.find_optional_any(
            self.driver, 10.0, (_DOCUMENTS_TOOLBAR, _DOCUMENTS_TOOLBAR_GOOGLE)
        )
        if toolbar is None:
            raise RuntimeError("Documents picker tidak terbuka setelah menekan Upload File")
        entry_locator = (
            AppiumBy.XPATH,
            f"//*[contains(@text,{screen_actions.xpath_literal(file_name)})]",
        )
        entry = screen_actions.find_optional(self.driver, entry_locator, 4.0)
        if entry is None:
            screen_actions.tap_required(self.driver, _DOCUMENTS_SHOW_ROOTS, 5.0, "Show roots")
            screen_actions.tap_required(self.driver, _DOCUMENTS_DOWNLOADS_ROOT, 5.0, "Downloads")
            time.sleep(1.0)
            entry = screen_actions.find_optional(self.driver, entry_locator, 6.0)
        if entry is None:
            raise RuntimeError(f"File {file_name} tidak ditemukan di Documents picker")
        screen_actions.tap_center(self.driver, entry)
        time.sleep(1.5)

    def verify_cart_upload_result(self, rows: List[CartSkuRow]) -> None:
        if not rows:
            return
        screen_actions.dismiss_dialogs(self.driver, 2, 5.0)
        first_sku = rows[0].sku
        if screen_actions.scroll_text_into_view(self.driver, first_sku) is None:
            raise RuntimeError(f"SKU hasil upload {first_sku} tidak tampil di Troli")

    def select_cash_before_delivery(self) -> bool:
        if screen_actions.find_optional(self.driver, _SUSPEND_MESSAGE, 2.0) is not None:
            raise RuntimeError("Customer dalam status suspend.")
        if screen_actions.find_optional(self.driver, _TERM_FIELD_CBD, 5.0) is not None:
            return True
        term_field = screen_actions.find_optional(self.driver, _TERM_OF_PAYMENT_FIELD, 10.0)
        if term_field is None:
            raise RuntimeError("Kolom Term of Payment tidak ditemukan di halaman Troli")
        screen_actions.tap_center(self.driver, term_field)
        time.sleep(1.0)
        option = screen_actions.find_optional(self.driver, _TERM_OPTION_CBD, 5.0)
        if option is None:
            print("[CartScreen] Opsi Cash Before Delivery tidak tersedia")
            return False
        screen_actions.tap_center(self.driver, option)
        time.sleep(1.0)
        return screen_actions.find_optional(self.driver, _TERM_FIELD_CBD, 5.0) is not None

    def select_term_of_payment(self, term_name_or_code: str) -> bool:
        if not term_name_or_code or not term_name_or_code.strip():
            return False
        normalized = term_name_or_code.strip()
        if normalized.lower() in {"cash before delivery", "9999"}:
            return self.select_cash_before_delivery()
        if screen_actions.find_optional(self.driver, _SUSPEND_MESSAGE, 2.0) is not None:
            raise RuntimeError("Customer dalam status suspend.")
        lit = screen_actions.xpath_literal(normalized)
        if screen_actions.find_optional(
            self.driver, (AppiumBy.XPATH, f"//android.widget.EditText[contains(@text,{lit})]"), 2.0
        ) is not None:
            return True
        term_field = screen_actions.find_optional(self.driver, _TERM_OF_PAYMENT_FIELD, 10.0)
        if term_field is None:
            raise RuntimeError("Kolom Term of Payment tidak ditemukan di halaman Troli")
        screen_actions.tap_center(self.driver, term_field)
        time.sleep(1.0)
        option = screen_actions.find_optional(
            self.driver,
            (AppiumBy.XPATH, f"//android.widget.CheckedTextView[contains(@text,{lit})]"),
            5.0,
        )
        if option is None:
            self.driver.back()
            return False
        screen_actions.tap_center(self.driver, option)
        time.sleep(1.0)
        return True

    def proceed_to_checkout(self) -> None:
        screen_actions.tap_required(self.driver, _CHECKOUT_BUTTON, 10.0, "tombol Check Out")
        time.sleep(2.0)
        if runtime_permission.allow_if_present(self.driver):
            time.sleep(1.2)
        stock_confirm = screen_actions.find_optional(self.driver, _STOCK_CONFIRM_BUTTON, 3.0)
        if stock_confirm is not None:
            screen_actions.tap_center(self.driver, stock_confirm)
            time.sleep(1.5)

    def proceed_checkout_and_voucher(self, voucher_code: str) -> None:
        self.proceed_to_checkout()
        if not voucher_code or not voucher_code.strip():
            return
        screen_actions.tap_required(self.driver, _VOUCHER_ENTRY, 10.0, "kolom Voucher")
        time.sleep(1.0)
        input_el = screen_actions.wait_visible(self.driver, _VOUCHER_INPUT, 5.0)
        screen_actions.tap_center(self.driver, input_el)
        screen_actions.set_field_value(self.driver, input_el, voucher_code)
        screen_actions.hide_keyboard(self.driver)
        screen_actions.tap_required(self.driver, _VOUCHER_APPLY, 5.0, "tombol Gunakan voucher")
        time.sleep(1.2)
        screen_actions.dismiss_dialogs(self.driver, 1, 10.0)
        if screen_actions.find_optional(self.driver, _VOUCHER_SELECTED, 10.0) is None:
            raise RuntimeError(f"Voucher {voucher_code} tidak tercatat terpilih")
        screen_actions.tap_required(self.driver, _CONTINUE_ORDER, 10.0, "Lanjutkan Pesanan")
        time.sleep(2.0)

    def select_payment_method(self) -> None:
        screen_actions.tap_required(self.driver, _PAYMENT_METHOD_ENTRY, 10.0, "Metode Pembayaran")
        time.sleep(1.0)
        screen_actions.tap_required(self.driver, _PAYMENT_METHOD_BCA, 10.0, "opsi pembayaran BCA")
        time.sleep(0.8)
        screen_actions.dismiss_dialogs(self.driver, 1, 5.0)

    def complete_order_flow(self) -> None:
        screen_actions.tap_required(self.driver, _COMPLETE_ORDER_BUTTON, 10.0, "Kirim Pesanan")
        time.sleep(2.0)
        screen_actions.dismiss_dialogs(self.driver, 2, 10.0)
        if screen_actions.find_optional(self.driver, _PAYMENT_PAGE_MARKER, 20.0) is None:
            raise RuntimeError("Halaman Selesaikan Pembayaran tidak muncul setelah Kirim Pesanan")

    def navigate_back_to_home(self) -> None:
        screen_actions.tap_required(self.driver, _BACK_TO_HOME_BUTTON, 10.0, "Kembali Ke Beranda")
        time.sleep(1.5)
