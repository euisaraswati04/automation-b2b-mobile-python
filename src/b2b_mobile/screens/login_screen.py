"""Page Object for Login flow (runtime permissions, store code, password, device conflict)."""

from __future__ import annotations

import time
from typing import Optional

from appium.webdriver.common.appiumby import AppiumBy
from appium.webdriver.webdriver import WebDriver
from selenium.common.exceptions import TimeoutException

from b2b_mobile.base import config_loader, fallback_log, ui_timeouts
from b2b_mobile.screens import runtime_permission, screen_actions

_PKG = "com.Bisnis.AstraOtoshop"

_HOME_MARKER = (
    AppiumBy.ANDROID_UIAUTOMATOR,
    'new UiSelector().textContains("Cari Produk Anda")',
)
_LOGIN_TAB_CANDIDATES = (
    (AppiumBy.XPATH, "//android.widget.TextView[@text='Login' or @text='Masuk']"),
    (AppiumBy.XPATH, "//android.widget.TextView[@text='Login' or @text='Masuk']/.."),
    (
        AppiumBy.XPATH,
        "//android.widget.TextView[@text='Login' or @text='Masuk']/preceding-sibling::android.widget.ImageView[1]",
    ),
)
_STORE_FIELDS = (
    (AppiumBy.ID, f"{_PKG}:id/et_store_code"),
    (AppiumBy.ID, f"{_PKG}:id/edtStoreCode"),
    (
        AppiumBy.ANDROID_UIAUTOMATOR,
        'new UiSelector().className("android.widget.EditText").instance(0)',
    ),
)
_PASSWORD_FIELDS = (
    (AppiumBy.ID, f"{_PKG}:id/et_password"),
    (AppiumBy.ID, f"{_PKG}:id/edtPassword"),
    (
        AppiumBy.ANDROID_UIAUTOMATOR,
        'new UiSelector().className("android.widget.EditText").instance(1)',
    ),
)
_LOGIN_BUTTONS = (
    (AppiumBy.ID, f"{_PKG}:id/btn_login"),
    (AppiumBy.XPATH, "//android.widget.Button[@text='Login' or @text='Masuk']"),
    (
        AppiumBy.XPATH,
        "//*[self::android.widget.Button or self::android.widget.TextView][contains(@text,'Login') or contains(@text,'Masuk')]",
    ),
)
_DEVICE_CONFLICT_POPUP = (
    AppiumBy.XPATH,
    "//*[contains(@text,'device lain') or contains(@text,'perangkat lain') "
    "or contains(@text,'sudah login') or contains(@text,'Sudah Login')]",
)
_CONFIRM_BUTTONS = (
    (AppiumBy.ID, "android:id/button1"),
    (
        AppiumBy.XPATH,
        "//*[contains(@text,'Ya') or contains(@text,'YA') or contains(@text,'Yes') "
        "or contains(@text,'YES') or contains(@text,'OK') or contains(@text,'Ok') or contains(@text,'Oke')]",
    ),
)
_PERM_ALLOW_IDS = (
    (AppiumBy.ID, "com.android.permissioncontroller:id/permission_allow_button"),
    (AppiumBy.ID, "com.android.permissioncontroller:id/permission_allow_one_time_button"),
    (AppiumBy.ID, "com.android.permissioncontroller:id/permission_allow_foreground_only_button"),
    (AppiumBy.XPATH, "//*[contains(@text,'Allow') or contains(@text,'Izinkan')]"),
)


