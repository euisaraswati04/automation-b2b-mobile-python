"""Page Object for Home screen (Poin Saya, Koin Saya, Search entry)."""

from __future__ import annotations

import time

from appium.webdriver.common.appiumby import AppiumBy
from appium.webdriver.webdriver import WebDriver

from b2b_mobile.screens import header_back, screen_actions

_HOME_SEARCH_PLACEHOLDER = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().textContains("Cari Produk Anda")',
)
_POINTS_ICON_BY_TEXT = (
    AppiumBy.XPATH,
    "//android.widget.TextView[@text='Poin Saya']/following-sibling::android.widget.ImageView[1]",
)
_COINS_ICON_BY_TEXT = (
    AppiumBy.XPATH,
    "//android.widget.TextView[@text='Koin Saya']/following-sibling::android.widget.ImageView[1]",
)
_POINTS_TEXT = (AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().textContains("Poin Saya")')
_COINS_TEXT = (AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().textContains("Koin Saya")')
_POINTS_DETAIL_LOCATORS = (
    (AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().textContains("Detail")'),
    (AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().descriptionContains("Detail")'),
    (AppiumBy.XPATH, "//android.widget.Button[contains(@text,'Detail')]"),
    (AppiumBy.XPATH, "//android.widget.TextView[contains(@text,'Detail')]"),
)
_POINTS_TOTAL_VALUE = (
    AppiumBy.XPATH,
    "//android.widget.TextView[@text='TOTAL POINT ANDA']/following-sibling::android.widget.TextView[1]",
)
_CLOSE_BUTTON = (
    AppiumBy.XPATH,
    "//*[@text='Close' or @text='Tutup' or @text='CLOSE' or @text='OK']",
)


class HomeScreen:
    def __init__(self, driver: WebDriver) -> None:
        self.driver = driver

    def is_at_home(self, timeout_sec: float = 10.0) -> bool:
        return screen_actions.find_optional(self.driver, _HOME_SEARCH_PLACEHOLDER, timeout_sec) is not None

    def open_search_from_home(self) -> None:
        screen_actions.tap_required(
            self.driver, _HOME_SEARCH_PLACEHOLDER, 10.0, "kolom pencarian di Home"
        )
        time.sleep(0.8)

    def open_points_by_amount_or_icon(self) -> None:
        el = screen_actions.find_optional_any(
            self.driver, 8.0, (_POINTS_ICON_BY_TEXT, _POINTS_TEXT)
        )
        if el is None:
            raise RuntimeError("Panel Poin Saya tidak ditemukan di Home")
        print("[HomeScreen] Tap panel Poin Saya")
        screen_actions.tap_center(self.driver, el)
        time.sleep(0.8)

    def open_points_details(self) -> None:
        btn = screen_actions.find_optional_any(self.driver, 8.0, _POINTS_DETAIL_LOCATORS)
        if btn is None:
            raise RuntimeError("Tombol Details Poin tidak ditemukan")
        print("[HomeScreen] Tap Details Poin")
        screen_actions.tap_center(self.driver, btn)
        time.sleep(0.8)

    def read_total_points(self) -> int:
        el = screen_actions.find_optional(self.driver, _POINTS_TOTAL_VALUE, 3.0)
        return screen_actions.parse_rupiah_amount(el.text if el is not None else "")

    def back_from_points_details(self) -> None:
        close_btn = screen_actions.find_optional(self.driver, _CLOSE_BUTTON, 2.0)
        if close_btn is not None:
            screen_actions.tap_center(self.driver, close_btn)
            time.sleep(0.6)
        else:
            header_back.tap(self.driver, "Detail Poin")
            time.sleep(0.6)

        if not self.is_at_home(2.0):
            close_panel = screen_actions.find_optional(self.driver, _CLOSE_BUTTON, 2.0)
            if close_panel is not None:
                screen_actions.tap_center(self.driver, close_panel)
            else:
                header_back.tap(self.driver, "Panel Poin")
            time.sleep(0.6)

    def open_coins_by_amount_or_icon(self) -> None:
        el = screen_actions.find_optional_any(
            self.driver, 8.0, (_COINS_ICON_BY_TEXT, _COINS_TEXT)
        )
        if el is None:
            raise RuntimeError("Panel Koin Saya tidak ditemukan di Home")
        print("[HomeScreen] Tap panel Koin Saya")
        screen_actions.tap_center(self.driver, el)
        time.sleep(0.8)

    def back_to_home_from_coins(self) -> None:
        close_btn = screen_actions.find_optional(self.driver, _CLOSE_BUTTON, 2.0)
        if close_btn is not None:
            screen_actions.tap_center(self.driver, close_btn)
            time.sleep(0.6)
        elif not self.is_at_home(1.5):
            header_back.tap(self.driver, "Panel Koin")
            time.sleep(0.6)
