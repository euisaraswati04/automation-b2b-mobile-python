"""AR ePayment / Bayar Faktur scenario tests (ARE01-ARE19 / Skema 11-29)."""

from __future__ import annotations

import pytest

from b2b_mobile.base import config_loader
from b2b_mobile.reporting import scenario_reporter
from b2b_mobile.screens.invoice_payment_screen import InvoicePaymentScreen
from b2b_mobile.services.invoice_payment_data_service import InvoicePaymentDataService
from b2b_mobile.services.transaction_scenario import Category, ScenarioSpec, filter_scenarios
from b2b_mobile.utils import screenshot_util


def pytest_generate_tests(metafunc: pytest.Metafunc) -> None:
    if "scenario" in metafunc.fixturenames:
        spec = metafunc.config.getoption("--scenarios") or config_loader.get_optional(
            "scenarios.filter", "all"
        )
        scenarios = filter_scenarios(spec, (Category.BAYAR_FAKTUR,))
        metafunc.parametrize("scenario", scenarios, ids=[s.report_code for s in scenarios])


@pytest.mark.scenarios
def test_invoice_payment_scenario(appium_driver, scenario: ScenarioSpec) -> None:
    test_case = scenario.format_report_name()
    customer_id = config_loader.get("app.username")
    step = 1

    plan = scenario_reporter.run_step(
        test_case,
        f"{step}. Validasi faktur, CN, Point, dan channel di DB Staging",
        lambda: InvoicePaymentDataService().plan_scenario(customer_id, scenario),
    )
    if not plan.eligible:
        pytest.skip(plan.skip_reason or f"Prasyarat tidak terpenuhi untuk {test_case}")
    step += 1

    pin = config_loader.get_optional("app.pin", "")
    if scenario.is_use_point and len(pin) != 6:
        pytest.skip("app.pin (6 digit) belum diisi untuk skenario Bayar Faktur + Point.")

    screen = InvoicePaymentScreen(appium_driver)

    scenario_reporter.run_step(
        test_case,
        f"{step}. Buka menu Payment (Bayar Faktur)",
        screen.open_payment_menu,
    )
    step += 1

    invoice_codes = [inv.invoice_code for inv in plan.invoices]
    scenario_reporter.run_step(
        test_case,
        f"{step}. Pilih {len(invoice_codes)} faktur Belum Lunas",
        lambda: screen.select_invoices_and_proceed(invoice_codes),
    )
    step += 1

    if scenario.is_use_credit_note:
        cn_codes = [cn.credit_note_code for cn in plan.credit_notes]
        scenario_reporter.run_step(
            test_case,
            f"{step}. Terapkan Credit Note ({len(cn_codes)} CN)",
            lambda: screen.apply_credit_notes(cn_codes),
        )
        step += 1

    if scenario.is_use_point:
        scenario_reporter.run_step(
            test_case,
            f"{step}. Aktifkan switch Gunakan Point",
            screen.enable_point,
        )
        step += 1

    assert plan.payment_channel is not None
    scenario_reporter.run_step(
        test_case,
        f"{step}. Pilih Metode Pembayaran: {plan.payment_channel.name}",
        lambda: screen.select_payment_channel(plan.payment_channel.name),
    )
    step += 1

    scenario_reporter.run_step(
        test_case,
        f"{step}. Verifikasi Ringkasan Pembayaran Faktur",
        lambda: _verify_summary(scenario, screen),
    )
    step += 1

    scenario_reporter.run_step(
        test_case,
        f"{step}. Submit Bayar sampai generate VA",
        lambda: screen.submit_payment(scenario.is_use_point, pin, scenario.is_auto_paid),
    )
    step += 1

    screenshot_util.capture(appium_driver, scenario.screenshot_name())
    scenario_reporter.run_step(test_case, f"{step}. Kembali ke Beranda", screen.navigate_back_to_home)


def _verify_summary(scenario: ScenarioSpec, screen: InvoicePaymentScreen) -> None:
    summary = screen.read_payment_summary()
    assert summary.total_tagihan > 0, f"Total Tagihan harus > 0 ({scenario.format_report_name()})"
    if scenario.is_use_credit_note:
        assert summary.credit_note > 0, f"Credit Note harus > 0 ({scenario.format_report_name()})"
    if scenario.is_use_point:
        assert summary.point_utama > 0, f"Point Utama harus > 0 ({scenario.format_report_name()})"
    if scenario.use_service_fee:
        assert summary.biaya_layanan > 0, f"Biaya Layanan harus > 0 ({scenario.format_report_name()})"
    else:
        assert summary.biaya_layanan == 0, f"Biaya Layanan harus 0 ({scenario.format_report_name()})"
    if scenario.is_auto_paid:
        assert summary.sisa_bayar == 0, "Sisa yang harus dibayar harus Rp 0 pada Full Point / Full CN"
