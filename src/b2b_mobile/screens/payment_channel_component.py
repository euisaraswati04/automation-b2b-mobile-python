"""Reusable component for PagePaymentMethod.xaml payment channel selection."""

from __future__ import annotations

import time

from appium.webdriver.common.appiumby import AppiumBy
from appium.webdriver.webdriver import WebDriver

from b2b_mobile.screens import screen_actions

_PAGE_TITLE = (AppiumBy.XPATH, "//*[contains(@text,'Metode Pembayaran')]")


class PaymentChannelComponent:
    def __init__(self, driver: WebDriver) -> None:
        self.driver = driver

    def select_channel(self, channel_name: str) -> None:
        if not channel_name or not channel_name.strip():
            raise ValueError("Nama metode pembayaran tidak boleh kosong")
        screen_actions.wait_visible(self.driver, _PAGE_TITLE, 10.0)
        locator = (
            AppiumBy.XPATH,
            f"//android.widget.TextView[contains(@text,{screen_actions.xpath_literal(channel_name)})]",
        )
        option = screen_actions.find_optional(self.driver, locator, 3.0)
        if option is None:
            option = screen_actions.scroll_text_into_view(self.driver, channel_name)
        if option is None:
            raise RuntimeError(f'Channel pembayaran "{channel_name}" tidak ditemukan')
        screen_actions.tap_center(self.driver, option)
        time.sleep(0.8)
        screen_actions.dismiss_dialogs(self.driver, 2, 4.0)
