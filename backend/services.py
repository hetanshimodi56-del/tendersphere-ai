"""Shared services: document text extraction, SMTP email delivery, and settings lookup."""

import os
import smtplib
import xml.etree.ElementTree as ET
import zipfile
from email.message import EmailMessage
from flask import current_app
from openpyxl import load_workbook
from pypdf import PdfReader
from extensions import db
from models import Notification, SystemSetting


def get_setting(key: str, default: str = "") -> str:
    """Read a setting from SystemSetting table, falling back to Flask config/default."""
    row = SystemSetting.query.filter_by(key=key).first()
    if row and row.value:
        return row.value
    return str(current_app.config.get(key.upper(), default) or default)


def extract_text_from_file(file_path: str, filename: str) -> str:
    """Extract readable text from PDF, DOCX, XLSX/CSV, or TXT files safely."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    try:
        if ext == "pdf":
            reader = PdfReader(file_path)
            parts = [page.extract_text() or "" for page in reader.pages]
            return "\n".join(p.strip() for p in parts if p.strip())
        if ext == "docx":
            try:
                from docx import Document as DocxDocument

                doc = DocxDocument(file_path)
                lines = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
                for table in doc.tables:
                    for row in table.rows:
                        cells = [c.text.strip() for c in row.cells if c.text.strip()]
                        if cells:
                            lines.append(" | ".join(cells))
                return "\n".join(lines)
            except Exception:
                # Pure-Python stdlib DOCX extractor fallback when native lxml DLLs are blocked
                with zipfile.ZipFile(file_path) as zf:
                    xml_bytes = zf.read("word/document.xml")
                root = ET.fromstring(xml_bytes)
                ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
                lines = [
                    "".join(t.text or "" for t in p.findall(".//w:t", ns)).strip()
                    for p in root.findall(".//w:p", ns)
                ]
                return "\n".join(ln for ln in lines if ln)
        if ext in ("xlsx", "xlsm"):
            wb = load_workbook(file_path, read_only=True, data_only=True)
            lines = []
            for sheet in wb.worksheets[:5]:
                lines.append(f"[Sheet: {sheet.title}]")
                for row in sheet.iter_rows(values_only=True):
                    vals = [str(v).strip() for v in row if v is not None and str(v).strip()]
                    if vals:
                        lines.append(" | ".join(vals))
            return "\n".join(lines)
        if ext in ("txt", "csv"):
            with open(file_path, "r", encoding="utf-8", errors="ignore") as fh:
                return fh.read(100_000)
    except Exception as exc:
        return f"[Text extraction warning for {filename}: {exc}]"
    return ""


def send_email_notification(to_email: str, subject: str, body: str) -> bool:
    """Send SMTP email when configured; otherwise return False cleanly without crashing."""
    host = get_setting("smtp_host", current_app.config.get("SMTP_HOST", ""))
    if not host or not to_email:
        return False

    port = int(get_setting("smtp_port", str(current_app.config.get("SMTP_PORT", 587))))
    user = get_setting("smtp_user", current_app.config.get("SMTP_USER", ""))
    password = get_setting("smtp_password", current_app.config.get("SMTP_PASSWORD", ""))
    sender = get_setting("smtp_from", current_app.config.get("SMTP_FROM", "noreply@tendersphere.local"))

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to_email
    msg.set_content(body)

    try:
        with smtplib.SMTP(host, port, timeout=5) as server:
            server.starttls()
            if user and password:
                server.login(user, password)
            server.send_message(msg)
        return True
    except Exception:
        return False


def create_notification(user_id: int, message: str, notification_type: str = "info", title: str = None, tender_id: int = None, to_email: str = None):
    """Create an in-app notification and attempt optional SMTP delivery."""
    sent = False
    if to_email:
        sent = send_email_notification(to_email, title or "TenderSphere AI Notification", message)
    notif = Notification(
        user_id=user_id,
        tender_id=tender_id,
        title=title,
        message=message,
        notification_type=notification_type,
        email_sent=sent,
    )
    db.session.add(notif)
    return notif
