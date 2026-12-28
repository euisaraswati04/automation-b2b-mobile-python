"""Unit tests for the 29-scenario catalog and filter parser."""

from __future__ import annotations

import pytest

from b2b_mobile.services.transaction_scenario import ALL_SCENARIOS, Category, filter_scenarios


@pytest.mark.unit
def test_all_29_scenarios_present() -> None:
    assert len(ALL_SCENARIOS) == 29
    orders = filter_scenarios("all", (Category.ORDER_CBD, Category.ORDER_TOP))
    ar = filter_scenarios("all", (Category.BAYAR_FAKTUR,))
    assert len(orders) == 10
    assert len(ar) == 19
    assert orders[0].format_report_name().startswith("ORD01 - ")
    assert ar[0].format_report_name().startswith("ARE01 - ")


@pytest.mark.unit
def test_filter_by_range_and_code() -> None:
    filtered = filter_scenarios("1-3,ORD10,ARE04", (Category.ORDER_CBD, Category.ORDER_TOP, Category.BAYAR_FAKTUR))
    codes = [s.report_code for s in filtered]
    assert codes == ["ORD01", "ORD02", "ORD03", "ORD10", "ARE04"]


@pytest.mark.unit
def test_auto_paid_scenarios_flagged() -> None:
    auto_paid = [s.number for s in ALL_SCENARIOS if s.is_auto_paid]
    assert auto_paid == [14, 15, 18, 19]
