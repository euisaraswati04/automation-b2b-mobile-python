"""2. Home View Point & 3. Home View Koin tests."""

from __future__ import annotations

import pytest

from b2b_mobile.reporting import scenario_reporter
from b2b_mobile.screens.home_screen import HomeScreen
from b2b_mobile.utils import screenshot_util


@pytest.mark.daily
def test_home_points_then_coins_flow(appium_driver) -> None:
    home = HomeScreen(appium_driver)

    scenario_reporter.run_step("2. Home View Point", "1. Click Button Point", home.open_points_by_amount_or_icon)
    scenario_reporter.run_step("2. Home View Point", "2. Click Button Details", home.open_points_details)
    scenario_reporter.run_step("2. Home View Point", "3. Click Button Close", home.back_from_points_details)
    scenario_reporter.run_step("3. Home View Koin", "1. Click Button Koin", home.open_coins_by_amount_or_icon)
    scenario_reporter.run_step("3. Home View Koin", "2. Click Button Close", home.back_to_home_from_coins)

    assert home.is_at_home(), "Harus kembali berada di Home setelah HomeTest."
    screenshot_util.capture(appium_driver, "home.png")
