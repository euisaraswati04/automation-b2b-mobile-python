"""Page Object for Report / Pesanan Saya screen."""

from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Optional

from appium.webdriver.common.appiumby import AppiumBy
from appium.webdriver.webdriver import WebDriver

from b2b_mobile.base import app_guard
from b2b_mobile.screens import bottom_nav, header_back, screen_actions
from b2b_mobile.utils import screenshot_util

_PESANAN_SAYA = (AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("Pesanan Saya")')
_DETAIL_BUTTON = (AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("Details")')
_DETAIL_PAGE_MARKER = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().textContains("Detail Pesanan")',
)
_HOME_PLACEHOLDER = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().textContains("Cari Produk Anda")',
)
_ORDER_NUMBER_PATTERN = re.compile(r"^[A-Z]{0,2}\d{6,}$")


class ReportScreen:
    def __init__(self, driver: WebDriver) -> None:
        self.driver = driver

    def open_report_menu(self) -> None:
        bottom_nav.tap(self.driver, bottom_nav.LAPORAN)
        screen_actions.wait_visible(self.driver, _PESANAN_SAYA, 10.0)

    def open_report_orders(self) -> None:
        if app_guard.restart_if_dead(self.driver, _HOME_PLACEHOLDER):
            self.open_report_menu()
        screen_actions.tap_required(self.driver, _PESANAN_SAYA, 10.0, "menu Pesanan Saya")
        time.sleep(1.0)

    def open_first_order_detail(self) -> bool:
        detail = screen_actions.find_optional(self.driver, _DETAIL_BUTTON, 10.0)
        if detail is None:
            return False
        screen_actions.tap_center(self.driver, detail)
        time.sleep(1.0)
        return True

    def is_detail_displayed(self) -> bool:
        return screen_actions.find_optional(self.driver, _DETAIL_PAGE_MARKER, 5.0) is not None

    def extract_order_identifier(self) -> Optional[str]:
        candidates = []
        for el in self.driver.find_elements(AppiumBy.CLASS_NAME, "android.widget.TextView"):
            try:
                text = (el.text or "").replace(" ", "").strip()
            except Exception:  # noqa: BLE001
                continue
            if text and _ORDER_NUMBER_PATTERN.match(text):
                candidates.append(text)
        return max(candidates, key=len) if candidates else None

    def capture_detail_screenshot(self) -> Path:
        return screenshot_util.capture(self.driver, "laporan_penjualan.png")

    def back_to_order_list(self) -> None:
        header_back.tap(self.driver, "detail pesanan")
        time.sleep(0.8)

    def exit_report_section(self) -> None:
        header_back.tap(self.driver, "daftar pesanan")
        time.sleep(0.8)

    def back_to_home_from_report(self) -> None:
        bottom_nav.tap(self.driver, bottom_nav.HOME)
        screen_actions.wait_visible(self.driver, _HOME_PLACEHOLDER, 10.0)
