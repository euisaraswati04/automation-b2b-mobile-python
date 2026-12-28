"""SQL Server data service for Cart, Voucher, Order TOP, Point V2, and Payment Channels."""

from __future__ import annotations

from typing import Dict, List, Optional

from b2b_mobile.base import config_loader
from b2b_mobile.services.models import (
    CartPlan,
    CartSkuRow,
    OrderPointBalances,
    PaymentChannelCandidate,
    SkuDetail,
    TopCandidate,
    VoucherInfo,
    VoucherRule,
)


def _trim(value: Optional[str]) -> Optional[str]:
    return value.strip() if isinstance(value, str) else value


class CartDataService:
    def __init__(self) -> None:
        server = config_loader.get_optional("db.server", "127.0.0.1")
        port = config_loader.get_int("db.port", 1433)
        database = config_loader.get_optional("db.database", "AOPPORTAL")
        user = config_loader.get("db.user")
        password = config_loader.get("db.password")
        self.sales_office_code = config_loader.get_optional("db.salesOfficeCode", "S002")
        self.default_sku_count = max(1, config_loader.get_int("db.uploadSkuCount", 3))
        self.default_qty = max(1, config_loader.get_int("cart.upload.defaultQty", 2))
        self.conn_str = config_loader.build_odbc_connection_string(
            server, port, database, user, password
        )

    def open_connection(self):
        import pyodbc

        return pyodbc.connect(self.conn_str, timeout=15)

    def plan_voucher_and_cart(self, customer_id: str) -> Optional[CartPlan]:
        base_skus = self.fetch_random_sku_details(max(self.default_sku_count * 2, 4))
        vouchers = self.fetch_customer_vouchers(customer_id)
        if not vouchers:
            return None
        rules_by_voucher = self.fetch_voucher_details(vouchers)
        vouchers.sort(key=lambda v: (v.end_date is None, v.end_date))
        for voucher in vouchers:
            plan = self._build_plan_for_voucher(
                voucher,
                rules_by_voucher.get(voucher.voucher_id, []),
                base_skus,
            )
            if plan is not None:
                return plan
        return None

    def fetch_fallback_sku_rows(self) -> List[CartSkuRow]:
        return [CartSkuRow(detail.sku, 1) for detail in self.fetch_random_sku_details(self.default_sku_count)]

    def _build_plan_for_voucher(
        self,
        voucher: VoucherInfo,
        rules: List[VoucherRule],
        base_skus: List[SkuDetail],
    ) -> Optional[CartPlan]:
        voucher_min = max(0, voucher.voucher_min_qty)
        sku_rules = [r for r in rules if r.code.upper() == "SKU"]
        mg2_rules = [r for r in rules if r.code.upper() == "MG" and r.level == 2]
        mg4_rules = [r for r in rules if r.code.upper() == "MG" and r.level == 4]
        so_rules = [r for r in rules if r.code.upper() == "SO"]

        if sku_rules:
            rule = sku_rules[0]
            sku = next((s.sku for s in base_skus if s.sku.lower() == rule.item.lower()), rule.item)
            if sku:
                return CartPlan(
                    voucher.voucher_code,
                    [CartSkuRow(sku, self._qty_for(voucher_min, rule.min_qty))],
                    f"SKU {sku} minQty={max(voucher_min, rule.min_qty)}",
                )

        if mg2_rules:
            rule = mg2_rules[0]
            sku = next(
                (s.sku for s in base_skus if (s.mg2 or "").lower() == rule.item.lower()),
                None,
            ) or self._fetch_one_sku_for_mg("MG2", rule.item) or self._fetch_one_sku_for_mg_any(rule.item)
            if sku:
                return CartPlan(
                    voucher.voucher_code,
                    [CartSkuRow(sku, self._qty_for(voucher_min, rule.min_qty))],
                    f"MG2 {rule.item} minQty={max(voucher_min, rule.min_qty)}",
                )

        if mg4_rules:
            rule = mg4_rules[0]
            sku = next(
                (s.sku for s in base_skus if (s.mg4 or "").lower() == rule.item.lower()),
                None,
            ) or self._fetch_one_sku_for_mg("MG4", rule.item) or self._fetch_one_sku_for_mg_any(rule.item)
            if sku:
                return CartPlan(
                    voucher.voucher_code,
                    [CartSkuRow(sku, self._qty_for(voucher_min, rule.min_qty))],
                    f"MG4 {rule.item} minQty={max(voucher_min, rule.min_qty)}",
                )

        if so_rules:
            rule = so_rules[0]
            sku = base_skus[0].sku if base_skus else self._fetch_one_sku_for_so()
            if sku:
                return CartPlan(
                    voucher.voucher_code,
                    [CartSkuRow(sku, self._qty_for(voucher_min, rule.min_qty))],
                    f"SO {self.sales_office_code} minQty={max(voucher_min, rule.min_qty)}",
                )

        if not rules:
            sku = base_skus[0].sku if base_skus else self._fetch_one_sku_for_so()
            if sku:
                return CartPlan(
                    voucher.voucher_code,
                    [CartSkuRow(sku, self._qty_for(voucher_min, 0))],
                    f"UNIV minQty={voucher_min}",
                )
        return None

    def _qty_for(self, voucher_min_qty: int, rule_min_qty: int) -> int:
        return max(self.default_qty, voucher_min_qty, rule_min_qty, 1)

    def fetch_random_sku_details(self, count: int) -> List[SkuDetail]:
        sql = (
            "SELECT TOP (?) s.SKUCode, p.level2_code, p.level4_code "
            "FROM Inv_Stock s WITH (NOLOCK) "
            "JOIN Product p WITH (NOLOCK) ON s.SKUCode = p.sku_id "
            "WHERE s.SalesOfficeCode = ? AND ISNULL(s.stock, 0) <> 0 "
            "ORDER BY NEWID();"
        )
        rows: List[SkuDetail] = []
        with self.open_connection() as conn:
            cur = conn.cursor()
            cur.execute(sql, max(1, count), self.sales_office_code)
            for sku_code, mg2, mg4 in cur.fetchall():
                sku = _trim(sku_code)
                if sku:
                    rows.append(SkuDetail(sku=sku, mg2=_trim(mg2), mg4=_trim(mg4)))
        return rows

    def fetch_customer_vouchers(self, customer_id: str) -> List[VoucherInfo]:
        sql = """
SELECT
    v.VoucherID,
    v.VoucherCode,
    v.EndDate,
    ISNULL(v.MinimumQuantity, 0) AS VoucherMinQty
FROM Web_Voucher v WITH (NOLOCK)
WHERE
    GETDATE() BETWEEN v.StartDate AND v.EndDate
    AND (
        EXISTS (
            SELECT 1 FROM Web_VoucherDetails d WITH (NOLOCK)
            JOIN Customer c WITH (NOLOCK) ON c.s_office_d = d.GroupItemCode
            WHERE d.GroupCode = 'SO' AND d.VoucherID = v.VoucherID
              AND c.Customer_ID = ? AND ISNULL(v.IsMission, 0) = 0
        )
     OR EXISTS (
            SELECT 1 FROM Web_VoucherDetails d WITH (NOLOCK)
            JOIN Web_CustomerGroupDetails cg WITH (NOLOCK)
              ON cg.CustomerGroupID = d.GroupItemID
            WHERE d.GroupCode = 'CG' AND d.VoucherID = v.VoucherID
              AND cg.CustomerID = ? AND ISNULL(v.IsMission, 0) = 0
        )
     OR EXISTS (
            SELECT 1 FROM Web_VoucherDetails d WITH (NOLOCK)
            WHERE d.GroupCode = 'C' AND d.VoucherID = v.VoucherID
              AND d.GroupItemCode = ? AND ISNULL(v.IsMission, 0) = 1
        )
     OR NOT EXISTS (
            SELECT 1 FROM Web_VoucherDetails d WITH (NOLOCK)
            JOIN Customer c WITH (NOLOCK) ON c.s_office_d = d.GroupItemCode
            WHERE d.GroupCode = 'SO' AND d.VoucherID = v.VoucherID
            UNION
            SELECT 1 FROM Web_VoucherDetails d WITH (NOLOCK)
            JOIN Web_CustomerGroupDetails cg WITH (NOLOCK)
              ON cg.CustomerGroupID = d.GroupItemID
            WHERE d.GroupCode = 'CG' AND d.VoucherID = v.VoucherID
            UNION
            SELECT 1 FROM Web_Voucher v2 WITH (NOLOCK)
            WHERE v2.VoucherID = v.VoucherID AND ISNULL(v2.IsMission, 0) = 1
        )
    )
    AND (
        ISNULL(v.IsDeviceVerified, 0) = 0
        OR (
            ISNULL(v.IsDeviceVerified, 0) = 1
            AND EXISTS (SELECT 1 FROM Web_UserDevice WITH (NOLOCK) WHERE UserID = ?)
        )
    )
ORDER BY v.EndDate ASC;
"""
        cid = _trim(customer_id) or ""
        result: List[VoucherInfo] = []
        with self.open_connection() as conn:
            cur = conn.cursor()
            cur.execute(sql, cid, cid, cid, cid)
            for vid, vcode, end_date, min_qty in cur.fetchall():
                result.append(
                    VoucherInfo(
                        voucher_id=str(_trim(str(vid)) or ""),
                        voucher_code=str(_trim(vcode) or ""),
                        end_date=end_date,
                        voucher_min_qty=int(min_qty or 0),
                    )
                )
        return result

    def fetch_voucher_details(self, vouchers: List[VoucherInfo]) -> Dict[str, List[VoucherRule]]:
        ids = [v.voucher_id for v in vouchers if v.voucher_id]
        if not ids:
            return {}
        placeholders = ",".join("?" for _ in ids)
        sql = (
            "SELECT VoucherID, GroupCode, GroupItemCode, ISNULL(Level, 0) AS Level, "
            "ISNULL(MinimumQuantity, 0) AS MinimumQuantity "
            f"FROM Web_VoucherDetails WITH (NOLOCK) WHERE VoucherID IN ({placeholders})"
        )
        mapping: Dict[str, List[VoucherRule]] = {}
        with self.open_connection() as conn:
            cur = conn.cursor()
            cur.execute(sql, *ids)
            for vid, gcode, gitem, level, min_qty in cur.fetchall():
                vid_s = str(_trim(str(vid)) or "")
                rule = VoucherRule(
                    voucher_id=vid_s,
                    code=str(_trim(gcode) or ""),
                    item=str(_trim(gitem) or ""),
                    level=int(level or 0),
                    min_qty=int(min_qty or 0),
                )
                mapping.setdefault(vid_s, []).append(rule)
        return mapping

    def _fetch_one_sku_for_mg(self, mg_type: str, mg_code: str) -> Optional[str]:
        if not mg_code:
            return None
        field = "p.level2_code" if mg_type.upper() == "MG2" else "p.level4_code"
        sql = (
            f"SELECT TOP 1 s.SKUCode FROM Inv_Stock s WITH (NOLOCK) "
            f"JOIN Product p WITH (NOLOCK) ON s.SKUCode = p.sku_id "
            f"WHERE s.SalesOfficeCode = ? AND ISNULL(s.stock, 0) <> 0 AND {field} = ? "
            "ORDER BY NEWID();"
        )
        return self._fetch_single_sku(sql, self.sales_office_code, mg_code)

    def _fetch_one_sku_for_mg_any(self, mg_code: str) -> Optional[str]:
        if not mg_code:
            return None
        sql = (
            "SELECT TOP 1 s.SKUCode FROM Inv_Stock s WITH (NOLOCK) "
            "JOIN Product p WITH (NOLOCK) ON s.SKUCode = p.sku_id "
            "WHERE s.SalesOfficeCode = ? AND ISNULL(s.stock, 0) <> 0 "
            "AND (p.level2_code = ? OR p.level4_code = ?) ORDER BY NEWID();"
        )
        return self._fetch_single_sku(sql, self.sales_office_code, mg_code, mg_code)

    def _fetch_one_sku_for_so(self) -> Optional[str]:
        sql = (
            "SELECT TOP 1 s.SKUCode FROM Inv_Stock s WITH (NOLOCK) "
            "WHERE s.SalesOfficeCode = ? AND ISNULL(s.stock, 0) <> 0 ORDER BY NEWID();"
        )
        return self._fetch_single_sku(sql, self.sales_office_code)

    def _fetch_single_sku(self, sql: str, *params) -> Optional[str]:
        try:
            with self.open_connection() as conn:
                cur = conn.cursor()
                cur.execute(sql, *params)
                row = cur.fetchone()
                return _trim(row[0]) if row else None
        except Exception as exc:  # noqa: BLE001
            print(f"[CartDataService] ERROR fetch_single_sku -> {exc}")
            return None

    def unsuspend_customer(self, customer_id: str) -> int:
        sql = "UPDATE [User] SET SuspendDate = NULL WHERE UserID = ?;"
        with self.open_connection() as conn:
            cur = conn.cursor()
            cur.execute(sql, customer_id)
            rowcount = cur.rowcount
            conn.commit()
            return rowcount

    def find_master_path_value(self, param: str) -> Optional[str]:
        sql = "SELECT TOP 1 [Value] FROM MasterPath WITH (NOLOCK) WHERE Param = ?;"
        try:
            with self.open_connection() as conn:
                cur = conn.cursor()
                cur.execute(sql, param)
                row = cur.fetchone()
                return _trim(str(row[0])) if row and row[0] is not None else None
        except Exception as exc:  # noqa: BLE001
            print(f"[CartDataService] ERROR find_master_path_value({param}) -> {exc}")
            return None

    def find_eligible_top(
        self, preferred_top_code: Optional[str], require_voucher_support: bool
    ) -> Optional[TopCandidate]:
        top_code = (_trim(preferred_top_code) or config_loader.get_optional("order.top.code", "C003"))
        if require_voucher_support:
            eligible_list = self.find_master_path_value("eCommerce.InputOrder.TOPEligibleVoucher")
            if eligible_list:
                tokens = {t.strip().upper() for t in eligible_list.split(",") if t.strip()}
                if top_code.upper() not in tokens:
                    return None
        sql = "SELECT TOP 1 Top_ID, Deskripsi FROM Master_TOP WITH (NOLOCK) WHERE Top_ID = ?;"
        try:
            with self.open_connection() as conn:
                cur = conn.cursor()
                cur.execute(sql, top_code)
                row = cur.fetchone()
                if row:
                    return TopCandidate(str(_trim(row[0]) or top_code), str(_trim(row[1]) or top_code))
        except Exception as exc:  # noqa: BLE001
            print(f"[CartDataService] ERROR find_eligible_top -> {exc}")
        return TopCandidate(top_code, top_code)

    def find_order_point_balances(self, customer_id: str) -> OrderPointBalances:
        sql = (
            "SELECT TOP 1 ISNULL(PointGeneral, 0), ISNULL(PointShopping, 0), ISNULL(PointARePayment, 0) "
            "FROM Web_CustomerPointV2 WITH (NOLOCK) WHERE CustomerID = ?;"
        )
        try:
            with self.open_connection() as conn:
                cur = conn.cursor()
                cur.execute(sql, customer_id)
                row = cur.fetchone()
                if row:
                    return OrderPointBalances(int(row[0]), int(row[1]), int(row[2]))
        except Exception as exc:  # noqa: BLE001
            print(f"[CartDataService] ERROR find_order_point_balances -> {exc}")
        return OrderPointBalances()

    def find_payment_channel(
        self, is_order_cbd: bool, require_fee: bool, estimated_amount: int
    ) -> PaymentChannelCandidate:
        fee_column = "ServiceFeePercentage9999" if is_order_cbd else "ServiceFeePercentageAR"
        preferred_name = (
            config_loader.get_optional("payment.channel.withFee", "OVO")
            if require_fee
            else config_loader.get_optional("payment.channel.noFee", "Permata")
        )
        fee_cond = f"ISNULL({fee_column}, 0) > 0" if require_fee else f"ISNULL({fee_column}, 0) = 0"
        ar_exclusion = "" if is_order_cbd else " AND PaymentChannelCode NOT IN ('15', '37')"
        sql = (
            f"SELECT TOP 1 PaymentChannelCode, PaymentChannelName, "
            f"ISNULL({fee_column}, 0) AS FeePct, ISNULL(MaxLimitAmount, 0) AS MaxLimitAmount "
            f"FROM Web_PaymentChannel WITH (NOLOCK) "
            f"WHERE {fee_cond}{ar_exclusion} AND ISNULL(MaxLimitAmount, 0) >= ? "
            f"ORDER BY CASE WHEN PaymentChannelName LIKE ? THEN 0 ELSE 1 END, PaymentChannelCode;"
        )
        try:
            with self.open_connection() as conn:
                cur = conn.cursor()
                cur.execute(sql, max(0, estimated_amount), f"%{preferred_name}%")
                row = cur.fetchone()
                if row:
                    return PaymentChannelCandidate(
                        code=str(_trim(str(row[0])) or ""),
                        name=str(_trim(row[1]) or preferred_name),
                        fee_percentage=float(row[2] or 0.0),
                        max_limit_amount=int(row[3] or 0),
                    )
        except Exception as exc:  # noqa: BLE001
            print(f"[CartDataService] ERROR find_payment_channel -> {exc}")
        return PaymentChannelCandidate("", preferred_name, 1.0 if require_fee else 0.0, 10**12)
