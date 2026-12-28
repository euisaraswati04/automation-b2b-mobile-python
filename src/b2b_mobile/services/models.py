"""Shared data models for Cart, Order, and AR ePayment services."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Optional


@dataclass(frozen=True)
class SkuDetail:
    sku: str
    mg2: Optional[str] = None
    mg4: Optional[str] = None


@dataclass(frozen=True)
class VoucherInfo:
    voucher_id: str
    voucher_code: str
    end_date: Optional[datetime] = None
    voucher_min_qty: int = 0


@dataclass(frozen=True)
class VoucherRule:
    voucher_id: str
    code: str
    item: str
    level: int = 0
    min_qty: int = 0


@dataclass(frozen=True)
class CartSkuRow:
    sku: str
    quantity: int


@dataclass(frozen=True)
class CartPlan:
    voucher_code: Optional[str]
    rows: List[CartSkuRow] = field(default_factory=list)
    requirement_description: Optional[str] = None


@dataclass(frozen=True)
class UploadPayload:
    file_path: Path
    rows: List[CartSkuRow]
    voucher_code: Optional[str] = None
    requirement_description: Optional[str] = None


@dataclass(frozen=True)
class TopCandidate:
    top_id: str
    description: str


@dataclass(frozen=True)
class OrderPointBalances:
    point_general: int = 0
    point_shopping: int = 0
    point_are_payment: int = 0

    @property
    def total_order_eligible(self) -> int:
        return max(0, self.point_general) + max(0, self.point_shopping)

    @property
    def total_ar_eligible(self) -> int:
        return max(0, self.point_are_payment) + max(0, self.point_general)


@dataclass(frozen=True)
class PaymentChannelCandidate:
    code: str
    name: str
    fee_percentage: float
    max_limit_amount: int


@dataclass(frozen=True)
class InvoiceCandidate:
    invoice_id: int
    invoice_code: str
    amount: int


@dataclass(frozen=True)
class CreditNoteCandidate:
    credit_note_id: int
    credit_note_code: str
    amount_remaining: int


@dataclass(frozen=True)
class InvoicePaymentPlan:
    eligible: bool
    skip_reason: Optional[str]
    invoices: List[InvoiceCandidate] = field(default_factory=list)
    credit_notes: List[CreditNoteCandidate] = field(default_factory=list)
    payment_channel: Optional[PaymentChannelCandidate] = None
    invoice_total: int = 0
    estimated_remaining: int = 0

    @classmethod
    def ineligible(cls, reason: str) -> "InvoicePaymentPlan":
        return cls(eligible=False, skip_reason=reason)