class LoginScreen:
    def __init__(self, driver: WebDriver) -> None:
        self.driver = driver
        self._t0 = time.monotonic()

    def _log(self, msg: str) -> None:
        print(f"[LoginScreen][+{int(time.monotonic() - self._t0)}s] {msg}")

    def _wait_app_settled(self) -> None:
        settle_sec = config_loader.get_float("app.settleSeconds", 45.0)
        deadline = time.monotonic() + settle_sec
        streak = 0
        while time.monotonic() < deadline:
            try:
                pkg = self.driver.current_package
            except Exception:  # noqa: BLE001
                pkg = None
            streak = streak + 1 if pkg == _PKG else 0
            if streak >= 3:
                self._log("Aplikasi mapan di depan, mulai membaca layar")
                return
            time.sleep(1.0)
        self._log(f"Aplikasi belum mapan setelah {int(settle_sec)}s, lanjut membaca layar")

    def _allow_permissions(self) -> None:
        runtime_permission.allow_if_present(self.driver)
        for loc in _PERM_ALLOW_IDS:
            btn = screen_actions.find_optional(self.driver, loc, 0.5)
            if btn is not None:
                screen_actions.tap_center(self.driver, btn)
                time.sleep(0.5)

    def _open_login_form_if_needed(self) -> None:
        if screen_actions.find_optional_any(self.driver, 1.5, _STORE_FIELDS) is not None:
            return
        tab = screen_actions.find_optional_any(self.driver, 6.0, _LOGIN_TAB_CANDIDATES)
        if tab is not None:
            self._log("Buka tab/tombol Login")
            screen_actions.tap_center(self.driver, tab)
            time.sleep(1.0)

    def _handle_device_conflict_or_info(self, timeout_sec: float = 10.0) -> None:
        deadline = time.monotonic() + ui_timeouts.scale(timeout_sec)
        while time.monotonic() < deadline:
            if screen_actions.find_optional(self.driver, _HOME_MARKER, 1.0) is not None:
                return
            conflict = screen_actions.find_optional(self.driver, _DEVICE_CONFLICT_POPUP, 0.8)
            if conflict is not None:
                self._log("Dialog device conflict terdeteksi - konfirmasi Ya/OK")
                btn = screen_actions.find_optional_any(self.driver, 3.0, _CONFIRM_BUTTONS)
                if btn is not None:
                    screen_actions.tap_center(self.driver, btn)
                    time.sleep(1.2)
                    continue
            ok_btn = screen_actions.find_optional_any(self.driver, 0.8, _CONFIRM_BUTTONS)
            if ok_btn is not None:
                screen_actions.tap_center(self.driver, ok_btn)
                time.sleep(0.8)
                continue
            time.sleep(ui_timeouts.poll(0.5))

    def login_with_keyboard(
        self,
        username: str,
        password: str,
        timeout_sec: Optional[float] = None,
    ) -> None:
        effective_timeout = timeout_sec or config_loader.get_float("login.timeoutSeconds", 60.0)
        deadline = time.monotonic() + effective_timeout
        self._log("Mulai alur login")
        self._wait_app_settled()

        while time.monotonic() < deadline:
            self._allow_permissions()
            if screen_actions.find_optional(self.driver, _HOME_MARKER, 1.0) is not None:
                self._log("Sudah berada di Home")
                return

            self._open_login_form_if_needed()
            store_el = screen_actions.find_optional_any(self.driver, 3.0, _STORE_FIELDS)
            pass_el = screen_actions.find_optional_any(self.driver, 2.0, _PASSWORD_FIELDS)
            if store_el is None or pass_el is None:
                try:
                    if self.driver.current_package != _PKG:
                        self.driver.activate_app(_PKG)
                except Exception as exc:  # noqa: BLE001
                    fallback_log.record("[LoginScreen]", "Gagal aktivasi ulang aplikasi", exc)
                time.sleep(ui_timeouts.poll(1.0))
                continue

            self._log(f"Isi Kode Toko: {username}")
            screen_actions.tap_center(self.driver, store_el)
            screen_actions.set_field_value(self.driver, store_el, username)
            screen_actions.hide_keyboard(self.driver)

            self._log("Isi Password")
            pass_el = screen_actions.find_optional_any(self.driver, 3.0, _PASSWORD_FIELDS) or pass_el
            screen_actions.tap_center(self.driver, pass_el)
            screen_actions.set_field_value(self.driver, pass_el, password)
            screen_actions.hide_keyboard(self.driver)

            btn_login = screen_actions.find_optional_any(self.driver, 5.0, _LOGIN_BUTTONS)
            if btn_login is None:
                raise RuntimeError("Tombol Login tidak ditemukan")
            self._log("Tap tombol Login")
            screen_actions.tap_center(self.driver, btn_login)
            time.sleep(1.5)

            self._handle_device_conflict_or_info(timeout_sec=15.0)
            if screen_actions.find_optional(self.driver, _HOME_MARKER, 8.0) is not None:
                self._log("Login berhasil - berada di Home")
                return

        raise TimeoutException(f"Login tidak mencapai Home setelah {int(effective_timeout)} detik")
