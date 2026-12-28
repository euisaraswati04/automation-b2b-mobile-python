"""Excel upload builder for Cart SKU rows using openpyxl."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from openpyxl import Workbook, load_workbook

from b2b_mobile.base import config_loader
from b2b_mobile.services.cart_data_service import CartDataService
from b2b_mobile.services.models import CartSkuRow, UploadPayload

DEFAULT_OUTPUT_NAME = "upload_cart_valid.xlsx"


class CartUploadFileBuilder:
    def __init__(self, data_service: Optional[CartDataService] = None) -> None:
        self.data_service = data_service or CartDataService()
        local_dir = config_loader.get_optional("cart.upload.localDir", "target/upload")
        self.output_dir = config_loader.project_root() / local_dir
        self.customer_id = config_loader.get("app.username")
        self.template_path = config_loader.get_optional("cart.upload.template", "")
        self.output_filename = (
            config_loader.get_optional("cart.upload.filename", DEFAULT_OUTPUT_NAME)
            or DEFAULT_OUTPUT_NAME
        )

    def prepare_upload_file(self) -> UploadPayload:
        return self.build_upload_file(require_voucher=True)

    def build_upload_file(self, require_voucher: bool) -> UploadPayload:
        plan = self.data_service.plan_voucher_and_cart(self.customer_id) if require_voucher else None
        if not require_voucher and plan is None:
            rows = self.data_service.fetch_fallback_sku_rows()
            return UploadPayload(self._write_workbook(rows), rows, None, "Tanpa voucher")

        if plan is not None and plan.rows:
            print(f"[CartUpload] Voucher terpilih: {plan.voucher_code} ({plan.requirement_description})")
            return UploadPayload(
                self._write_workbook(plan.rows),
                plan.rows,
                plan.voucher_code,
                plan.requirement_description,
            )

        print("[CartUpload] Tidak menemukan voucher feasible, gunakan SKU acak tanpa voucher")
        rows = self.data_service.fetch_fallback_sku_rows()
        return UploadPayload(self._write_workbook(rows), rows, None, None)

    def _write_workbook(self, rows: List[CartSkuRow]) -> Path:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        out_path = self.output_dir / self.output_filename

        if self.template_path and Path(self.template_path).is_file():
            wb = load_workbook(self.template_path)
            ws = wb.active
        else:
            wb = Workbook()
            ws = wb.active
            ws.title = "Sheet1"
            ws.append(["No", "SKU ID", "Quantity", "Sheet Name"])

        # Clear existing data rows while preserving header row (row 1)
        if ws.max_row > 1:
            ws.delete_rows(2, ws.max_row - 1)

        sheet_name = ws.title
        for idx, item in enumerate(rows, start=1):
            ws.append([idx, item.sku, item.quantity, sheet_name])

        if out_path.exists():
            out_path.unlink()
        wb.save(out_path)
        return out_path
