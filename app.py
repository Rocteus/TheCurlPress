"""
Hair Diagnostic Quiz - Slice 3 (Flask, one question at a time)

DRAFT: review before anything goes live. General hair-care guidance only,
no medical claims. Routine text lives in quiz.py (TIPS), which is unchanged.

Run locally:
    python app.py
    then open http://127.0.0.1:5000/quiz

Set a real secret before deploying (PowerShell: $env:SECRET_KEY="...";
bash: export SECRET_KEY=...). The fallback below is for local dev only.

Flow (state lives in the signed Flask session: "answers" and "step"):
    GET  /               -> home page
    GET  /bundle         -> All-in-One E-book bundle page (free vs paid, FAQ, waitlist form)
    GET  /checkout       -> checkout hook: every "Get the Bundle" button points here
                            (redirects to CHECKOUT_URL once set, else to the waitlist)
    POST /waitlist       -> validates + saves an email to app_data.db, back to /bundle
    GET  /hair-types     -> curl pattern guide (3C, 4A, 4B, 4C, 4A/4B)
    GET  /hair-types/kids -> kids' curl patterns subpage
    GET/POST /inquiry    -> contact form, saved to app_data.db
    GET  /quiz           -> shows the current question
    POST /quiz           -> action=next (default): validate + save answer, advance
                            action=back: save any pick, go one question back
    POST /quiz/restart   -> clears the session, back to question 1
    GET  /results        -> builds profile + routine from session answers
"""

import os
import sqlite3
from datetime import date

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.utils import safe_join

try:
    import mailer  # mailer.py sits next to app.py
except ImportError:  # file not copied yet: the site still runs, mail is just skipped
    mailer = None

from content import (
    CARE_BASICS,
    HAIR_TYPE_HOME_ALT,
    HAIR_TYPE_HOME_IMAGE,
    HAIR_TYPES,
    KIDS_IMAGES,
    KIDS_NOTES,
    KIDS_SECTIONS,
)
from labels import VALUE_LABELS, field_label, value_label
from quiz import QUESTIONS, VALID, build_profile, get_routine
from store import (
    INQUIRY_TOPICS,
    add_inquiry,
    add_waitlist,
    clean_email,
    validate_inquiry,
)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")

# Set to False to hide the dashed "image goes here" boxes on the quiz page.
app.config["SHOW_IMAGE_SLOTS"] = True

TOTAL = len(QUESTIONS)

# ---------------------------------------------------------------
# Site settings (edit these; no template changes needed)
# ---------------------------------------------------------------
app.config["BRAND_NAME"] = "The Curl Press"
# ONE unified paid product: adult playbooks/routines AND the Kids' Curl Care &
# Low-Tension Styling section in the same bundle (no separate adult vs. kids version).
app.config["BUNDLE_NAME"] = "All-in-One Diagnostic E-Book Bundle"
app.config["BUNDLE_PRICE"] = "$19.99"

# CHECKOUT HOOK. Leave as None while pre-launch: /checkout then sends visitors to the
# waitlist. When you have a payment link or hosted checkout page, set it here (or via
# an environment variable) and every "Get the Bundle" button starts using it. No
# template changes needed. See the /checkout route below for the fuller plan.
app.config["CHECKOUT_URL"] = os.environ.get("CHECKOUT_URL") or None

# Local SQLite file for waitlist emails and inquiries (git-ignored; holds real emails).
app.config["DATABASE"] = os.path.join(app.root_path, "app_data.db")

# Optional hook for forwarding inquiries to a business inbox later. Set it to any
# function that takes one dict (id, name, email, topic, message). The route never
# needs to change. Example:
#     def send_inquiry_email(inquiry): ...   # SMTP or an email API
#     app.config["INQUIRY_NOTIFIER"] = send_inquiry_email
app.config["INQUIRY_NOTIFIER"] = None
app.config["WAITLIST_NOTIFIER"] = None

# EMAIL ROUTING. Waitlist sign-ups and contact messages are forwarded to MAIL_TO via
# mailer.py. Secrets (SMTP_PASSWORD) come ONLY from environment variables. See mailer.py
# for SMTP_*, FORM_ENDPOINT_URL, MAIL_BACKUP_LOG and MAIL_ASYNC. Custom notifiers set
# above replace the default.
app.config["MAIL_TO"] = os.environ.get("MAIL_TO") or getattr(mailer, "DEFAULT_TO", "thecurlpress@gmail.com")

