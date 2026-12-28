"""Order CBD & TOP scenario tests (ORD01-ORD10 / Skema 1-10)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import pytest

from b2b_mobile.base import config_loader
from b2b_mobile.reporting import scenario_reporter
from b2b_mobile.screens.cart_screen import CartScreen
from b2b_mobile.screens.checkout_screen import CheckoutScreen
from b2b_mobile.services.cart_data_service import CartDataService
from b2b_mobile.services.cart_upload_file_builder import CartUploadFileBuilder
from b2b_mobile.services.models import PaymentChannelCandidate, UploadPayload
from b2b_mobile.services.transaction_scenario import Category, ScenarioSpec, filter_scenarios
from b2b_mobile.utils import screenshot_util


@dataclass(frozen=True)
class _OrderPrerequisites:
    payload: UploadPayload
    voucher_code: Optional[str]
    top_label: str
    top_selection_text: str
    channel: Optional[PaymentChannelCandidate]


def pytest_generate_tests(metafunc: pytest.Metafunc) -> None:
    if "scenario" in metafunc.fixturenames:
        spec = metafunc.config.getoption("--scenarios") or config_loader.get_optional(
            "scenarios.filter", "all"
        )
        scenarios = filter_scenarios(spec, (Category.ORDER_CBD, Category.ORDER_TOP))
        metafunc.parametrize("scenario", scenarios, ids=[s.report_code for s in scenarios])


@pytest.mark.scenarios
def test_order_scenario(appium_driver, scenario: ScenarioSpec) -> None:
    test_case = scenario.format_report_name()
    customer_id = config_loader.get("app.username")
    data_service = CartDataService()
    step = 1

    prereq = scenario_reporter.run_step(
        test_case,
        f"{step}. Validasi prasyarat DB Staging",
        lambda: _resolve_prerequisites(data_service, customer_id, scenario),
    )
    step += 1

    cart = CartScreen(appium_driver)
    checkout = CheckoutScreen(appium_driver)

    scenario_reporter.run_step(
        test_case,
        f"{step}. Buka Troli dan bersihkan item lama",
        lambda: (cart.open_cart(), cart.clear_cart_if_needed(), cart.download_template_if_needed()),
    )
    step += 1

    scenario_reporter.run_step(
        test_case,
        f"{step}. Upload Excel SKU dari DB",
        lambda: (cart.upload_cart_file(prereq.payload.file_path), cart.verify_cart_upload_result(prereq.payload.rows)),
    )
    step += 1

    top_selected = scenario_reporter.run_step(
        test_case,
        f"{step}. Pilih Term of Payment: {prereq.top_label}",
        lambda: cart.select_term_of_payment(prereq.top_selection_text),
    )
    if not top_selected:
        pytest.skip(f"Term of Payment {prereq.top_label} tidak tersedia di aplikasi.")
    step += 1

    scenario_reporter.run_step(
        test_case,
        f"{step}. Check Out ke Ringkasan Belanja",
        lambda: (cart.proceed_to_checkout(), checkout.wait_ready()),
    )
    step += 1

    if scenario.use_voucher:
        scenario_reporter.run_step(
            test_case,
            f"{step}. Terapkan Voucher: {prereq.voucher_code}",
            lambda: checkout.apply_voucher(prereq.voucher_code or ""),
        )
        step += 1

    if scenario.is_use_point:
        pin = config_loader.get_optional("app.pin", "")
        if len(pin) != 6:
            pytest.skip("app.pin (6 digit) belum diisi untuk skenario Order + Point.")
        scenario_reporter.run_step(
            test_case,
            f"{step}. Gunakan Point dan verifikasi PIN",
            lambda: checkout.apply_point(pin),
        )
        step += 1

    if scenario.is_cbd and prereq.channel is not None:
        scenario_reporter.run_step(
            test_case,
            f"{step}. Pilih Metode Pembayaran: {prereq.channel.name}",
            lambda: checkout.select_payment_channel(prereq.channel.name),
        )
        step += 1

    scenario_reporter.run_step(
        test_case,
        f"{step}. Verifikasi Ringkasan Belanja",
        lambda: _verify_summary(scenario, checkout),
    )
    step += 1

    scenario_reporter.run_step(
        test_case,
        f"{step}. Kirim Pesanan sampai generate VA / Pesanan Saya",
        lambda: checkout.submit_order(scenario.is_cbd),
    )
    step += 1

    screenshot_util.capture(appium_driver, scenario.screenshot_name())
    scenario_reporter.run_step(test_case, f"{step}. Kembali ke Beranda", checkout.navigate_back_to_home)


def _resolve_prerequisites(
    data_service: CartDataService, customer_id: str, scenario: ScenarioSpec
) -> _OrderPrerequisites:
    data_service.unsuspend_customer(customer_id)

    if scenario.is_use_point:
        balances = data_service.find_order_point_balances(customer_id)
        if balances.total_order_eligible <= 0:
            pytest.skip(f"Saldo Point General/Shopping kosong untuk {customer_id}")

    top_label = "Cash Before Delivery"
    top_selection = "Cash Before Delivery"
    if not scenario.is_cbd:
        preferred = config_loader.get_optional("order.top.code", "C003")
        top = data_service.find_eligible_top(preferred, scenario.use_voucher)
        if top is None:
            pytest.skip(f"TOP {preferred} tidak eligible untuk {scenario.format_report_name()}")
        top_label = top.top_id
        top_selection = top.description or top.top_id

    payload = CartUploadFileBuilder(data_service).build_upload_file(scenario.use_voucher)
    voucher_code = payload.voucher_code
    if scenario.use_voucher and not voucher_code:
        fallback = config_loader.get_optional("cart.voucher.code", "")
        if not fallback:
            pytest.skip(f"Tidak ada voucher aktif yang eligible untuk {scenario.format_report_name()}")
        voucher_code = fallback

    channel = None
    if scenario.is_cbd:
        channel = data_service.find_payment_channel(True, scenario.use_service_fee, 0)
        if not channel.name:
            pytest.skip(f"Payment channel CBD tidak ditemukan untuk {scenario.format_report_name()}")

    return _OrderPrerequisites(payload, voucher_code, top_label, top_selection, channel)


def _verify_summary(scenario: ScenarioSpec, checkout: CheckoutScreen) -> None:
    if not scenario.is_cbd:
        assert not checkout.is_payment_method_visible(), (
            "Menu Metode Pembayaran seharusnya tersembunyi untuk Order TOP"
        )
    summary = checkout.read_summary()
    if scenario.use_voucher:
        assert summary.discount_voucher > 0, f"Total Discount Voucher harus > 0 ({scenario.format_report_name()})"
    if scenario.is_use_point:
        assert summary.point_amount > 0, f"Potongan Poin harus > 0 ({scenario.format_report_name()})"
    if scenario.use_service_fee:
        assert summary.service_fee > 0, f"Biaya Layanan harus > 0 ({scenario.format_report_name()})"
    else:
        assert summary.service_fee == 0, f"Biaya Layanan harus 0 ({scenario.format_report_name()})"
