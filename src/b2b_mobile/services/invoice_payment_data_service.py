"""Read-only SQL Server planner for AR ePayment / Bayar Faktur scenarios (ARE01-ARE19)."""

from __future__ import annotations

from typing import List, Optional, Tuple

from b2b_mobile.services.cart_data_service import CartDataService
from b2b_mobile.services.models import (
    CreditNoteCandidate,
    InvoiceCandidate,
    InvoicePaymentPlan,
    OrderPointBalances,
)
from b2b_mobile.services.transaction_scenario import AmountMode, ScenarioSpec


class InvoicePaymentDataService:
    def __init__(self, cart_data_service: Optional[CartDataService] = None) -> None:
        self.cart_data_service = cart_data_service or CartDataService()

    def plan_scenario(self, customer_id: str, scenario: ScenarioSpec) -> InvoicePaymentPlan:
        required_count = max(1, scenario.invoice_count)
        open_invoices = self.fetch_open_invoices(customer_id)
        if len(open_invoices) < required_count:
            return InvoicePaymentPlan.ineligible(
                f"Faktur terbuka (Status=1) kurang dari {required_count} "
                f"untuk customer {customer_id} (tersedia {len(open_invoices)})"
            )

        active_cns = self.fetch_active_credit_notes(customer_id) if scenario.is_use_credit_note else []
        if scenario.is_use_credit_note and not active_cns:
            return InvoicePaymentPlan.ineligible(
                f"Tidak ada Credit Note aktif (Status=1, IsBlock=0) untuk {customer_id}"
            )

        balances = (
            self.cart_data_service.find_order_point_balances(customer_id)
            if scenario.is_use_point
            else OrderPointBalances()
        )
        available_point = balances.total_ar_eligible
        if scenario.is_use_point and available_point <= 0:
            return InvoicePaymentPlan.ineligible(
                f"Saldo Point AR/General kosong untuk customer {customer_id}"
            )

        if scenario.point_mode == AmountMode.FULL:
            max_pct = self.cart_data_service.find_master_path_value("ARePayment.Point.MaximumUsePercentage")
            if max_pct:
                try:
                    if float(max_pct) < 100.0:
                        return InvoicePaymentPlan.ineligible(
                            f"MasterPath ARePayment.Point.MaximumUsePercentage={max_pct} (< 100)"
                        )
                except ValueError:
                    pass

        selection = self._select_invoices_and_cns(
            open_invoices, active_cns, available_point, required_count, scenario
        )
        if selection is None:
            return InvoicePaymentPlan.ineligible(
                f"Kombinasi nominal faktur, CN, dan Point di DB tidak mencukupi untuk "
                f"{scenario.format_report_name()}"
            )

        invoices, cns, invoice_total, remaining = selection
        channel = self.cart_data_service.find_payment_channel(
            is_order_cbd=False,
            require_fee=scenario.use_service_fee,
            estimated_amount=max(0, remaining),
        )
        if not channel.name:
            return InvoicePaymentPlan.ineligible(
                "Payment channel untuk "
                + ("Service Fee (OVO)" if scenario.use_service_fee else "Tanpa Fee (Permata)")
                + " tidak ditemukan pada Web_PaymentChannel"
            )

        return InvoicePaymentPlan(
            eligible=True,
            skip_reason=None,
            invoices=invoices,
            credit_notes=cns,
            payment_channel=channel,
            invoice_total=invoice_total,
            estimated_remaining=max(0, remaining),
        )

    def _select_invoices_and_cns(
        self,
        open_invoices: List[InvoiceCandidate],
        all_cns: List[CreditNoteCandidate],
        available_point: int,
        required_count: int,
        scenario: ScenarioSpec,
    ) -> Optional[Tuple[List[InvoiceCandidate], List[CreditNoteCandidate], int, int]]:
        if required_count == 1:
            for inv in open_invoices:
                res = self._evaluate_group([inv], all_cns, available_point, scenario)
                if res is not None:
                    return res
            return None

        for i in range(len(open_invoices)):
            for j in range(i + 1, len(open_invoices)):
                res = self._evaluate_group(
                    [open_invoices[i], open_invoices[j]], all_cns, available_point, scenario
                )
                if res is not None:
                    return res
        return None

    def _evaluate_group(
        self,
        invoices: List[InvoiceCandidate],
        all_cns: List[CreditNoteCandidate],
        available_point: int,
        scenario: ScenarioSpec,
    ) -> Optional[Tuple[List[InvoiceCandidate], List[CreditNoteCandidate], int, int]]:
        invoice_total = sum(inv.amount for inv in invoices)
        if invoice_total <= 0:
            return None

        chosen_cns: List[CreditNoteCandidate] = []
        cn_total = 0
        if scenario.is_use_credit_note:
            if scenario.credit_note_mode == AmountMode.FULL:
                for cn in all_cns:
                    chosen_cns.append(cn)
                    cn_total += cn.amount_remaining
                    if cn_total >= invoice_total:
                        break
                if cn_total < invoice_total:
                    return None
            else:
                for cn in all_cns:
                    if cn.amount_remaining < invoice_total:
                        chosen_cns.append(cn)
                        cn_total = cn.amount_remaining
                        break
                if not chosen_cns:
                    return None

        after_cn = max(0, invoice_total - cn_total)
        if scenario.point_mode == AmountMode.FULL:
            return (invoices, chosen_cns, invoice_total, 0) if available_point >= after_cn else None

        point_used = 0
        if scenario.point_mode == AmountMode.PARTIAL:
            if after_cn <= 0 or available_point >= after_cn:
                return None
            point_used = min(available_point, after_cn)

        remaining = max(0, after_cn - point_used)
        if scenario.use_service_fee and remaining <= 0:
            return None
        return invoices, chosen_cns, invoice_total, remaining

    def fetch_open_invoices(self, customer_id: str) -> List[InvoiceCandidate]:
        sql = (
            "SELECT InvoiceID, InvoiceCode, CAST(ISNULL(InvoiceAmount, 0) AS BIGINT) AS InvoiceAmount "
            "FROM AR_Invoice WITH (NOLOCK) "
            "WHERE CustomerID = ? AND Status = 1 AND ISNULL(InvoiceAmount, 0) > 0 "
            "ORDER BY InvoiceAmount ASC, InvoiceID ASC;"
        )
        rows: List[InvoiceCandidate] = []
        with self.cart_data_service.open_connection() as conn:
            cur = conn.cursor()
            cur.execute(sql, customer_id)
            for inv_id, inv_code, amount in cur.fetchall():
                rows.append(
                    InvoiceCandidate(int(inv_id), str(inv_code or "").strip(), int(amount or 0))
                )
        return rows

    def fetch_active_credit_notes(self, customer_id: str) -> List[CreditNoteCandidate]:
        sql = (
            "SELECT CreditNoteID, CreditNoteCode, "
            "CAST(ISNULL(CreditNoteAmountRemaining, 0) AS BIGINT) AS CreditNoteAmountRemaining "
            "FROM AR_CreditNote WITH (NOLOCK) "
            "WHERE CustomerID = ? AND Status = 1 AND ISNULL(IsBlock, 0) = 0 "
            "AND ISNULL(CreditNoteAmountRemaining, 0) > 0 "
            "ORDER BY CreditNoteAmountRemaining ASC, CreditNoteID ASC;"
        )
        rows: List[CreditNoteCandidate] = []
        with self.cart_data_service.open_connection() as conn:
            cur = conn.cursor()
            cur.execute(sql, customer_id)
            for cn_id, cn_code, remaining in cur.fetchall():
                rows.append(
                    CreditNoteCandidate(int(cn_id), str(cn_code or "").strip(), int(remaining or 0))
                )
        return rows
