"""Catalog of 29 transaction scenarios: Order CBD/TOP (ORD01-ORD10) & AR ePayment (ARE01-ARE19)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import List, Optional, Sequence, Set


class Category(str, Enum):
    ORDER_CBD = "ORDER_CBD"
    ORDER_TOP = "ORDER_TOP"
    BAYAR_FAKTUR = "BAYAR_FAKTUR"


class AmountMode(str, Enum):
    NONE = "NONE"
    PARTIAL = "PARTIAL"
    FULL = "FULL"


@dataclass(frozen=True)
class ScenarioSpec:
    number: int
    report_code: str
    report_title: str
    category: Category
    use_voucher: bool
    point_mode: AmountMode
    credit_note_mode: AmountMode
    use_service_fee: bool
    invoice_count: int

    @property
    def is_use_point(self) -> bool:
        return self.point_mode != AmountMode.NONE

    @property
    def is_use_credit_note(self) -> bool:
        return self.credit_note_mode != AmountMode.NONE

    @property
    def is_order(self) -> bool:
        return self.category in {Category.ORDER_CBD, Category.ORDER_TOP}

    @property
    def is_cbd(self) -> bool:
        return self.category == Category.ORDER_CBD

    @property
    def is_auto_paid(self) -> bool:
        return self.point_mode == AmountMode.FULL or self.credit_note_mode == AmountMode.FULL

    def format_report_name(self) -> str:
        return f"{self.report_code} - {self.report_title}"

    def screenshot_name(self) -> str:
        return f"skema_{self.number:02d}.png"


ALL_SCENARIOS: List[ScenarioSpec] = [
    ScenarioSpec(1, "ORD01", "Order CBD Tanpa Voucher, Point, Service Fee", Category.ORDER_CBD, False, AmountMode.NONE, AmountMode.NONE, False, 0),
    ScenarioSpec(2, "ORD02", "Order CBD With Voucher", Category.ORDER_CBD, True, AmountMode.NONE, AmountMode.NONE, False, 0),
    ScenarioSpec(3, "ORD03", "Order CBD With Point", Category.ORDER_CBD, False, AmountMode.PARTIAL, AmountMode.NONE, False, 0),
    ScenarioSpec(4, "ORD04", "Order CBD With Service Fee", Category.ORDER_CBD, False, AmountMode.NONE, AmountMode.NONE, True, 0),
    ScenarioSpec(5, "ORD05", "Order CBD With Voucher and Point", Category.ORDER_CBD, True, AmountMode.PARTIAL, AmountMode.NONE, False, 0),
    ScenarioSpec(6, "ORD06", "Order CBD With Voucher and Service Fee", Category.ORDER_CBD, True, AmountMode.NONE, AmountMode.NONE, True, 0),
    ScenarioSpec(7, "ORD07", "Order CBD With Point and Service Fee", Category.ORDER_CBD, False, AmountMode.PARTIAL, AmountMode.NONE, True, 0),
    ScenarioSpec(8, "ORD08", "Order CBD With Voucher, Point and Service Fee", Category.ORDER_CBD, True, AmountMode.PARTIAL, AmountMode.NONE, True, 0),
    ScenarioSpec(9, "ORD09", "Order TOP Tanpa Voucher", Category.ORDER_TOP, False, AmountMode.NONE, AmountMode.NONE, False, 0),
    ScenarioSpec(10, "ORD10", "Order TOP With Voucher", Category.ORDER_TOP, True, AmountMode.NONE, AmountMode.NONE, False, 0),
    ScenarioSpec(11, "ARE01", "AR ePayment Tanpa Point, CN, Service Fee", Category.BAYAR_FAKTUR, False, AmountMode.NONE, AmountMode.NONE, False, 1),
    ScenarioSpec(12, "ARE02", "AR ePayment With Partial Point (1 Invoice)", Category.BAYAR_FAKTUR, False, AmountMode.PARTIAL, AmountMode.NONE, False, 1),
    ScenarioSpec(13, "ARE03", "AR ePayment With Partial Point (Banyak Invoice)", Category.BAYAR_FAKTUR, False, AmountMode.PARTIAL, AmountMode.NONE, False, 2),
    ScenarioSpec(14, "ARE04", "AR ePayment With Full Point (1 Invoice)", Category.BAYAR_FAKTUR, False, AmountMode.FULL, AmountMode.NONE, False, 1),
    ScenarioSpec(15, "ARE05", "AR ePayment With Full Point (Banyak Invoice)", Category.BAYAR_FAKTUR, False, AmountMode.FULL, AmountMode.NONE, False, 2),
    ScenarioSpec(16, "ARE06", "AR ePayment With Partial CN (1 Invoice)", Category.BAYAR_FAKTUR, False, AmountMode.NONE, AmountMode.PARTIAL, False, 1),
    ScenarioSpec(17, "ARE07", "AR ePayment With Partial CN (Banyak Invoice)", Category.BAYAR_FAKTUR, False, AmountMode.NONE, AmountMode.PARTIAL, False, 2),
    ScenarioSpec(18, "ARE08", "AR ePayment With Full CN (1 Invoice)", Category.BAYAR_FAKTUR, False, AmountMode.NONE, AmountMode.FULL, False, 1),
    ScenarioSpec(19, "ARE09", "AR ePayment With Full CN (Banyak Invoice)", Category.BAYAR_FAKTUR, False, AmountMode.NONE, AmountMode.FULL, False, 2),
    ScenarioSpec(20, "ARE10", "AR ePayment With Service Fee (1 Invoice)", Category.BAYAR_FAKTUR, False, AmountMode.NONE, AmountMode.NONE, True, 1),
    ScenarioSpec(21, "ARE11", "AR ePayment With Service Fee (Banyak Invoice)", Category.BAYAR_FAKTUR, False, AmountMode.NONE, AmountMode.NONE, True, 2),
    ScenarioSpec(22, "ARE12", "AR ePayment With Point and CN (1 Invoice)", Category.BAYAR_FAKTUR, False, AmountMode.PARTIAL, AmountMode.PARTIAL, False, 1),
    ScenarioSpec(23, "ARE13", "AR ePayment With Point and CN (Banyak Invoice)", Category.BAYAR_FAKTUR, False, AmountMode.PARTIAL, AmountMode.PARTIAL, False, 2),
    ScenarioSpec(24, "ARE14", "AR ePayment With Point and Service Fee (1 Invoice)", Category.BAYAR_FAKTUR, False, AmountMode.PARTIAL, AmountMode.NONE, True, 1),
    ScenarioSpec(25, "ARE15", "AR ePayment With Point and Service Fee (Banyak Invoice)", Category.BAYAR_FAKTUR, False, AmountMode.PARTIAL, AmountMode.NONE, True, 2),
    ScenarioSpec(26, "ARE16", "AR ePayment With CN and Service Fee (1 Invoice)", Category.BAYAR_FAKTUR, False, AmountMode.NONE, AmountMode.PARTIAL, True, 1),
    ScenarioSpec(27, "ARE17", "AR ePayment With CN and Service Fee (Banyak Invoice)", Category.BAYAR_FAKTUR, False, AmountMode.NONE, AmountMode.PARTIAL, True, 2),
    ScenarioSpec(28, "ARE18", "AR ePayment With Point, CN and Service Fee (1 Invoice)", Category.BAYAR_FAKTUR, False, AmountMode.PARTIAL, AmountMode.PARTIAL, True, 1),
    ScenarioSpec(29, "ARE19", "AR ePayment With Point, CN and Service Fee (Banyak Invoice)", Category.BAYAR_FAKTUR, False, AmountMode.PARTIAL, AmountMode.PARTIAL, True, 2),
]


def filter_scenarios(filter_spec: Optional[str], categories: Sequence[Category]) -> List[ScenarioSpec]:
    """Filter scenarios by category and expression like ``all``, ``1-8,11``, ``ORD03,ARE02``."""
    allowed_categories = set(categories)
    allowed_numbers = _parse_filter_numbers(filter_spec)
    return [
        scenario
        for scenario in ALL_SCENARIOS
        if scenario.category in allowed_categories
        and (allowed_numbers is None or scenario.number in allowed_numbers)
    ]


def _parse_filter_numbers(filter_spec: Optional[str]) -> Optional[Set[int]]:
    if not filter_spec or not filter_spec.strip() or filter_spec.strip().lower() == "all":
        return None
    numbers: Set[int] = set()
    for raw_token in filter_spec.split(","):
        token = raw_token.strip()
        if not token:
            continue
        if "-" in token:
            start_str, end_str = token.split("-", 1)
            start, end = int(start_str.strip()), int(end_str.strip())
            if start > end:
                raise ValueError(f"Rentang skenario tidak valid: {token}")
            numbers.update(range(start, end + 1))
        else:
            by_code = next(
                (s.number for s in ALL_SCENARIOS if s.report_code.lower() == token.lower()),
                None,
            )
            numbers.add(by_code if by_code is not None else int(token))
    return numbers
