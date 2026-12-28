"""Shared pytest fixtures mirroring Java SessionBaseTest."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Optional

import pytest
from appium.webdriver.common.appiumby import AppiumBy

from b2b_mobile.base import config_loader, driver_manager, fallback_log
from b2b_mobile.reporting import scenario_reporter
from b2b_mobile.screens import screen_actions

try:
    import allure
except ImportError:  # pragma: no cover
    allure = None

_HOME_MARKER = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().textContains("Cari Produk Anda")',
)
_SUITE_FAILED = False


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--profile",
        action="store",
        default=None,
        help="Profile konfigurasi (mis. emulator, device, atau emulator,staging)",
    )
    parser.addoption(
        "--scenarios",
        action="store",
        default=None,
        help="Filter 29 skenario (mis. all, 1-10, 11-29, ORD03,ARE02)",
    )
    parser.addoption(
        "--pin",
        action="store",
        default=None,
        help="Override app.pin (6 digit) saat eksekusi",
    )


def pytest_configure(config: pytest.Config) -> None:
    profile = config.getoption("--profile")
    scenarios = config.getoption("--scenarios")
    pin = config.getoption("--pin")

    if scenarios:
        config_loader.set_override("scenarios", scenarios)
    if pin:
        config_loader.set_override("app.pin", pin)
    config_loader.reload_config(profile_override=profile)


@pytest.fixture(scope="session")
def appium_driver():
    """Single continuous Appium driver shared across the test session."""
    print("[Session] Mulai sesi Appium AndroidDriver")
    drv = driver_manager.start_driver()
    yield drv
    print("[Session] Menutup sesi Appium dan finalisasi report")
    try:
        scenario_reporter.finalize_reports()
    finally:
        fallback_log.flush_if_failed(_SUITE_FAILED)
        driver_manager.stop_driver()


@pytest.fixture(autouse=True)
def ensure_at_home_before_test(request: pytest.FixtureRequest):
    """Recover to Home before each UI test (mirrors SessionBaseTest.ensureAtHome)."""
    node_path = str(request.node.fspath).replace("\\", "/")
    if "/tests/unit/" in node_path or request.node.name.startswith("test_login"):
        yield
        return

    if "appium_driver" not in request.fixturenames:
        yield
        return

    drv = request.getfixturevalue("appium_driver")
    if screen_actions.find_optional(drv, _HOME_MARKER, 2.0) is None:
        print(f"[Session] Layar bukan Home - memulihkan sebelum {request.node.name}")
        for _ in range(3):
            if screen_actions.find_optional(drv, _HOME_MARKER, 1.5) is not None:
                break
            try:
                drv.back()
            except Exception as exc:  # noqa: BLE001
                print(f"[Session] Back gagal: {exc}")
                break

        if screen_actions.find_optional(drv, _HOME_MARKER, 2.0) is None:
            pkg = config_loader.get_optional("appPackage", "")
            if pkg:
                try:
                    drv.terminate_app(pkg)
                except Exception:  # noqa: BLE001
                    pass
                drv.activate_app(pkg)
                screen_actions.find_optional(
                    drv, _HOME_MARKER, config_loader.get_float("homeWaitSeconds", 30.0)
                )
    yield


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    global _SUITE_FAILED
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed:
        _SUITE_FAILED = True
        drv: Optional[object] = item.funcargs.get("appium_driver")
        if drv is not None:
            _attach_failure_artifacts(drv, item.name)


def _attach_failure_artifacts(driver, test_name: str) -> None:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = "".join(c if c.isalnum() or c in "._-" else "_" for c in test_name)
    root = config_loader.project_root()

    try:
        png = driver.get_screenshot_as_png()
        shot_dir = root / "target" / "screenshots"
        shot_dir.mkdir(parents=True, exist_ok=True)
        (shot_dir / f"fail_{safe_name}_{ts}.png").write_bytes(png)
        if allure is not None:
            allure.attach(png, name=f"fail_{safe_name}", attachment_type=allure.attachment_type.PNG)
    except Exception as exc:  # noqa: BLE001
        print(f"[Session] Gagal mengambil screenshot kegagalan: {exc}")

    try:
        xml = driver.page_source
        if xml:
            xml_dir: Path = root / "target" / "page-source"
            xml_dir.mkdir(parents=True, exist_ok=True)
            xml_path = xml_dir / f"{safe_name}_{ts}.xml"
            xml_path.write_text(xml, encoding="utf-8")
            print(f"[Session] Page source disimpan di {xml_path}")
            if allure is not None:
                allure.attach(
                    xml.encode("utf-8"),
                    name=f"source_{safe_name}",
                    attachment_type=allure.attachment_type.XML,
                )
    except Exception as exc:  # noqa: BLE001
        print(f"[Session] Gagal menyimpan page source: {exc}")
