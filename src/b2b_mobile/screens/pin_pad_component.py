"""Reusable component for PagePIN.xaml ("Masukan PIN" 6-digit keypad)."""

from __future__ import annotations

import time

from appium.webdriver.common.appiumby import AppiumBy
from appium.webdriver.webdriver import WebDriver

from b2b_mobile.screens import screen_actions

_PIN_MARKER = (
    AppiumBy.XPATH,
    "//*[contains(@text,'Masukan PIN') or contains(@text,'PIN')]",
)


class PinPadComponent:
    def __init__(self, driver: WebDriver) -> None:
        self.driver = driver

    def is_displayed(self, timeout_sec: float = 5.0) -> bool:
        return screen_actions.find_optional(self.driver, _PIN_MARKER, timeout_sec) is not None

    def enter_pin(self, pin: str) -> None:
        normalized = (pin or "").strip()
        if len(normalized) != 6 or not normalized.isdigit():
            raise ValueError(
                "app.pin harus berisi 6 digit (isi melalui config/config.local.properties atau --pin)"
            )
        if not self.is_displayed(12.0):
            raise RuntimeError("Layar Masukan PIN tidak muncul")
        for digit in normalized:
            screen_actions.tap_required(
                self.driver,
                (AppiumBy.XPATH, f"//android.widget.Button[@text='{digit}']"),
                5.0,
                f"tombol PIN {digit}",
            )
            time.sleep(0.15)
        time.sleep(1.2)
