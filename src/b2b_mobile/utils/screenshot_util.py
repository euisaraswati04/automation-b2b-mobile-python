"""Screenshot capture helper saving PNGs under target/screenshots and attaching to Allure."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Optional

from appium.webdriver.webdriver import WebDriver

from b2b_mobile.base import config_loader

try:
    import allure
except ImportError:  # pragma: no cover - optional runtime dependency
    allure = None


def _screenshot_dir() -> Path:
    return config_loader.project_root() / "target" / "screenshots"


def capture(driver: WebDriver, filename: str, destination: Optional[Path] = None) -> Path:
    target = destination if destination is not None else (_screenshot_dir() / filename)
    target.parent.mkdir(parents=True, exist_ok=True)
    png_bytes = driver.get_screenshot_as_png()
    target.write_bytes(png_bytes)
    if allure is not None:
        try:
            allure.attach(
                png_bytes,
                name=target.name,
                attachment_type=allure.attachment_type.PNG,
            )
        except Exception:  # noqa: BLE001
            pass
    print(f"[ScreenshotUtil] Screenshot tersimpan di {target}")
    return target


def capture_with_timestamp(driver: WebDriver, prefix: str) -> Path:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return capture(driver, f"{prefix}_{ts}.png")
