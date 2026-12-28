"""Android runtime permission controller helper."""

from __future__ import annotations

from appium.webdriver.common.appiumby import AppiumBy
from appium.webdriver.webdriver import WebDriver

from b2b_mobile.screens import screen_actions

_ALLOW_FOREGROUND = (
    AppiumBy.ID,
    "com.android.permissioncontroller:id/permission_allow_foreground_only_button",
)
_ALLOW = (
    AppiumBy.ID,
    "com.android.permissioncontroller:id/permission_allow_button",
)


def allow_if_present(driver: WebDriver) -> bool:
    button = _first_displayed(driver, _ALLOW_FOREGROUND) or _first_displayed(driver, _ALLOW)
    if button is None:
        return False
    print("[RuntimePermission] Setujui dialog izin sistem")
    screen_actions.tap_center(driver, button)
    return True


def _first_displayed(driver: WebDriver, locator):
    try:
        for el in driver.find_elements(*locator):
            if el is not None and el.is_displayed():
                return el
    except Exception:  # noqa: BLE001
        pass
    return None
