"""Foreground guard and automatic recovery when Android kills the app (ANR)."""

from __future__ import annotations

import time
from typing import Tuple

from appium.webdriver.webdriver import WebDriver

from b2b_mobile.base import config_loader, ui_timeouts


def is_foreground(driver: WebDriver) -> bool:
    pkg = config_loader.get_optional("appPackage", "")
    if not pkg:
        return True
    try:
        return driver.current_package == pkg
    except Exception as exc:  # noqa: BLE001
        print(f"[AppGuard] Gagal membaca paket aktif: {exc}")
        return False


def restart_if_dead(driver: WebDriver, ready_marker: Tuple[str, str]) -> bool:
    """Restart the app if it is no longer in the foreground.

    Returns ``True`` when a restart occurred so the caller can re-navigate from Home.
    """
    if is_foreground(driver):
        return False
    pkg = config_loader.get_optional("appPackage", "")
    if not pkg:
        print("[AppGuard] appPackage tidak diketahui - pemulihan dilewati.")
        return False

    print(f"[AppGuard] Aplikasi tidak lagi di layar - menjalankan ulang {pkg}")
    try:
        driver.execute_script("mobile: terminateApp", {"appId": pkg})
    except Exception:  # noqa: BLE001
        pass
    driver.execute_script("mobile: activateApp", {"appId": pkg})

    settle_sec = config_loader.get_float("app.settleSeconds", 45.0)
    deadline = time.monotonic() + settle_sec
    while time.monotonic() < deadline:
        try:
            if driver.find_elements(*ready_marker):
                print("[AppGuard] Aplikasi kembali siap.")
                return True
        except Exception:  # noqa: BLE001
            pass
        time.sleep(ui_timeouts.poll(1.0))

    raise RuntimeError(
        f"Aplikasi dijalankan ulang tetapi penanda belum tampak setelah {int(settle_sec)} detik."
    )
