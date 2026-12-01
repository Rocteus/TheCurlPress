"""
Outbound mail for The Curl Press: waitlist sign-ups and contact-form messages.

Everything is configured through environment variables (never hardcode secrets).
Delivery targets, tried in this order; each is optional and failures are logged only:

  1. Local backup log (JSONL)      MAIL_BACKUP_LOG   (default: mail_backup.jsonl, git-ignored)
  2. SMTP (e.g. Gmail)             SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_SECURITY
  3. Form endpoint (JSON POST)     FORM_ENDPOINT_URL (e.g. a Formspree/Getform-style URL)

Recipient:  MAIL_TO (default thecurlpress@gmail.com)

Gmail setup (free): turn on 2-Step Verification, create an "App password", then
    SMTP_HOST=smtp.gmail.com  SMTP_PORT=587  SMTP_SECURITY=starttls
    SMTP_USER=thecurlpress@gmail.com  SMTP_PASSWORD=<16-char app password>
"""

import json
import logging
import os
import smtplib
import threading
import urllib.request
from datetime import datetime, timezone
from email.message import EmailMessage

log = logging.getLogger(__name__)

DEFAULT_TO = "thecurlpress@gmail.com"


def _env(name, default=None):
    return os.environ.get(name) or default


def mail_settings():
    """Read settings fresh each call so tests/deploys can change the environment."""
    return {
        "to": _env("MAIL_TO", DEFAULT_TO),
        "from": _env("MAIL_FROM") or _env("SMTP_USER") or DEFAULT_TO,
        "host": _env("SMTP_HOST"),
        "port": int(_env("SMTP_PORT", "587")),
        "user": _env("SMTP_USER"),
        "password": _env("SMTP_PASSWORD"),
        "security": (_env("SMTP_SECURITY", "starttls") or "").lower(),  # starttls | ssl | none
        "endpoint": _env("FORM_ENDPOINT_URL"),
        "backup": _env("MAIL_BACKUP_LOG", os.path.join(os.path.dirname(__file__), "mail_backup.jsonl")),
        "async": (_env("MAIL_ASYNC", "1") != "0"),
    }


def build_message(kind, record, settings):
    """Return (subject, body) for a 'waitlist' or 'inquiry' record."""
    if kind == "waitlist":
        subject = "[The Curl Press] New email list sign-up"
        body = f"Email: {record.get('email')}\nHair profile: {record.get('audience') or '-'}\n"
    else:
        subject = f"[The Curl Press] New message: {record.get('topic') or 'Inquiry'}"
        body = (
            f"Name: {record.get('name') or '-'}\n"
            f"Email: {record.get('email')}\n"
            f"Topic: {record.get('topic')}\n\n{record.get('message')}\n"
        )
    return subject, body


def _backup(kind, record, path):
    if not path:
        return
    line = {"at": datetime.now(timezone.utc).isoformat(), "kind": kind, **record}
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(line, ensure_ascii=False) + "\n")


def _send_smtp(kind, record, s):
    subject, body = build_message(kind, record, s)
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, s["from"], s["to"]
    if record.get("email"):
        msg["Reply-To"] = record["email"]
    msg.set_content(body)
    if s["security"] == "ssl":
        server = smtplib.SMTP_SSL(s["host"], s["port"], timeout=15)
    else:
        server = smtplib.SMTP(s["host"], s["port"], timeout=15)
    with server:
        if s["security"] == "starttls":
            server.starttls()
        if s["user"] and s["password"]:
            server.login(s["user"], "".join(s["password"].split()))
        server.send_message(msg)


def _send_endpoint(kind, record, s):
    if not s["endpoint"].lower().startswith(("http://", "https://")):
        raise ValueError("FORM_ENDPOINT_URL must start with http:// or https://")
    subject, body = build_message(kind, record, s)
    payload = json.dumps({"kind": kind, "to": s["to"], "subject": subject, "message": body, **record}).encode()
    req = urllib.request.Request(
        s["endpoint"], data=payload, headers={"Content-Type": "application/json", "Accept": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=15):  # noqa: S310 (scheme checked above)
        pass


def deliver(kind, record):
    """Run every configured channel; one failing never blocks the others."""
    s = mail_settings()
    for name, enabled, fn in (
        ("backup log", bool(s["backup"]), lambda: _backup(kind, record, s["backup"])),
        ("SMTP", bool(s["host"]), lambda: _send_smtp(kind, record, s)),
        ("form endpoint", bool(s["endpoint"]), lambda: _send_endpoint(kind, record, s)),
    ):
        if not enabled:
            continue
        try:
            fn()
        except Exception:
            log.exception("%s delivery failed for %s", name, kind)


def notify(kind, record):
    """Entry point used by app.py. Async by default so the visitor never waits on SMTP."""
    if mail_settings()["async"]:
        threading.Thread(target=deliver, args=(kind, dict(record)), daemon=True).start()
    else:
        deliver(kind, dict(record))