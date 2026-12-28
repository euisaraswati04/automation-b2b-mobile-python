"""Shared Appium wait and interaction helpers."""

from __future__ import annotations

import time
from typing import Tuple

from appium.webdriver.common.appiumby import AppiumBy
from appium.webdriver.webdriver import WebDriver
from selenium.common.exceptions import (
    NoSuchElementException,
    StaleElementReferenceException,
    WebDriverException,
)
from selenium.webdriver.support.ui import WebDriverWait

from b2b_mobile.base import ui_timeouts

Locator = Tuple[str, str]


def wait_gone(driver: WebDriver, locator: Locator, timeout_sec: float) -> None:
    def _gone(drv: WebDriver) -> bool:
        try:
            el = drv.find_element(*locator)
            return not el.is_displayed()
        except NoSuchElementException:
            return True

    WebDriverWait(
        driver,
        timeout=ui_timeouts.scale(timeout_sec),
        poll_frequency=ui_timeouts.poll(0.2),
        ignored_exceptions=(NoSuchElementException, StaleElementReferenceException),
    ).until(_gone)


def wait_steady(
    driver: WebDriver,
    locator: Locator,
    timeout_sec: float,
    steady_ms: int = 300,
) -> None:
    def _steady(drv: WebDriver) -> bool:
        el = drv.find_element(*locator)
        r1 = el.rect
        time.sleep(steady_ms / 1000.0)
        r2 = el.rect
        return (
            r1["x"] == r2["x"]
            and r1["y"] == r2["y"]
            and r1["width"] == r2["width"]
            and r1["height"] == r2["height"]
        )

    WebDriverWait(
        driver,
        timeout=ui_timeouts.scale(timeout_sec),
        poll_frequency=ui_timeouts.poll(0.2),
        ignored_exceptions=(NoSuchElementException, StaleElementReferenceException),
    ).until(_steady)


def click_safely(driver: WebDriver, el) -> None:
    try:
        el.click()
    except WebDriverException:
        try:
            rect = el.rect
            driver.execute_script(
                "mobile: clickGesture",
                {"x": rect["x"] + rect["width"] // 2, "y": rect["y"] + rect["height"] // 2},
            )
        except Exception:  # noqa: BLE001
            pass


def hide_keyboard_if_visible(driver: WebDriver) -> None:
    try:
        driver.execute_script("mobile: hideKeyboard")
    except Exception:  # noqa: BLE001
        pass


def scroll_text_into_view(driver: WebDriver, text: str) -> None:
    safe = (text or "").replace('"', "")
    try:
        driver.find_element(
            AppiumBy.ANDROID_UIAUTOMATOR,
            f'new UiScrollable(new UiSelector().scrollable(true)).scrollTextIntoView("{safe}")',
        )
    except Exception:  # noqa: BLE001
        pass