WAITLIST_THANKS = "You're on the list! Thank you. We'll email you when the bundle opens."
INQUIRY_THANKS = "Thank you for writing in. Your message has been received."
GENERIC_ERROR = "Something went wrong on our end. Please try again in a moment."
CHECKOUT_SOON = "Checkout opens soon. Join the waitlist below and we'll email you when the bundle is ready."

# Home page "routine categories". DRAFT: edit the wording in your own voice.
CATEGORIES = [
    {"tag": "Quiz goal", "title": "Moisture & dryness",
     "blurb": "Water-based moisture first, then seal it in, matched to your porosity."},
    {"tag": "Quiz goal", "title": "Breakage & tangles",
     "blurb": "Gentle detangling methods for fine to coarse strands."},
    {"tag": "Quiz goal", "title": "Curl definition",
     "blurb": "Product application and drying habits that support defined curls and coils."},
    {"tag": "Quiz goal", "title": "Shrinkage & stretching",
     "blurb": "Stretching styles, and how to judge length when wet versus dry."},
    {"tag": "Quiz goal", "title": "Routine consistency",
     "blurb": "A realistic wash-day rhythm you can actually keep."},
    {"tag": "Kid hair", "title": "Kids' curl care",
     "blurb": "A simple 3-step routine that keeps hair care calm and doable."},
]


# ---------------------------------------------------------------
# Session helpers
# ---------------------------------------------------------------
def _get_answers():
    raw = session.get("answers")
    return dict(raw) if isinstance(raw, dict) else {}


def _first_unanswered(answers):
    """Index of the first question without a valid answer, or None."""
    for i, q in enumerate(QUESTIONS):
        if answers.get(q["id"]) not in VALID[q["id"]]:
            return i
    return None


def _clamp_step(raw_step, answers):
    """Keep step in range and never ahead of the first unanswered question."""
    try:
        step = int(raw_step)
    except (TypeError, ValueError):
        step = 0
    unanswered = _first_unanswered(answers)
    highest = TOTAL - 1 if unanswered is None else unanswered
    return max(0, min(step, highest))


def _save(answers, step):
    session["answers"] = answers  # reassign so Flask notices the change
    session["step"] = step


def _render_question(answers, step, error=None, status=200):
    q = QUESTIONS[step]
    html = render_template(
        "quiz.html",
        question=q,
        step=step,
        total=TOTAL,
        selected=answers.get(q["id"]),
        is_first=step == 0,
        is_last=step == TOTAL - 1,
        error=error,
    )
    return html, status


# ---------------------------------------------------------------
# Static images (hair types, kids, home hero). Quiz questions have NO images.
# ---------------------------------------------------------------
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp")
# Old/alternate file names still accepted for a given file stem (lower-case).
IMAGE_ALIASES = {"4a-4b-hair-mix": ("4a-4b-mix",)}


def static_file_exists(relpath):
    """True if static/<relpath> exists exactly."""
    full = safe_join(app.static_folder, relpath)  # None if the path tries to escape static/
    return bool(full) and os.path.isfile(full)


def resolve_image(relpath):
    """Return the real static path for an image, or None if it isn't there yet.

    Tries the exact name first. If that's missing it forgives the usual mistakes:
    a different extension (3c-hair.png), different capitalization (3C-Hair.JPG),
    or a doubled extension from hidden file extensions on Windows (3c-hair.jpg.jpg).
    """
    if static_file_exists(relpath):
        return relpath
    folder_rel, name = os.path.split(relpath)
    folder = safe_join(app.static_folder, folder_rel) if folder_rel else app.static_folder
    if not folder or not os.path.isdir(folder):
        return None
    stem = name.lower()
    while os.path.splitext(stem)[1] in IMAGE_EXTS:
        stem = os.path.splitext(stem)[0]
    wanted = {stem, *IMAGE_ALIASES.get(stem, ())}
    for actual in sorted(os.listdir(folder)):
        base = actual.lower()
        while os.path.splitext(base)[1] in IMAGE_EXTS:
            base = os.path.splitext(base)[0]
        if base in wanted and actual.lower() != base:  # must carry an image extension
            return "/".join(p for p in (folder_rel, actual) if p)
    return None


