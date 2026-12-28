"""Page Object for Search Product screen."""

from __future__ import annotations

import time

from appium.webdriver.common.appiumby import AppiumBy
from appium.webdriver.webdriver import WebDriver
from selenium.common.exceptions import NoSuchElementException

from b2b_mobile.screens import header_back, screen_actions

_HOME_PLACEHOLDER = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().textContains("Cari Produk Anda")',
)
_SEARCH_FIELD_ID = (AppiumBy.ID, "com.Bisnis.AstraOtoshop:id/search_src_text")
_SEARCH_FIELD_CLASS = (AppiumBy.CLASS_NAME, "android.widget.AutoCompleteTextView")
_ADD_TO_CART_BUTTON = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().textContains("Tambah Ke Troli")',
)
_ADD_TO_CART_CONFIRM_OK = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().className("android.widget.Button").text("Ok")',
)
_PLUS_BUTTON = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().className("android.widget.ImageView").instance(8)',
)


class SearchScreen:
    def __init__(self, driver: WebDriver) -> None:
        self.driver = driver

    def focus_search_field(self) -> None:
        field = screen_actions.find_optional_any(
            self.driver, 10.0, (_SEARCH_FIELD_ID, _SEARCH_FIELD_CLASS, _HOME_PLACEHOLDER)
        )
        if field is None:
            raise NoSuchElementException("Search field tidak ditemukan pada layar pencarian")
        screen_actions.tap_center(self.driver, field)
        time.sleep(0.5)

    def type_sku(self, sku: str) -> None:
        field = screen_actions.find_optional_any(
            self.driver, 10.0, (_SEARCH_FIELD_ID, _SEARCH_FIELD_CLASS)
        )
        if field is None:
            raise NoSuchElementException("Kolom input SKU tidak ditemukan")
        screen_actions.tap_center(self.driver, field)
        for attempt in range(1, 4):
            try:
                field.clear()
            except Exception:  # noqa: BLE001
                screen_actions.set_field_value(self.driver, field, "")
            screen_actions.set_field_value(self.driver, field, sku)
            time.sleep(0.4)
            text = (field.text or "").strip()
            if text.lower() == sku.lower():
                return
            print(f"[SearchScreen] Retry {attempt} SKU={sku}, got={text!r}")

    def submit_search(self) -> None:
        try:
            self.driver.execute_script("mobile: performEditorAction", {"action": "search"})
        except Exception:  # noqa: BLE001
            self.driver.press_keycode(66)  # KEYCODE_ENTER
        time.sleep(1.5)
        screen_actions.hide_keyboard(self.driver)

    def scroll_results_slightly(self) -> None:
        size = self.driver.get_window_size()
        x = size["width"] // 2
        self.driver.swipe(x, int(size["height"] * 0.72), x, int(size["height"] * 0.35), 400)
        time.sleep(0.5)

    def increase_quantity(self, times: int = 1) -> None:
        if times <= 0:
            return
        btn = screen_actions.find_optional(self.driver, _PLUS_BUTTON, 4.0)
        if btn is None:
            print("[SearchScreen] Tombol increment kuantitas tidak ditemukan, gunakan qty default")
            return
        for _ in range(times):
            screen_actions.tap_center(self.driver, btn)
            time.sleep(0.3)

    def tap_tambah_ke_troli(self) -> None:
        screen_actions.tap_required(
            self.driver, _ADD_TO_CART_BUTTON, 8.0, "tombol Tambah Ke Troli"
        )
        time.sleep(0.8)

    def confirm_add_to_cart_if_shown(self) -> None:
        ok = screen_actions.find_optional_any(
            self.driver, 5.0, (_ADD_TO_CART_CONFIRM_OK, screen_actions.DIALOG_POSITIVE_TEXT)
        )
        if ok is not None:
            screen_actions.tap_center(self.driver, ok)
            time.sleep(0.5)

    def back_to_home(self) -> None:
        for step in range(1, 4):
            if screen_actions.find_optional(self.driver, _HOME_PLACEHOLDER, 1.5) is not None:
                print(f"[SearchScreen] Sudah di Home setelah {step - 1} kali back")
                return
            header_back.tap(self.driver, "layar pencarian")
            time.sleep(0.8)
        screen_actions.wait_visible(self.driver, _HOME_PLACEHOLDER, 10.0)
