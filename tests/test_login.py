"""1. Login Success test."""

from __future__ import annotations

import pytest

from b2b_mobile.base import config_loader
from b2b_mobile.reporting import scenario_reporter
from b2b_mobile.screens.home_screen import HomeScreen
from b2b_mobile.screens.login_screen import LoginScreen
from b2b_mobile.utils import screenshot_util

_APP_RESET_DONE = False


@pytest.mark.daily
def test_login_valid(appium_driver) -> None:
    global _APP_RESET_DONE
    if not _APP_RESET_DONE:
        app_id = config_loader.get("appPackage")
        try:
            appium_driver.terminate_app(app_id)
        except Exception:  # noqa: BLE001
            pass
        try:
            appium_driver.execute_script("mobile: clearApp", {"appId": app_id})
        except Exception as exc:  # noqa: BLE001
            print(f"[LoginTest] clearApp warning: {exc}")
        try:
            appium_driver.activate_app(app_id)
        except Exception as exc:  # noqa: BLE001
            print(f"[LoginTest] activateApp warning: {exc}")
        _APP_RESET_DONE = True

    login = LoginScreen(appium_driver)
    username = config_loader.get("app.username")
    password = config_loader.get("app.password")
    timeout_sec = config_loader.get_float("login.timeoutSeconds", 60.0)

    scenario_reporter.run_step(
        "1. Login Success",
        "1. Login dengan Kode Toko",
        lambda: login.login_with_keyboard(username, password, timeout_sec),
    )

    assert HomeScreen(appium_driver).is_at_home(), "Penanda Home harus tampil setelah login."
    screenshot_util.capture(appium_driver, "login.png")
