"""Shared UI interaction helpers for all screen page objects."""

from __future__ import annotations

import re
import time
from typing import Iterable, Optional, Tuple

from appium.webdriver.common.appiumby import AppiumBy
from appium.webdriver.webdriver import WebDriver
from selenium.common.exceptions import (
    NoSuchElementException,
    StaleElementReferenceException,
)
from selenium.webdriver.support.ui import WebDriverWait

from b2b_mobile.base import ui_timeouts

Locator = Tuple[str, str]

DIALOG_CONFIRM_PRIMARY: Locator = (AppiumBy.ID, "android:id/button1")
DIALOG_POSITIVE_TEXT: Locator = (
    AppiumBy.XPATH,
    "//*[@text='OK' or @text='Ok' or @text='ok' or @text='Ya' or @text='Yes' or @text='YA']",
)


def xpath_literal(value: Optional[str]) -> str:
    if value is None:
        return "''"
    if "'" not in value:
        return f"'{value}'"
    parts = value.split("'")
    quoted = ", \"'\", ".join(f"'{p}'" for p in parts)
    return f"concat({quoted})"


def parse_rupiah_amount(raw: Optional[str]) -> int:
    if not raw or not raw.strip():
        return 0
    digits = re.sub(r"[^0-9]", "", raw)
    return int(digits) if digits else 0


def wait_visible(driver: WebDriver, locator: Locator, timeout_sec: float):
    def _visible(drv: WebDriver):
        el = drv.find_element(*locator)
        return el if el is not None and el.is_displayed() else False

    return WebDriverWait(
        driver,
        timeout=ui_timeouts.scale(timeout_sec),
        poll_frequency=ui_timeouts.poll(0.25),
        ignored_exceptions=(NoSuchElementException, StaleElementReferenceException),
    ).until(_visible)


def find_optional(driver: WebDriver, locator: Locator, timeout_sec: float):
    try:
        return wait_visible(driver, locator, timeout_sec)
    except Exception:  # noqa: BLE001
        return None


def find_optional_any(driver: WebDriver, timeout_sec: float, locators: Iterable[Locator]):
    scaled = ui_timeouts.scale(timeout_sec)
    deadline = time.monotonic() + scaled
    loc_list = list(locators)
    while time.monotonic() <= deadline:
        for locator in loc_list:
            try:
                for el in driver.find_elements(*locator):
                    if el.is_displayed():
                        return el
            except Exception:  # noqa: BLE001
                continue
        time.sleep(ui_timeouts.poll(0.25))
    return None


def tap_center(driver: WebDriver, el) -> None:
    rect = el.rect
    driver.execute_script(
        "mobile: clickGesture",
        {"x": rect["x"] + rect["width"] // 2, "y": rect["y"] + rect["height"] // 2},
    )


def tap_required(driver: WebDriver, locator: Locator, timeout_sec: float, label: str):
    el = find_optional(driver, locator, timeout_sec)
    if el is None:
        raise NoSuchElementException(f"Elemen tidak ditemukan: {label}")
    tap_center(driver, el)
    return el


def dismiss_dialogs(driver: WebDriver, max_dialogs: int, first_timeout_sec: float) -> None:
    timeout = first_timeout_sec
    for _ in range(max_dialogs):
        ok_btn = find_optional_any(driver, timeout, (DIALOG_CONFIRM_PRIMARY, DIALOG_POSITIVE_TEXT))
        if ok_btn is None:
            return
        tap_center(driver, ok_btn)
        time.sleep(0.6)
        timeout = 2.0


def set_field_value(driver: WebDriver, field, value: str) -> None:
    driver.execute_script("mobile: replaceElementValue", {"elementId": field.id, "text": value})
    time.sleep(0.4)


def hide_keyboard(driver: WebDriver) -> None:
    try:
        driver.execute_script("mobile: hideKeyboard")
    except Exception:  # noqa: BLE001
        pass


def scroll_text_into_view(driver: WebDriver, text: str):
    safe = (text or "").replace('"', "")
    try:
        return driver.find_element(
            AppiumBy.ANDROID_UIAUTOMATOR,
            f'new UiScrollable(new UiSelector().scrollable(true))'
            f'.scrollIntoView(new UiSelector().textContains("{safe}"))',
        )
    except Exception:  # noqa: BLE001
        return find_optional(
            driver,
            (AppiumBy.XPATH, f"//*[contains(@text,{xpath_literal(text)})]"),
            2.0,
        )


def read_row_value_text(driver: WebDriver, label_text: str) -> str:
    lit = xpath_literal(label_text)
    el = find_optional(
        driver,
        (
            AppiumBy.XPATH,
            f"//android.widget.TextView[contains(@text,{lit})]"
            "/following-sibling::android.widget.TextView[1]",
        ),
        2.0,
    )
    if el is None:
        el = find_optional(
            driver,
            (
                AppiumBy.XPATH,
                f"//android.widget.TextView[contains(@text,{lit})]"
                "/following-sibling::*//android.widget.TextView[1]",
            ),
            2.0,
        )
    return (el.text or "") if el is not None else ""


def read_row_value_amount(driver: WebDriver, label_text: str) -> int:
    return parse_rupiah_amount(read_row_value_text(driver, label_text))
