"""SMTP email sender for automation report attachments (stdlib smtplib)."""

from __future__ import annotations

import smtplib
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

from b2b_mobile.base import config_loader


def _split_addresses(raw: str) -> list[str]:
    return [addr.strip() for addr in (raw or "").split(",") if addr.strip()]


def _substitute_date(template: str) -> str:
    return template.replace("${DATE}", datetime.now().strftime("%m/%d/%Y"))


def send_with_attachment(attachment: Path) -> None:
    if attachment is None or not attachment.is_file():
        raise FileNotFoundError(f"Attachment report tidak ditemukan: {attachment}")

    host = config_loader.get_optional("report.email.smtpHost", "")
    port = config_loader.get_int("report.email.smtpPort", 587)
    username = config_loader.get_optional("report.email.username", "")
    password = config_loader.get_optional("report.email.password", "")
    to_raw = config_loader.get_optional("report.email.to", "")
    cc_raw = config_loader.get_optional("report.email.cc", "")
    use_tls = config_loader.get_bool("report.email.useTls", True)
    use_auth = config_loader.get_bool("report.email.smtpAuth", True)

    if not all((host, username, password, to_raw)):
        raise RuntimeError(
            "Konfigurasi email tidak lengkap. Cek report.email.* di config.properties"
        )

    msg = EmailMessage()
    msg["From"] = username
    msg["To"] = ", ".join(_split_addresses(to_raw))
    cc_list = _split_addresses(cc_raw)
    if cc_list:
        msg["Cc"] = ", ".join(cc_list)

    subject_template = config_loader.get_optional(
        "report.email.subject", "Automation B2B Mobile Report - ${DATE}"
    )
    body_template = config_loader.get_optional(
        "report.email.body",
        "Berikut hasil otomasi Astra Otoshop Mobile terlampir.",
    )
    msg["Subject"] = _substitute_date(subject_template)
    msg.set_content(_substitute_date(body_template))

    mime_subtype = "pdf" if attachment.suffix.lower() == ".pdf" else "html"
    maintype = "application" if mime_subtype == "pdf" else "text"
    msg.add_attachment(
        attachment.read_bytes(),
        maintype=maintype,
        subtype=mime_subtype,
        filename=attachment.name,
    )

    with smtplib.SMTP(host, port, timeout=30) as smtp:
        if use_tls:
            smtp.starttls()
        if use_auth:
            smtp.login(username, password)
        smtp.send_message(msg)

    print(f"[EmailSender] Email report terkirim ke {to_raw}")
