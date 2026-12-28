"""Page Object for PageARList.xaml (Bayar Faktur) through PagePayment.xaml (VA)."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import List

from appium.webdriver.common.appiumby import AppiumBy
from appium.webdriver.webdriver import WebDriver

from b2b_mobile.screens import bottom_nav, screen_actions
from b2b_mobile.screens.payment_channel_component import PaymentChannelComponent
from b2b_mobile.screens.pin_pad_component import PinPadComponent

_BELUM_LUNAS_TAB = (AppiumBy.XPATH, "//android.widget.Button[contains(@text,'Belum Lunas')]")
_LAKUKAN_PEMBAYARAN_BUTTON = (
    AppiumBy.XPATH,
    "//android.widget.Button[contains(@text,'Lakukan Pembayaran')]",
)
_GUNAKAN_CN_BUTTON = (
    AppiumBy.XPATH,
    "//android.widget.Button[contains(@text,'Gunakan Credit Note')]",
)
_TERAPKAN_PILIHAN_BUTTON = (
    AppiumBy.XPATH,
    "//android.widget.Button[contains(@text,'Terapkan Pilihan')]",
)
_POINT_SWITCH = (
    AppiumBy.XPATH,
    "//android.widget.TextView[contains(@text,'Gunakan Point')]/following-sibling::android.widget.Switch[1]",
)
_MAIN_ACTION_BUTTON = (
    AppiumBy.XPATH,
    "//android.widget.Button[contains(@text,'Pilih Metode Pembayaran') or @text='Bayar']",
)
_PAYMENT_PAGE_MARKER = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().textContains("No Transaksi")',
)
_CHANGE_PAYMENT_METHOD_BUTTON = (
    AppiumBy.XPATH,
    "//android.widget.Button[contains(@text,'Ubah Metode Pembayaran')]",
)
_BACK_TO_HOME_BUTTON = (
    AppiumBy.XPATH,
    "//*[contains(@text,'Kembali') and contains(@text,'Beranda')]",
)


@dataclass(frozen=True)
class PaymentSummary:
    total_tagihan: int
    credit_note: int
    point_utama: int
    biaya_layanan: int
    sisa_bayar: int


class InvoicePaymentScreen:
    def __init__(self, driver: WebDriver) -> None:
        self.driver = driver

    def open_payment_menu(self) -> None:
        bottom_nav.tap(self.driver, bottom_nav.PAYMENT)
        screen_actions.wait_visible(self.driver, _BELUM_LUNAS_TAB, 12.0)

    def select_invoices_and_proceed(self, invoice_codes: List[str]) -> None:
        if not invoice_codes:
            raise ValueError("Daftar invoice tidak boleh kosong")
        for code in invoice_codes:
            self._toggle_checkbox_for_code(code, f"Invoice {code}")
        screen_actions.tap_required(
            self.driver, _LAKUKAN_PEMBAYARAN_BUTTON, 12.0, "tombol Lakukan Pembayaran"
        )
        time.sleep(0.8)
        screen_actions.dismiss_dialogs(self.driver, 1, 5.0)
        screen_actions.wait_visible(self.driver, _MAIN_ACTION_BUTTON, 12.0)

    def apply_credit_notes(self, credit_note_codes: List[str]) -> None:
        if not credit_note_codes:
            return
        screen_actions.tap_required(
            self.driver, _GUNAKAN_CN_BUTTON, 12.0, "tombol Gunakan Credit Note"
        )
        time.sleep(1.0)
        for code in credit_note_codes:
            self._toggle_checkbox_for_code(code, f"Credit Note {code}")
        screen_actions.tap_required(
            self.driver, _TERAPKAN_PILIHAN_BUTTON, 12.0, "tombol Terapkan Pilihan"
        )
        time.sleep(1.0)

    def enable_point(self) -> None:
        toggle = screen_actions.find_optional(self.driver, _POINT_SWITCH, 12.0)
        if toggle is None:
            raise RuntimeError("Switch Gunakan Point tidak ditemukan")
        if (toggle.get_attribute("checked") or "").lower() != "true":
            screen_actions.tap_center(self.driver, toggle)
            time.sleep(0.8)

    def select_payment_channel(self, channel_name: str) -> None:
        button = screen_actions.wait_visible(self.driver, _MAIN_ACTION_BUTTON, 12.0)
        if "Pilih Metode Pembayaran" in (button.text or ""):
            screen_actions.tap_center(self.driver, button)
            PaymentChannelComponent(self.driver).select_channel(channel_name)
            time.sleep(1.0)

    def read_payment_summary(self) -> PaymentSummary:
        screen_actions.scroll_text_into_view(self.driver, "Sisa yang harus dibayar")
        return PaymentSummary(
            total_tagihan=screen_actions.read_row_value_amount(self.driver, "Total Tagihan"),
            credit_note=screen_actions.read_row_value_amount(self.driver, "Credit Note"),
            point_utama=screen_actions.read_row_value_amount(self.driver, "Point Utama"),
            biaya_layanan=screen_actions.read_row_value_amount(self.driver, "Biaya Layanan"),
            sisa_bayar=screen_actions.read_row_value_amount(self.driver, "Sisa yang harus dibayar"),
        )

    def submit_payment(self, expect_pin: bool, pin: str, expect_auto_paid: bool) -> None:
        screen_actions.tap_required(self.driver, _MAIN_ACTION_BUTTON, 12.0, "tombol Bayar")
        time.sleep(0.8)
        screen_actions.dismiss_dialogs(self.driver, 1, 5.0)
        if expect_pin:
            pin_pad = PinPadComponent(self.driver)
            if pin_pad.is_displayed(12.0):
                pin_pad.enter_pin(pin)
        screen_actions.dismiss_dialogs(self.driver, 2, 12.0)
        screen_actions.wait_visible(self.driver, _PAYMENT_PAGE_MARKER, 25.0)
        if expect_auto_paid and (
            screen_actions.find_optional(self.driver, _CHANGE_PAYMENT_METHOD_BUTTON, 2.0) is not None
        ):
            raise RuntimeError(
                "Transaksi Full Point/CN tetap menampilkan tombol Ubah Metode Pembayaran"
            )

    def navigate_back_to_home(self) -> None:
        back_home = screen_actions.find_optional(self.driver, _BACK_TO_HOME_BUTTON, 5.0)
        if back_home is not None:
            screen_actions.tap_center(self.driver, back_home)
            time.sleep(1.2)
            return
        self.driver.back()
        time.sleep(1.0)

    def _toggle_checkbox_for_code(self, code: str, label: str) -> None:
        screen_actions.scroll_text_into_view(self.driver, code)
        lit = screen_actions.xpath_literal(code)
        locator = (
            AppiumBy.XPATH,
            f"//android.widget.CheckBox[ancestor::*[.//android.widget.TextView[contains(@text,{lit})]]]",
        )
        checkbox = screen_actions.find_optional(self.driver, locator, 5.0)
        if checkbox is None:
            raise RuntimeError(f"CheckBox untuk {label} tidak ditemukan")
        if (checkbox.get_attribute("checked") or "").lower() != "true":
            screen_actions.tap_center(self.driver, checkbox)
            time.sleep(0.4)
