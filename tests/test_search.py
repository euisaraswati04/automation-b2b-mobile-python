"""4. Search Product test."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

import pytest

from b2b_mobile.base import config_loader
from b2b_mobile.reporting import scenario_reporter
from b2b_mobile.screens.home_screen import HomeScreen
from b2b_mobile.screens.search_screen import SearchScreen
from b2b_mobile.utils import screenshot_util

DEFAULT_SEARCH_PRODUCTS = "KYKA-0019Z:1,KYKA-2620Z:1"


@dataclass(frozen=True)
class _SearchData:
    sku: str
    increment_times: int


def _load_search_data() -> List[_SearchData]:
    raw = config_loader.get_optional("search.products", DEFAULT_SEARCH_PRODUCTS)
    result: List[_SearchData] = []
    for entry in raw.split(","):
        cleaned = entry.strip()
        if not cleaned:
            continue
        parts = cleaned.split(":")
        sku = parts[0].strip()
        try:
            inc = max(1, int(parts[1].strip())) if len(parts) > 1 else 1
        except ValueError:
            inc = 1
        result.append(_SearchData(sku=sku, increment_times=inc))
    return result


@pytest.mark.daily
def test_search_and_add_products_flow(appium_driver) -> None:
    search = SearchScreen(appium_driver)
    home = HomeScreen(appium_driver)
    scenarios = _load_search_data()
    if not scenarios:
        raise RuntimeError("search.products tidak boleh kosong")

    scenario_reporter.run_step("4. Search Product", "Open Search Screen", home.open_search_from_home)
    scenario_reporter.run_step("4. Search Product", "Fokus Field Pencarian", search.focus_search_field)

    for idx, data in enumerate(scenarios):
        step_num = 1
        scenario_reporter.run_step(
            "4. Search Product",
            f"{step_num}. Input Search: {data.sku}",
            lambda sku=data.sku: search.type_sku(sku),
        )
        step_num += 1
        scenario_reporter.run_step(
            "4. Search Product",
            f"{step_num}. Click Button Search",
            search.submit_search,
        )
        step_num += 1
        scenario_reporter.run_step(
            "4. Search Product",
            f"{step_num}. Scroll Element",
            search.scroll_results_slightly,
        )
        step_num += 1
        scenario_reporter.run_step(
            "4. Search Product",
            f"{step_num}. Click Button Add To Cart for SKU: {data.sku}",
            lambda inc=data.increment_times: (search.increase_quantity(inc), search.tap_tambah_ke_troli()),
        )
        step_num += 1
        scenario_reporter.run_step(
            "4. Search Product",
            f"{step_num}. Click OK In Modal After Add To Cart",
            search.confirm_add_to_cart_if_shown,
        )
        step_num += 1
        if idx < len(scenarios) - 1:
            scenario_reporter.run_step(
                "4. Search Product",
                f"{step_num}. Fokus Field Pencarian (Next SKU)",
                search.focus_search_field,
            )

    search.back_to_home()
    assert home.is_at_home(), "Harus kembali berada di Home setelah SearchTest."
    screenshot_util.capture(appium_driver, "search.png")
