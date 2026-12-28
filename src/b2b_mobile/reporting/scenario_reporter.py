"""Step recorder and end-of-suite reporter (DB, HTML, optional email)."""

from __future__ import annotations

import html
import threading
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, List, TypeVar

from b2b_mobile.base import config_loader, fallback_log
from b2b_mobile.reporting import email_sender, report_db_writer

try:
    import allure
except ImportError:  # pragma: no cover - optional runtime dependency
    allure = None

T = TypeVar("T")


@dataclass(frozen=True)
class ScenarioStep:
    test_case: str
    process: str
    success: bool
    duration_sec: float
    start_at: datetime
    end_at: datetime


_LOCK = threading.Lock()
_STEPS: List[ScenarioStep] = []


def run_step(test_case: str, process: str, fn: Callable[[], T]) -> T:
    """Execute a step callable, recording status/duration and Allure step metadata."""
    start_dt = datetime.now()
    t0 = time.monotonic()
    try:
        if allure is not None:
            with allure.step(f"{test_case} - {process}"):
                result = fn()
        else:
            result = fn()
        _record(test_case, process, True, time.monotonic() - t0, start_dt, datetime.now())
        return result
    except BaseException:
        _record(test_case, process, False, time.monotonic() - t0, start_dt, datetime.now())
        raise


def _record(
    test_case: str,
    process: str,
    success: bool,
    duration_sec: float,
    start_at: datetime,
    end_at: datetime,
) -> None:
    with _LOCK:
        _STEPS.append(ScenarioStep(test_case, process, success, duration_sec, start_at, end_at))


def get_steps() -> List[ScenarioStep]:
    with _LOCK:
        return list(_STEPS)


def clear_steps() -> None:
    with _LOCK:
        _STEPS.clear()


def finalize_reports() -> None:
    steps = get_steps()
    if not steps:
        print("[ScenarioReporter] Tidak ada data scenario untuk dibuatkan report.")
        return

    try:
        report_db_writer.insert_steps(steps)
    except Exception as exc:  # noqa: BLE001
        print(f"[ScenarioReporter] Gagal insert report ke DB: {exc}")
        fallback_log.record("[ScenarioReporter]", "Gagal insert report ke DB", exc)

    if not config_loader.get_bool("report.output.enabled", False):
        print("[ScenarioReporter] Pembuatan HTML/email dimatikan (report.output.enabled=false).")
        clear_steps()
        return

    report_dir = config_loader.project_root() / "target" / "report"
    report_dir.mkdir(parents=True, exist_ok=True)
    html_path = report_dir / "automation-report.html"
    _write_html_report(html_path, steps)

    if config_loader.get_bool("report.email.enabled", False):
        try:
            email_sender.send_with_attachment(html_path)
        except Exception as exc:  # noqa: BLE001
            print(f"[ScenarioReporter] Gagal mengirim email report: {exc}")
            fallback_log.record("[ScenarioReporter]", "Gagal mengirim email report", exc)

    clear_steps()


def _write_html_report(destination: Path, steps: List[ScenarioStep]) -> None:
    rows_html = []
    passed = sum(1 for s in steps if s.success)
    failed = len(steps) - passed
    for idx, step in enumerate(steps, start=1):
        badge_color = "#166534" if step.success else "#991b1b"
        badge_bg = "#dcfce7" if step.success else "#fee2e2"
        status_label = "PASS" if step.success else "FAIL"
        rows_html.append(
            "<tr>"
            f"<td>{idx}</td>"
            f"<td>{html.escape(step.test_case)}</td>"
            f"<td>{html.escape(step.process)}</td>"
            f"<td>{step.duration_sec:.2f}s</td>"
            f"<td><span style='padding:2px 8px;border-radius:10px;background:{badge_bg};color:{badge_color};font-weight:bold'>{status_label}</span></td>"
            "</tr>"
        )

    generated_at = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    document = f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8" />
<title>Automation B2B Mobile Report</title>
<style>
  body {{ font-family: Arial, sans-serif; margin: 24px; color: #1e293b; }}
  h1 {{ margin-bottom: 4px; color: #0f172a; }}
  .meta {{ color: #475569; margin-bottom: 16px; }}
  table {{ width: 100%; border-collapse: collapse; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 8px 10px; text-align: left; font-size: 13px; }}
  th {{ background: #0b2e6f; color: #ffffff; }}
  tr:nth-child(even) {{ background: #f8fafc; }}
</style>
</head>
<body>
  <h1>Automation B2B Mobile — Report</h1>
  <div class="meta">Digenerate: {generated_at} | Total Step: {len(steps)} | PASS: {passed} | FAIL: {failed}</div>
  <table>
    <thead>
      <tr><th>#</th><th>Test Case</th><th>Process</th><th>Durasi</th><th>Status</th></tr>
    </thead>
    <tbody>
      {"".join(rows_html)}
    </tbody>
  </table>
</body>
</html>
"""
    destination.write_text(document, encoding="utf-8")
    print(f"[ScenarioReporter] HTML report tersimpan di {destination}")
