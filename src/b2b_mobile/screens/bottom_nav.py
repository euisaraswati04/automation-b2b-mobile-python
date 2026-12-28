"""Bottom navigation helper: Home, Laporan, Scan, Troli, Payment."""

from __future__ import annotations

from appium.webdriver.common.appiumby import AppiumBy
from appium.webdriver.webdriver import WebDriver
from selenium.common.exceptions import NoSuchElementException

from b2b_mobile.screens import screen_actions

HOME = "Home"
LAPORAN = "Laporan"
TROLI = "Troli"
PAYMENT = "Payment"


def tap(driver: WebDriver, label: str) -> None:
    safe = (label or "").replace("'", "")
    label_node = screen_actions.wait_visible(
        driver,
        (AppiumBy.XPATH, f"//android.widget.TextView[contains(@text,'{safe}')]"),
        10.0,
    )
    label_box = label_node.rect
    icon = _find_icon_above(driver, label_box)
    if icon is None:
        raise NoSuchElementException(f'Ikon navigasi "{label}" tidak ditemukan di atas labelnya')
    print(f"[BottomNav] Tap menu {label}")
    screen_actions.tap_center(driver, icon)


def _find_icon_above(driver: WebDriver, label_box: dict):
    gap_limit = label_box["height"] * 3
    label_x = label_box["x"]
    label_y = label_box["y"]
    label_right = label_x + label_box["width"]
    for candidate in driver.find_elements(AppiumBy.CLASS_NAME, "android.widget.ImageView"):
        try:
            if not candidate.is_displayed():
                continue
            box = candidate.rect
            bottom = box["y"] + box["height"]
            if bottom > label_y:
                continue
            if label_y - bottom > gap_limit:
                continue
            center_x = box["x"] + box["width"] // 2
            if label_x <= center_x <= label_right:
                return candidate
        except Exception:  # noqa: BLE001
            continue
    return None
