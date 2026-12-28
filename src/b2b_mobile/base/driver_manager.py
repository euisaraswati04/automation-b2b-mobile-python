"""Singleton Appium AndroidDriver lifecycle manager."""

from __future__ import annotations

from typing import Optional

from appium import webdriver
from appium.options.android import UiAutomator2Options

from b2b_mobile.base import config_loader, fallback_log

_driver: Optional[webdriver.Remote] = None


def start_driver() -> webdriver.Remote:
    """Start the shared Appium session if not already started."""
    global _driver
    if _driver is not None:
        return _driver

    server_url = config_loader.get("appium.serverUrl")
    options = _build_options()
    driver = webdriver.Remote(command_executor=server_url, options=options)

    try:
        driver.update_settings(
            {
                "waitForIdleTimeout": 0,
                "waitForSelectorTimeout": 1000,
            }
        )
    except Exception as exc:  # noqa: BLE001
        fallback_log.record("[DriverManager]", "Gagal menyetel setting Appium", exc)

    _driver = driver
    return _driver


def get_driver() -> webdriver.Remote:
    if _driver is None:
        raise RuntimeError("Driver not started")
    return _driver


def stop_driver() -> None:
    global _driver
    if _driver is not None:
        try:
            _driver.quit()
        finally:
            _driver = None


def _build_options() -> UiAutomator2Options:
    options = UiAutomator2Options()
    options.platform_name = config_loader.get_optional("platformName", "Android")
    options.device_name = config_loader.get_optional("deviceName", "Android")
    platform_version = config_loader.get_optional("platformVersion", "")
    if platform_version:
        options.platform_version = platform_version
    options.automation_name = config_loader.get_optional("automationName", "UiAutomator2")

    app_package = config_loader.get_optional("appPackage", "")
    if app_package:
        options.app_package = app_package
    app_activity = config_loader.get_optional("appActivity", "")
    if app_activity:
        options.app_activity = app_activity
    app_wait_activity = config_loader.get_optional("appWaitActivity", "*")
    if app_wait_activity:
        options.app_wait_activity = app_wait_activity

    options.set_capability("enforceXPath1", config_loader.get_bool("enforceXPath1", True))
    options.set_capability("noReset", config_loader.get_bool("noReset", False))
    options.set_capability("newCommandTimeout", config_loader.get_int("newCommandTimeoutSeconds", 120))
    options.set_capability(
        "uiautomator2ServerInstallTimeout",
        config_loader.get_int("uiautomator2ServerInstallTimeoutMs", 20000),
    )
    options.set_capability(
        "uiautomator2ServerLaunchTimeout",
        config_loader.get_int("uiautomator2ServerLaunchTimeoutMs", 30000),
    )
    options.set_capability("adbExecTimeout", config_loader.get_int("adbExecTimeoutMs", 20000))
    options.set_capability("appWaitDuration", config_loader.get_int("appWaitDurationMs", 20000))
    options.set_capability(
        "skipServerInstallation",
        config_loader.get_bool("skipServerInstallation", False),
    )
    options.set_capability(
        "skipDeviceInitialization",
        config_loader.get_bool("skipDeviceInitialization", False),
    )

    udid = config_loader.get_optional("udid", "")
    if udid:
        options.udid = udid
    return options
