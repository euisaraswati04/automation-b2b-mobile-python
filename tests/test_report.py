"""6. Laporan Page test."""

from __future__ import annotations

import pytest

from b2b_mobile.reporting import scenario_reporter
from b2b_mobile.screens.report_screen import ReportScreen
from b2b_mobile.utils import screenshot_util

GROUP = "6. Laporan Page"


@pytest.mark.full
def test_laporan_penjualan_flow(appium_driver) -> None:
    report = ReportScreen(appium_driver)
    step = 1

    scenario_reporter.run_step(GROUP, f"{step}. Klik menu Laporan", report.open_report_menu)
    step += 1
    scenario_reporter.run_step(GROUP, f"{step}. Buka Pesanan Saya", report.open_report_orders)
    step += 1

    def _open_detail():
        assert report.open_first_order_detail(), "Tidak menemukan detail order untuk dibuka."
        assert report.is_detail_displayed(), "Halaman detail order tidak tampil."

    scenario_reporter.run_step(GROUP, f"{step}. Buka detail pesanan pertama", _open_detail)
    step += 1

    def _capture_order_id():
        order_id = report.extract_order_identifier()
        assert order_id, "Tidak menemukan nomor identifikasi order pada detail."
        report.capture_detail_screenshot()
        return order_id

    order_id = scenario_reporter.run_step(GROUP, f"{step}. Catat nomor pesanan", _capture_order_id)
    step += 1
    scenario_reporter.run_step(GROUP, f"{step}. Kembali ke daftar pesanan", report.back_to_order_list)
    step += 1
    scenario_reporter.run_step(GROUP, f"{step}. Keluar dari menu Laporan", report.exit_report_section)
    step += 1
    scenario_reporter.run_step(GROUP, f"{step}. Kembali ke beranda", report.back_to_home_from_report)

    screenshot_util.capture(appium_driver, "report_back_home.png")
    print(f"[ReportTest] selesai - nomor pesanan: {order_id}")