@app.context_processor
def template_helpers():
    return {
        "show_image_slots": app.config["SHOW_IMAGE_SLOTS"],
        "brand": app.config["BRAND_NAME"],
        "checkout_url": app.config["CHECKOUT_URL"],
        "bundle_name": app.config["BUNDLE_NAME"],
        "bundle_price": app.config["BUNDLE_PRICE"],
        "static_file_exists": static_file_exists,
        "resolve_image": resolve_image,
        "current_year": date.today().year,
    }


# ---------------------------------------------------------------
# Routes
# ---------------------------------------------------------------
@app.get("/")
def home():
    return render_template(
        "home.html",
        categories=CATEGORIES,
        hero_image=HAIR_TYPE_HOME_IMAGE,
        hero_alt=HAIR_TYPE_HOME_ALT,
    )


def _render_bundle(error=None, values=None, status=200):
    html = render_template(
        "bundle.html",
        waitlist_error=error,
        waitlist_values=values or {},
        audience_options=list(VALUE_LABELS["audience"].items()),
    )
    return html, status


@app.get("/bundle")
def bundle():
    return _render_bundle()


@app.get("/checkout")
def checkout():
    """Single attachment point for payment. Every "Get the Bundle" button links here.

    Pre-launch (CHECKOUT_URL not set): send the visitor to the waitlist with a note.
    Once CHECKOUT_URL is set: send them to it (a hosted payment link or checkout page).

    LATER, if you build your own checkout page, replace the redirect below with, e.g.:
        return render_template("checkout.html", price=app.config["BUNDLE_PRICE"])
    and add a POST route for your payment provider's webhook to mark orders as paid.
    Keep the buttons pointing at /checkout so nothing else has to change.
    """
    url = app.config["CHECKOUT_URL"]
    if url:
        return redirect(url)
    flash(CHECKOUT_SOON, "checkout")
    return redirect(url_for("bundle", _anchor="waitlist"))


@app.post("/waitlist")
def waitlist():
    form = request.form
    if form.get("website"):  # honeypot filled in: a bot. Look successful, save nothing.
        flash(WAITLIST_THANKS, "waitlist")
        return redirect(url_for("bundle", _anchor="waitlist"))

    email, error = clean_email(form.get("email"))
    audience = (form.get("audience") or "").strip() or None
    if not error and audience is not None and audience not in VALID["audience"]:
        error = "Please choose one of the listed options."
    values = {"email": form.get("email", ""), "audience": audience or ""}
    if error:
        return _render_bundle(error=error, values=values, status=400)

    try:
        # A repeat email is ignored quietly; the visitor sees the same thank-you.
        add_waitlist(app.config["DATABASE"], email, audience)
    except sqlite3.Error:
        app.logger.exception("Could not save waitlist email")
        return _render_bundle(error=GENERIC_ERROR, values=values, status=500)

    _notify("waitlist", {"email": email, "audience": audience})
    flash(WAITLIST_THANKS, "waitlist")
    return redirect(url_for("bundle", _anchor="waitlist"))


# ---------------------------------------------------------------
# Hair types guide
# ---------------------------------------------------------------
@app.get("/hair-types")
def hair_types():
    return render_template("hair_types.html", types=HAIR_TYPES, care_basics=CARE_BASICS)


@app.get("/hair-types/kids")
def hair_types_kids():
    return render_template(
        "hair_types_kids.html", sections=KIDS_SECTIONS, notes=KIDS_NOTES, images=KIDS_IMAGES
    )


