"""
store.py - tiny SQLite layer for the waitlist and inquiry forms.

Everything takes the database path as an argument (app.config["DATABASE"]),
so tests can point at a throwaway file. Tables are created on first use.

PRIVACY: app_data.db holds real visitor emails. Keep it out of Git
(it is listed in .gitignore) and never use it for the GitHub demo dashboard.
Use clearly labeled synthetic data there instead.
"""

import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS waitlist (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    email       TEXT NOT NULL UNIQUE,
    audience    TEXT,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS inquiries (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT,
    email       TEXT NOT NULL,
    topic       TEXT NOT NULL,
    message     TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
"""

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MAX_EMAIL = 254
MAX_NAME = 100
MAX_MESSAGE = 2000

# (value stored in the database, label shown in the form)
INQUIRY_TOPICS = [
    ("question", "Question"),
    ("idea", "Idea"),
    ("comment", "Comment"),
    ("partnership", "Brand / Partnership"),
]


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _connect(db_path):
    conn = sqlite3.connect(db_path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


# ---------------------------------------------------------------
# Validation (pure functions, no database)
# ---------------------------------------------------------------
def clean_email(raw):
    """Return (normalized_email, None) or (None, error_message)."""
    email = (raw or "").strip().lower()
    if not email:
        return None, "Please enter your email address."
    if len(email) > MAX_EMAIL or not EMAIL_RE.match(email):
        return None, "Please enter a valid email address."
    return email, None


def validate_inquiry(form):
    """Return (clean_data, errors). errors is empty when the form is valid."""
    errors = {}

    name = (form.get("name") or "").strip()
    if len(name) > MAX_NAME:
        errors["name"] = f"Please keep your name under {MAX_NAME} characters."

    email, email_error = clean_email(form.get("email"))
    if email_error:
        errors["email"] = email_error

    topic = form.get("topic") or ""
    if topic not in dict(INQUIRY_TOPICS):
        errors["topic"] = "Please choose a topic."

    message = (form.get("message") or "").strip()
    if not message:
        errors["message"] = "Please write a message."
    elif len(message) > MAX_MESSAGE:
        errors["message"] = f"Please keep your message under {MAX_MESSAGE} characters."

    data = {"name": name or None, "email": email, "topic": topic, "message": message}
    return data, errors


# ---------------------------------------------------------------
# Writes
# ---------------------------------------------------------------
def add_waitlist(db_path, email, audience=None):
    """Save an email. Returns True if new, False if it was already on the list."""
    with closing(_connect(db_path)) as conn, conn:
        cur = conn.execute(
            "INSERT OR IGNORE INTO waitlist (email, audience, created_at) VALUES (?, ?, ?)",
            (email, audience, _now()),
        )
        return cur.rowcount == 1


def add_inquiry(db_path, data):
    """Save a validated inquiry and return its new row id."""
    with closing(_connect(db_path)) as conn, conn:
        cur = conn.execute(
            "INSERT INTO inquiries (name, email, topic, message, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (data["name"], data["email"], data["topic"], data["message"], _now()),
        )
        return cur.lastrowid