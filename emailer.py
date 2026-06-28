"""Email result/notification via Gmail SMTP_SSL.
Reads same-dir .env (GMAIL_ADDRESS / GMAIL_APP_PASSWORD / REPORT_TO_EMAIL).
Use a Gmail App Password (not your login password). dry_run or missing password → no send.
每日結果通知；用 Gmail 應用程式密碼。
"""
from __future__ import annotations
import os
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage


def _load_env_file(path):
    if not os.path.exists(path):
        return
    for line in open(path, encoding="utf-8", errors="ignore"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip().strip('"').strip("'")
            if v and k not in os.environ:
                os.environ[k] = v

_load_env_file(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

GMAIL_ADDRESS = os.environ.get("GMAIL_ADDRESS", "")
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")
REPORT_TO = os.environ.get("REPORT_TO_EMAIL", GMAIL_ADDRESS)


def send(subject: str, html: str, image_path: str = None, dry_run: bool = False) -> str:
    if dry_run or not GMAIL_APP_PASSWORD:
        return "dry-run" if dry_run else "未設 GMAIL_APP_PASSWORD（只存草稿，沒寄）"
    msg = MIMEMultipart("related")
    msg["Subject"] = subject
    msg["From"] = GMAIL_ADDRESS
    msg["To"] = REPORT_TO
    alt = MIMEMultipart("alternative")
    msg.attach(alt)
    alt.attach(MIMEText(html, "html", "utf-8"))
    if image_path and os.path.exists(image_path):
        with open(image_path, "rb") as f:
            img = MIMEImage(f.read())
        img.add_header("Content-ID", "<dailyimg>")
        img.add_header("Content-Disposition", "inline", filename=os.path.basename(image_path))
        msg.attach(img)
    ctx = ssl.create_default_context()
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ctx) as s:
        s.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        s.send_message(msg)
    return "sent"
