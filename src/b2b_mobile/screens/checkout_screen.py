"""Page Object for PageCheckout, PageVoucherV2, and PagePointSelection."""

from __future__ import annotations

import time
from dataclasses import dataclass

from appium.webdriver.common.appiumby import AppiumBy
from appium.webdriver.webdriver import WebDriver

from b2b_mobile.screens import screen_actions
from b2b_mobile.screens.payment_channel_component import PaymentChannelComponent
from b2b_mobile.screens.pin_pad_component import PinPadComponent

_CHECKOUT_MARKER = (
    AppiumBy.XPATH,
    "//*[contains(@text,'Ringkasan Belanja') or contains(@text,'Kirim Pesanan')]",
)
_VOUCHER_ENTRY = (AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().textContains("Pilih Voucher")')
_VOUCHER_INPUT = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().className("android.widget.EditText").textContains("Kode Voucher")',
)
_VOUCHER_APPLY = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().className("android.widget.Button").text("Gunakan")',
)
_CONTINUE_ORDER = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().className("android.widget.Button").text("Lanjutkan Pesanan")',
)
_POINT_ENTRY = (AppiumBy.XPATH, "//*[contains(@text,'Gunakan Poin')]")
_POINT_USE_BUTTON = (AppiumBy.XPATH, "//android.widget.Button[contains(@text,'Gunakan')]")
_PAYMENT_METHOD_ENTRY = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().textContains("Metode Pembayaran")',
)
_COMPLETE_ORDER_BUTTON = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().className("android.widget.Button").text("Kirim Pesanan")',
)
_PAYMENT_PAGE_MARKER = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().textContains("No Transaksi")',
)
_PESANAN_SAYA_MARKER = (
    AppiumBy.XPATH,
    "//*[contains(@text,'Pesanan Saya') or contains(@text,'Laporan Pesanan')]",
)
_BACK_TO_HOME_BUTTON = (
    AppiumBy.XPATH,
    "//*[contains(@text,'Kembali') and contains(@text,'Beranda')]",
)


@dataclass(frozen=True)
class CheckoutSummary:
    sub_total: int
    discount_voucher: int
    point_amount: int
    service_fee: int


class CheckoutScreen:
    def __init__(self, driver: WebDriver) -> None:
        self.driver = driver

    def wait_ready(self) -> None:
        screen_actions.wait_visible(self.driver, _CHECKOUT_MARKER, 12.0)

    def apply_voucher(self, voucher_code: str) -> None:
        if not voucher_code or not voucher_code.strip():
            return
        screen_actions.tap_required(self.driver, _VOUCHER_ENTRY, 12.0, "menu Pilih Voucher")
        input_el = screen_actions.wait_visible(self.driver, _VOUCHER_INPUT, 5.0)
        screen_actions.tap_center(self.driver, input_el)
        screen_actions.set_field_value(self.driver, input_el, voucher_code)
        screen_actions.hide_keyboard(self.driver)
        screen_actions.tap_required(self.driver, _VOUCHER_APPLY, 5.0, "tombol Gunakan voucher")
        time.sleep(1.0)
        screen_actions.dismiss_dialogs(self.driver, 2, 12.0)
        screen_actions.tap_required(self.driver, _CONTINUE_ORDER, 12.0, "Lanjutkan Pesanan")
        time.sleep(1.2)

    def apply_point(self, pin: str) -> None:
        screen_actions.tap_required(self.driver, _POINT_ENTRY, 12.0, "menu Gunakan Poin")
        time.sleep(1.0)
        screen_actions.tap_required(self.driver, _POINT_USE_BUTTON, 12.0, "tombol Gunakan jenis point")
        time.sleep(1.0)
        step3_btn = screen_actions.find_optional(self.driver, _POINT_USE_BUTTON, 5.0)
        if step3_btn is not None:
            screen_actions.tap_center(self.driver, step3_btn)
            time.sleep(1.0)
        pin_pad = PinPadComponent(self.driver)
        if pin_pad.is_displayed(5.0):
            pin_pad.enter_pin(pin)
        screen_actions.dismiss_dialogs(self.driver, 1, 3.0)
        self.wait_ready()

    def select_payment_channel(self, channel_name: str) -> None:
        screen_actions.tap_required(self.driver, _PAYMENT_METHOD_ENTRY, 12.0, "menu Metode Pembayaran")
        PaymentChannelComponent(self.driver).select_channel(channel_name)
        self.wait_ready()

    def is_payment_method_visible(self) -> bool:
        return screen_actions.find_optional(self.driver, _PAYMENT_METHOD_ENTRY, 2.0) is not None

    def read_summary(self) -> CheckoutSummary:
        screen_actions.scroll_text_into_view(self.driver, "Biaya Layanan")
        return CheckoutSummary(
            sub_total=screen_actions.read_row_value_amount(self.driver, "Sub Total"),
            discount_voucher=screen_actions.read_row_value_amount(self.driver, "Total Discount Voucher"),
            point_amount=screen_actions.read_row_value_amount(self.driver, "Potongan Poin"),
            service_fee=screen_actions.read_row_value_amount(self.driver, "Biaya Layanan"),
        )

    def submit_order(self, is_cbd: bool) -> None:
        screen_actions.scroll_text_into_view(self.driver, "Kirim Pesanan")
        screen_actions.tap_required(self.driver, _COMPLETE_ORDER_BUTTON, 12.0, "tombol Kirim Pesanan")
        time.sleep(1.5)
        screen_actions.dismiss_dialogs(self.driver, 3, 12.0)
        if is_cbd:
            screen_actions.wait_visible(self.driver, _PAYMENT_PAGE_MARKER, 25.0)
        else:
            found = screen_actions.find_optional_any(
                self.driver, 25.0, (_PESANAN_SAYA_MARKER, _BACK_TO_HOME_BUTTON)
            )
            if found is None:
                raise RuntimeError("Halaman konfirmasi Pesanan Saya tidak muncul setelah Kirim Pesanan TOP")

    def navigate_back_to_home(self) -> None:
        back_home = screen_actions.find_optional(self.driver, _BACK_TO_HOME_BUTTON, 5.0)
        if back_home is not None:
            screen_actions.tap_center(self.driver, back_home)
            time.sleep(1.2)
            return
        self.driver.back()
        time.sleep(1.0)
