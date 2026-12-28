"""Unit tests for screen text/amount helpers (no Appium session required)."""

from __future__ import annotations

import pytest

from b2b_mobile.screens import screen_actions


@pytest.mark.unit
@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Rp 1.250.000", 1250000),
        ("Rp0", 0),
        ("- Rp 15.500", 15500),
        ("", 0),
        (None, 0),
    ],
)
def test_parse_rupiah_amount(raw, expected: int) -> None:
    assert screen_actions.parse_rupiah_amount(raw) == expected


@pytest.mark.unit
def test_xpath_literal_handles_quotes() -> None:
    assert screen_actions.xpath_literal("Permata") == "'Permata'"
    assert screen_actions.xpath_literal("A'B") == "concat('A', \"'\", 'B')"