# ---------------------------------------------------------------
# Guest inquiry form
# ---------------------------------------------------------------
def _notify(kind, record):
    """Forward a saved record to the inbox (default: mailer.notify -> MAIL_TO).

    Override with app.config["WAITLIST_NOTIFIER"] / ["INQUIRY_NOTIFIER"] (one-dict
    functions). A failure is logged but never shown to the visitor: the record is
    already saved, so they still see the thank-you.
    """
    custom = app.config.get("WAITLIST_NOTIFIER" if kind == "waitlist" else "INQUIRY_NOTIFIER")
    try:
        if custom:
            custom(record)
        elif mailer is not None:
            mailer.notify(kind, record)
        else:
            app.logger.warning("mailer.py not found; %s was saved but not emailed", kind)
    except Exception:
        app.logger.exception("%s notifier failed", kind)


def _notify_inquiry(record):
    _notify("inquiry", record)


def _render_inquiry(errors=None, values=None, status=200):
    html = render_template(
        "inquiry.html", topics=INQUIRY_TOPICS, errors=errors or {}, values=values or {}
    )
    return html, status


@app.get("/inquiry")
def inquiry():
    return _render_inquiry()


@app.post("/inquiry")
def inquiry_submit():
    form = request.form
    if form.get("website"):  # honeypot
        flash(INQUIRY_THANKS, "inquiry")
        return redirect(url_for("inquiry", _anchor="inquiry-form"))

    data, errors = validate_inquiry(form)
    values = {k: form.get(k, "") for k in ("name", "email", "topic", "message")}
    if errors:
        return _render_inquiry(errors=errors, values=values, status=400)

    try:
        inquiry_id = add_inquiry(app.config["DATABASE"], data)
    except sqlite3.Error:
        app.logger.exception("Could not save inquiry")
        return _render_inquiry(errors={"form": GENERIC_ERROR}, values=values, status=500)

    _notify_inquiry({**data, "id": inquiry_id})
    flash(INQUIRY_THANKS, "inquiry")
    return redirect(url_for("inquiry", _anchor="inquiry-form"))


@app.get("/quiz")
def quiz():
    answers = _get_answers()
    step = _clamp_step(session.get("step", 0), answers)
    return _render_question(answers, step)


@app.post("/quiz")
def quiz_submit():
    answers = _get_answers()
    # The form posts which question it showed, so a stale tab can't
    # save an answer onto the wrong question.
    step = _clamp_step(request.form.get("step", session.get("step", 0)), answers)
    q = QUESTIONS[step]
    choice = request.form.get(q["id"])
    valid = choice in VALID[q["id"]]
    action = request.form.get("action", "next")

    if action == "back":
        if valid:  # keep a pick made before pressing Back
            answers[q["id"]] = choice
        _save(answers, max(0, step - 1))
        return redirect(url_for("quiz"))

    if not valid:
        return _render_question(
            answers, step, error="Please pick an answer to continue.", status=400
        )

    answers[q["id"]] = choice

    if step < TOTAL - 1:
        _save(answers, step + 1)
        return redirect(url_for("quiz"))

    # Final question: finish only if nothing earlier is missing.
    missing = _first_unanswered(answers)
    if missing is None:
        _save(answers, step)  # stay on last question so "Edit answers" works
        return redirect(url_for("results"))
    _save(answers, missing)
    return redirect(url_for("quiz"))


@app.post("/quiz/restart")
def restart():
    session.pop("answers", None)
    session.pop("step", None)
    return redirect(url_for("quiz"))


@app.get("/results")
def results():
    answers = _get_answers()
    try:
        profile = build_profile(answers)
    except ValueError:
        return redirect(url_for("quiz"))  # quiz resumes at first unanswered

    summary = [
        {
            "field": field_label(q["id"]),
            "value": value_label(q["id"], answers[q["id"]]),
        }
        for q in QUESTIONS
    ]

    notes = []
    if profile["porosity_assumed"]:
        notes.append(
            "You weren't sure about porosity, so we assumed medium. "
            "Try the float test and retake the quiz."
        )
    if profile["pattern_assumed"]:
        notes.append(
            "Your pattern isn't confirmed, so treat this as a general starting point."
        )

    return render_template(
        "results.html",
        summary=summary,
        tips=get_routine(profile),
        notes=notes,
        is_kid=answers["audience"] == "kid",
        pattern_type=next(
            (t for t in HAIR_TYPES if t["id"] == answers["pattern"].replace("_", "-")), None
        ),
    )


if __name__ == "__main__":
    app.run(debug=True)
    