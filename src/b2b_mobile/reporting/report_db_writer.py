"""Batch SQL Server writer for Automation_Report using pyodbc."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Dict, List, Sequence

from b2b_mobile.base import config_loader, fallback_log

DEFAULT_TABLE = "automation_report"
DEFAULT_APPLICATION = "Mobile Apps"
_SAFE_TABLE_NAME = re.compile(
    r"^(?:\[[A-Za-z0-9_]+\]|[A-Za-z0-9_]+)(?:\.(?:\[[A-Za-z0-9_]+\]|[A-Za-z0-9_]+))?$"
)


def normalize_table_name(raw: str) -> str:
    if not raw or not raw.strip():
        return f"[dbo].[{DEFAULT_TABLE}]"
    trimmed = raw.strip()
    if not _SAFE_TABLE_NAME.match(trimmed):
        raise ValueError(f"Nama tabel report tidak valid: {raw}")
    if "[" in trimmed and "]" in trimmed:
        return trimmed
    parts = trimmed.split(".", 1)
    if len(parts) == 1:
        return f"[dbo].[{parts[0].strip()}]"
    return f"[{parts[0].strip()}].[{parts[1].strip()}]"


def insert_steps(steps: Sequence[object]) -> None:
    if not steps:
        return

    server = config_loader.get_optional("db.server", "")
    database = config_loader.get_optional("db.database", "")
    user = config_loader.get_optional("db.user", "")
    password = config_loader.get_optional("db.password", "")
    port = config_loader.get_int("db.port", 1433)

    if not all((server, database, user, password)):
        print("[ReportDbWriter] Skip insert: config DB tidak lengkap")
        return

    try:
        import pyodbc
    except ImportError as exc:
        print(f"[ReportDbWriter] Skip insert: pyodbc belum terpasang ({exc})")
        fallback_log.record("[ReportDbWriter]", "pyodbc belum terpasang", exc)
        return

    table_name = normalize_table_name(config_loader.get_optional("report.db.table", DEFAULT_TABLE))
    application = config_loader.get_optional("report.db.application", DEFAULT_APPLICATION)
    conn_str = config_loader.build_odbc_connection_string(server, port, database, user, password)

    run_start = min((getattr(s, "start_at", None) or datetime.now()) for s in steps)
    test_case_ids: Dict[str, int] = {}
    process_counters: Dict[str, int] = {}
    rows = []

    for step in steps:
        tc_name = step.test_case
        if tc_name not in test_case_ids:
            test_case_ids[tc_name] = len(test_case_ids) + 1
        tc_id = test_case_ids[tc_name]
        proc_id = process_counters.get(tc_name, 0) + 1
        process_counters[tc_name] = proc_id
        exec_time = f"{step.duration_sec:.2f}s" if step.duration_sec is not None else ""
        status = "PASS" if step.success else "FAIL"
        rows.append(
            (
                proc_id,
                tc_id,
                tc_name,
                step.process,
                application,
                run_start.replace(microsecond=0),
                exec_time,
                status,
            )
        )

    sql = (
        f"INSERT INTO {table_name} "
        "(ProcessId, TestCaseId, TestCaseName, ProcessName, Application, ExecutionDate, ExecutionTime, [Status]) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
    )

    try:
        with pyodbc.connect(conn_str, timeout=15) as conn:
            cursor = conn.cursor()
            cursor.fast_executemany = True
            cursor.executemany(sql, rows)
            conn.commit()
        print(f"[ReportDbWriter] Berhasil insert {len(rows)} baris ke {table_name}")
    except Exception as exc:  # noqa: BLE001
        print(f"[ReportDbWriter] Gagal insert report ke DB: {exc}")
        fallback_log.record("[ReportDbWriter]", f"Gagal insert report ke DB ({table_name})", exc)
