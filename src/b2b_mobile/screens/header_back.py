"""Top-left header back button helper."""

from __future__ import annotations

from appium.webdriver.common.appiumby import AppiumBy
from appium.webdriver.webdriver import WebDriver
from selenium.common.exceptions import NoSuchElementException

from b2b_mobile.screens import screen_actions


def tap(driver: WebDriver, context: str) -> None:
    header_limit = driver.get_window_size()["height"] // 4
    top_left = None
    best_score = 10**9
    for candidate in driver.find_elements(AppiumBy.CLASS_NAME, "android.widget.ImageView"):
        try:
            if not candidate.is_displayed():
                continue
            box = candidate.rect
            if box["y"] > header_limit:
                continue
            score = box["x"] + box["y"]
            if score < best_score:
                best_score = score
                top_left = candidate
        except Exception:  # noqa: BLE001
            continue

    if top_left is None:
        raise NoSuchElementException(f"Tombol back di header tidak ditemukan pada {context}")
    print(f"[HeaderBack] Kembali dari {context}")
    screen_actions.tap_center(driver, top_left)
