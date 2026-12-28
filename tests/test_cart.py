"""5. Cart Page test (full flow with DB Excel upload and CBD checkout)."""

from __future__ import annotations

import pytest

from b2b_mobile.base import config_loader
from b2b_mobile.reporting import scenario_reporter
from b2b_mobile.screens.cart_screen import CartScreen
from b2b_mobile.services.cart_data_service import CartDataService
from b2b_mobile.services.cart_upload_file_builder import CartUploadFileBuilder
from b2b_mobile.utils import screenshot_util

GROUP = "5. Cart Page"


@pytest.mark.full
def test_cart_flow_with_db_upload(appium_driver) -> None:
    cart = CartScreen(appium_driver)
    customer_id = config_loader.get("app.username")
    step = 1

    scenario_reporter.run_step(
        GROUP,
        f"{step}. Pastikan customer tidak tersuspend",
        lambda: CartDataService().unsuspend_customer(customer_id),
    )
    step += 1
    scenario_reporter.run_step(GROUP, f"{step}. Buka halaman Cart", cart.open_cart)
    step += 1
    scenario_reporter.run_step(GROUP, f"{step}. Hapus semua item dari cart", cart.clear_cart_if_needed)
    step += 1
    scenario_reporter.run_step(GROUP, f"{step}. Download template cart", cart.download_template_if_needed)
    step += 1
    payload = scenario_reporter.run_step(
        GROUP,
        f"{step}. Ambil data upload dari DB",
        CartUploadFileBuilder().prepare_upload_file,
    )
    step += 1
    scenario_reporter.run_step(
        GROUP,
        f"{step}. Upload file cart ke aplikasi",
        lambda: cart.upload_cart_file(payload.file_path),
    )
    step += 1
    scenario_reporter.run_step(
        GROUP,
        f"{step}. Verifikasi cart hasil upload",
        lambda: cart.verify_cart_upload_result(payload.rows),
    )
    step += 1
    cbd_ok = scenario_reporter.run_step(
        GROUP,
        f"{step}. Pilih Term of Payment: Cash Before Delivery",
        cart.select_cash_before_delivery,
    )
    if not cbd_ok:
        pytest.skip("Cash Before Delivery sedang ditutup - CartTest dihentikan tanpa membuat order.")
    step += 1

    voucher = payload.voucher_code or config_loader.get_optional("cart.voucher.code", "")
    scenario_reporter.run_step(
        GROUP,
        f"{step}. Checkout dan gunakan voucher",
        lambda: cart.proceed_checkout_and_voucher(voucher),
    )
    step += 1
    scenario_reporter.run_step(GROUP, f"{step}. Pilih metode pembayaran", cart.select_payment_method)
    step += 1
    scenario_reporter.run_step(GROUP, f"{step}. Selesaikan order", cart.complete_order_flow)
    step += 1
    scenario_reporter.run_step(GROUP, f"{step}. Kembali ke beranda", cart.navigate_back_to_home)
    screenshot_util.capture(appium_driver, "cart.png")
