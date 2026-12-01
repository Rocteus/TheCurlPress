"""
Tests for the step-by-step Flask quiz flow, labels, and image slots.

Run:  python test_app.py
"""

import atexit
import itertools
import os
import re
import shutil
import sqlite3
import tempfile
from contextlib import closing, contextmanager

from flask import template_rendered

from app import TOTAL, app
from content import HAIR_TYPES, KIDS_IMAGES
from labels import FIELD_LABELS, VALUE_LABELS, value_label
from quiz import QUESTIONS
from store import INQUIRY_TOPICS

# Tests write to a throwaway database, never to the real app_data.db.
_TMP = tempfile.mkdtemp(prefix="hairquiz_test_")
atexit.register(shutil.rmtree, _TMP, ignore_errors=True)
app.config["DATABASE"] = os.path.join(_TMP, "test.db")

# Mail: synchronous, backed up to a temp file, and never sent over SMTP/HTTP in tests.
BACKUP = os.path.join(_TMP, "mail_backup.jsonl")
os.environ["MAIL_ASYNC"] = "0"
os.environ["MAIL_BACKUP_LOG"] = BACKUP
for _k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "FORM_ENDPOINT_URL", "MAIL_TO"):
    os.environ.pop(_k, None)

ANSWERS = {
    "audience": "adult",
    "pattern": "mix_4a_4b",
    "porosity": "low",
    "density": "high",
    "strand": "fine",
    "goal": "dryness",
}
IDS = [q["id"] for q in QUESTIONS]
LAST = TOTAL - 1


def session_of(client):
    with client.session_transaction() as s:
        return dict(s)


def answer(client, qid, value, **extra):
    return client.post("/quiz", data={qid: value, **extra})


def answer_first(client, n):
    """Answer the first n questions with ANSWERS."""
    for qid in IDS[:n]:
        r = answer(client, qid, ANSWERS[qid])
        assert r.status_code == 302, (qid, r.status_code)


def is_checked(html, value):
    tag = re.search(rf'<input[^>]*value="{re.escape(value)}"[^>]*>', html, re.S)
    return bool(tag) and "checked" in tag.group(0)


# ---------------------------------------------------------------
def test_labels_cover_every_option():
    for q in QUESTIONS:
        assert q["id"] in FIELD_LABELS, f"no field label for {q['id']}"
        for value, _ in q["options"]:
            assert value in VALUE_LABELS[q["id"]], f"no label for {q['id']}/{value}"
    assert value_label("pattern", "mix_4a_4b") == "4A/4B mix"


def test_one_question_at_a_time():
    c = app.test_client()
    r = c.get("/quiz")
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    assert f"Question 1 of {TOTAL}" in html
    assert QUESTIONS[0]["text"] in html
    assert QUESTIONS[1]["text"] not in html  # only the active question
    assert "Back" not in html  # no Back on the first question

    for i, q in enumerate(QUESTIONS):
        r = answer(c, q["id"], ANSWERS[q["id"]])
        assert r.status_code == 302
        if i < LAST:
            assert r.headers["Location"].endswith("/quiz")
            html = c.get("/quiz").get_data(as_text=True)
            assert f"Question {i + 2} of {TOTAL}" in html
            assert QUESTIONS[i + 1]["text"] in html
        else:
            assert r.headers["Location"].endswith("/results")

    html = c.get("/results").get_data(as_text=True)
    assert "4A/4B mix" in html and "mix_4a_4b" not in html
    assert "Your starting routine" in html


def test_last_question_shows_submit_label():
    c = app.test_client()
    answer_first(c, LAST)
    html = c.get("/quiz").get_data(as_text=True)
    assert f"Question {TOTAL} of {TOTAL}" in html
    assert "See my results" in html


def test_validation():
    c = app.test_client()
    r = c.post("/quiz", data={})
    assert r.status_code == 400
    assert "Please pick an answer" in r.get_data(as_text=True)
    assert session_of(c).get("step", 0) == 0

    r = answer(c, "audience", "nope")
    assert r.status_code == 400

    # a value that is valid for a different question is still rejected
    r = answer(c, "audience", "4b")
    assert r.status_code == 400
    assert not session_of(c).get("answers")


def test_back_and_edit_keep_progress():
    c = app.test_client()
    answer_first(c, 3)
    s = session_of(c)
    assert s["step"] == 3 and len(s["answers"]) == 3

    # Back with no pick: moves back, nothing lost
    r = c.post("/quiz", data={"action": "back"})
    assert r.status_code == 302
    s = session_of(c)
    assert s["step"] == 2 and len(s["answers"]) == 3
    html = c.get("/quiz").get_data(as_text=True)
    assert f"Question 3 of {TOTAL}" in html
    assert is_checked(html, "low")  # earlier answer is pre-selected

    # Back again, then change an earlier answer
    c.post("/quiz", data={"action": "back"})
    assert session_of(c)["step"] == 1
    r = answer(c, "pattern", "4c")
    s = session_of(c)
    assert s["answers"]["pattern"] == "4c"
    assert s["answers"]["porosity"] == "low"  # later answer survived
    assert s["step"] == 2

    # Back with a changed pick saves it
    c.post("/quiz", data={"action": "back", "porosity": "high"})
    s = session_of(c)
    assert s["answers"]["porosity"] == "high" and s["step"] == 1

    # Back on the first question stays put
    c.post("/quiz", data={"action": "back"})
    c.post("/quiz", data={"action": "back"})
    assert session_of(c)["step"] == 0


def test_edit_after_completion():
    c = app.test_client()
    answer_first(c, TOTAL)
    assert session_of(c)["step"] == LAST

    html = c.get("/quiz").get_data(as_text=True)  # "Edit my answers" link
    assert f"Question {TOTAL} of {TOTAL}" in html

    # step back to strand (index 4), change it, finish again
    c.post("/quiz", data={"action": "back"})
    answer(c, "strand", "coarse")
    r = answer(c, "goal", "dryness")
    assert r.headers["Location"].endswith("/results")
    html = c.get("/results").get_data(as_text=True)
    assert "Coarse" in html


def test_restart_clears_state():
    c = app.test_client()
    answer_first(c, 3)
    r = c.post("/quiz/restart")
    assert r.status_code == 302 and r.headers["Location"].endswith("/quiz")
    s = session_of(c)
    assert "answers" not in s and "step" not in s
    assert f"Question 1 of {TOTAL}" in c.get("/quiz").get_data(as_text=True)


def test_results_requires_complete_answers():
    c = app.test_client()
    assert c.get("/results").status_code == 302
    answer_first(c, 3)
    r = c.get("/results")
    assert r.status_code == 302 and r.headers["Location"].endswith("/quiz")


def test_stale_and_tampered_step():
    c = app.test_client()
    answer_first(c, 3)  # session step is 3

    # stale tab still showing question 1 posts step=0
    r = answer(c, "audience", "kid", step="0")
    assert r.status_code == 302
    s = session_of(c)
    assert s["answers"]["audience"] == "kid" and s["step"] == 1

    # out-of-range / junk steps are clamped, never an error
    for bad in ("99", "-5", "abc"):
        r = c.post("/quiz", data={"step": bad})
        assert r.status_code == 400, bad  # no answer posted -> friendly error


def test_unsure_paths_show_notes():
    c = app.test_client()
    unsure = dict(ANSWERS, porosity="unsure", pattern="unsure")
    for qid in IDS:
        answer(c, qid, unsure[qid])
    html = c.get("/results").get_data(as_text=True)
    assert "assumed medium" in html and "general starting point" in html


@contextmanager
def temp_static():
    """Point Flask at an empty throwaway static folder for the duration of a test.

    Image tests create and check files here, so they never touch (or depend on)
    the real photos you add to static/img/.
    """
    root = tempfile.mkdtemp(dir=_TMP)
    real = app.static_folder
    app.static_folder = root
    try:
        yield root
    finally:
        app.static_folder = real


def put_image(root, relpath):
    """Create a tiny placeholder file at <root>/<relpath> (relpath uses '/')."""
    path = os.path.join(root, *relpath.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(b"x")


def test_quiz_has_no_images_on_any_question():
    c = app.test_client()
    with temp_static() as root:
        for q in QUESTIONS:  # even with option photos present, the quiz shows none
            for v, _ in q["options"]:
                put_image(root, f"img/options/{v}.jpg")
                put_image(root, f"img/options/{q['id']}_{v}.jpg")
        for i in range(TOTAL):
            html = c.get("/quiz").get_data(as_text=True)
            assert f"Question {i + 1} of" in html
            assert "<img" not in html and "data-image-slot" not in html, i
            assert "option__slot" not in html and "option__img" not in html, i
            assert html.count('class="option option--text"') == len(QUESTIONS[i]["options"])
            assert answer(c, IDS[i], ANSWERS[IDS[i]]).status_code == 302


def test_image_resolver_forgives_common_mistakes():
    import app as app_module

    with temp_static() as root:
        r = app_module.resolve_image
        assert r("img/hair_types/3c-hair.jpg") is None
        put_image(root, "img/hair_types/3c-hair.png")  # wrong extension
        assert r("img/hair_types/3c-hair.jpg") == "img/hair_types/3c-hair.png"
        put_image(root, "img/hair_types/4A-4B-Hair-Mix.JPG")  # capitalization
        assert r("img/hair_types/4a-4b-hair-mix.jpg") == "img/hair_types/4A-4B-Hair-Mix.JPG"
        put_image(root, "img/hair_types/4b-hair.jpg.jpg")  # hidden-extension double .jpg
        assert r("img/hair_types/4b-hair.jpg") == "img/hair_types/4b-hair.jpg.jpg"
        put_image(root, "img/hair_types/4a-hair.png")
        assert r("img/hair_types/4a-hair.png") == "img/hair_types/4a-hair.png"  # exact wins
        assert r("../app.py") is None and r("img/hair_types/4c-hair.jpg") is None
        html = app.test_client().get("/hair-types").get_data(as_text=True)
        assert 'src="/static/img/hair_types/3c-hair.png"' in html
        assert 'src="/static/img/hair_types/4A-4B-Hair-Mix.JPG"' in html
        assert 'data-image-slot="hair_types/4c"' in html  # still-missing one shows a placeholder


NAV_LINKS = (
    'href="/"',
    'href="/quiz"',
    'href="/hair-types"',
    'href="/bundle"',
    'href="/inquiry"',
)


@contextmanager
def captured_templates():
    """Record the name of each top-level template Flask renders."""
    rendered = []

    def record(sender, template, context, **extra):
        rendered.append(template.name)

    template_rendered.connect(record, app)
    try:
        yield rendered
    finally:
        template_rendered.disconnect(record, app)


def test_home_and_bundle_render_their_templates():
    c = app.test_client()
    with captured_templates() as used:
        r = c.get("/")
    assert r.status_code == 200 and used == ["home.html"]
    html = r.get_data(as_text=True)
    assert "Free textured-hair diagnostic" in html  # home hero
    assert 'href="/quiz"' in html and 'href="/bundle"' in html  # CTA + bundle preview

    with captured_templates() as used:
        r = c.get("/bundle")
    assert r.status_code == 200 and used == ["bundle.html"]
    html = r.get_data(as_text=True)
    assert "Free Diagnostic" in html and "E-Book Bundle" in html
    assert "Profile playbooks" in html and "real-life experience" in html
    assert "Wash-day workflows" in html and "Product pairing rules" in html
    assert "Get the Bundle" in html and "<details>" in html

    # quiz and results still use their own templates
    answer_first(c, TOTAL)
    with captured_templates() as used:
        c.get("/quiz")
        c.get("/results")
    assert used == ["quiz.html", "results.html"]


def test_home_page():
    c = app.test_client()
    r = c.get("/")
    html = r.get_data(as_text=True)
    assert r.status_code == 200  # renders home.html, no redirect
    assert "Take the Free Quiz" in html
    assert "How It Works" in html
    for step in (
        "Answer 6 quick questions",
        "Get your tailored starting routine",
        "Unlock the full diagnostic playbook",
    ):
        assert step in html
    assert "E-Book Bundle" in html
    assert "Moisture &amp; dryness" in html  # routine categories render


def test_bundle_page():
    c = app.test_client()
    r = c.get("/bundle")
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    assert "Free Diagnostic" in html and "E-Book Bundle" in html
    assert html.count("<details>") >= 3  # FAQ accordion
    assert "Get the Bundle" in html
    # every purchase button goes through the /checkout hook
    assert html.count('href="/checkout"') >= 2
    assert 'href="#waitlist"' not in html


def test_unified_bundle_and_price():
    c = app.test_client()
    assert app.config["BUNDLE_PRICE"] == "$19.99"
    kids_line = "Kids' Curl Care &amp; Low-Tension Styling"

    html = c.get("/bundle").get_data(as_text=True)
    assert "All-in-One Diagnostic E-Book Bundle" in html  # unified product name
    assert html.count("$19.99") >= 2  # hero price + paid card (+ FAQ)
    assert kids_line in html  # kids' section is part of the same bundle
    assert "Wash-day workflows" in html and "Product pairing rules" in html
    assert "Mom &amp; Kids" not in html  # no separate kids product

    home = c.get("/").get_data(as_text=True)
    assert "$19.99" in home and "All-in-One Diagnostic" in home
    assert kids_line in home and "Mom &amp; Kids" not in home

    kids = c.get("/hair-types/kids").get_data(as_text=True)
    assert "$19.99" in kids and kids_line in kids and "Mom &amp; Kids" not in kids

    # the price is a setting, not hard-coded in the templates
    app.config["BUNDLE_PRICE"] = "$24.99"
    try:
        html = c.get("/bundle").get_data(as_text=True)
        assert "$24.99" in html and "$19.99" not in html
    finally:
        app.config["BUNDLE_PRICE"] = "$19.99"


def test_checkout_hook():
    c = app.test_client()
    assert app.config["CHECKOUT_URL"] is None  # pre-launch default

    # no checkout yet: /checkout sends visitors to the waitlist with a note
    r = c.get("/checkout")
    assert r.status_code == 302 and r.headers["Location"].endswith("/bundle#waitlist")
    html = c.get("/bundle").get_data(as_text=True)
    assert "when the bundle is ready" in html and "alert--info" in html
    assert 'action="/waitlist"' in html  # waitlist stays active
    assert "when the bundle is ready" not in c.get("/bundle").get_data(as_text=True)  # once

    # checkout attached: /checkout forwards to it; buttons themselves don't change
    app.config["CHECKOUT_URL"] = "https://pay.example.com/bundle"
    try:
        r = c.get("/checkout")
        assert r.status_code == 302 and r.headers["Location"] == "https://pay.example.com/bundle"
        html = c.get("/bundle").get_data(as_text=True)
        assert 'href="/checkout"' in html and "pay.example.com" not in html
        assert 'action="/waitlist"' in html  # waitlist still works alongside
    finally:
        app.config["CHECKOUT_URL"] = None


EXPECTED_HAIR_FILES = {
    "3c": "img/hair_types/3c-hair.jpg",
    "4a": "img/hair_types/4a-hair.png",
    "4b": "img/hair_types/4b-hair.jpg",
    "4c": "img/hair_types/4c-hair.jpg",
    "mix-4a-4b": "img/hair_types/4a-4b-hair-mix.jpg",
}


def test_brand_is_the_curl_press():
    c = app.test_client()
    for path in ("/", "/quiz", "/bundle", "/hair-types", "/hair-types/kids", "/inquiry"):
        html = c.get(path).get_data(as_text=True)
        assert "The Curl Press" in html, path
        assert "Your Brand Name" not in html, path
        assert re.search(r"<title>[^<]*The Curl Press", html), path
    assert f"&copy; {__import__('datetime').date.today().year} The Curl Press" in c.get("/").get_data(
        as_text=True
    ) or "© " in c.get("/").get_data(as_text=True)


def test_home_hero_image_above_sample_preview():
    c = app.test_client()
    with temp_static() as root:
        html = c.get("/").get_data(as_text=True)  # placeholder first
        assert 'data-image-slot="home/hero"' in html
        put_image(root, "img/hair_types/home-page-image.jpg")
        html = c.get("/").get_data(as_text=True)
        assert 'src="/static/img/hair_types/home-page-image.jpg"' in html
        assert "media--hero" in html
        assert html.index("media--hero") < html.index("Sample preview")  # photo sits above the card
    css = c.get("/static/css/style.css")
    text = css.get_data(as_text=True)
    css.close()
    assert "border-radius: 18px" in text and "object-position: center 20%" in text


def test_results_pattern_photo_and_missing_mailer():
    import app as app_module

    c = app.test_client()
    with c.session_transaction() as s:
        s["answers"], s["step"] = dict(ANSWERS), LAST  # mix_4a_4b
    with temp_static() as root:
        assert "results__photo" not in c.get("/results").get_data(as_text=True)  # no file yet
        put_image(root, "img/hair_types/4a-4b-hair-mix.jpg")
        html = c.get("/results").get_data(as_text=True)
        assert 'src="/static/img/hair_types/4a-4b-hair-mix.jpg"' in html
    # a missing mailer.py must not break the routes
    real = app_module.mailer
    app_module.mailer = None
    app.logger.disabled = True
    try:
        fresh_db()
        assert c.post("/waitlist", data={"email": "z@example.com"}).status_code == 302
        assert c.post("/inquiry", data=INQUIRY).status_code == 302
    finally:
        app_module.mailer = real
        app.logger.disabled = False


def test_3c_and_mix_img_tags():
    c = app.test_client()
    with temp_static() as root:
        put_image(root, "img/hair_types/3c-hair.jpg")
        put_image(root, "img/hair_types/4a-4b-hair-mix.jpg")
        html = c.get("/hair-types").get_data(as_text=True)
        assert '<img class="media__img" src="/static/img/hair_types/3c-hair.jpg"' in html
        assert '<img class="media__img" src="/static/img/hair_types/4a-4b-hair-mix.jpg"' in html
        assert "4a-4b-mix.jpg" not in html


def test_home_sample_card_below_hero():
    html = app.test_client().get("/").get_data(as_text=True)
    hero_end = html.index("</section>", html.index('class="container hero-photo"'))
    assert html.index("hero-photo__img") < html.index("hero-photo__panel") < hero_end  # photo + panel
    assert "Know your curls" in html[html.index("hero-photo__panel"):hero_end]
    assert html.index('aria-label="Sample result preview"') > hero_end  # card is outside it


def test_kids_exact_files():
    assert [k["image"] for k in KIDS_IMAGES] == ["img/kids/kids-photo-1.jpg", "img/kids/kids-photo-2.jpg"]
    c = app.test_client()
    with temp_static() as root:
        for k in KIDS_IMAGES:
            put_image(root, k["image"])
        html = c.get("/hair-types/kids").get_data(as_text=True)
        for k in KIDS_IMAGES:
            assert f'src="/static/{k["image"]}"' in html and f'alt="{k["alt"]}"' in html


def test_hair_type_image_slots():
    c = app.test_client()
    assert len(HAIR_TYPES) == 5
    with temp_static() as root:
        html = c.get("/hair-types").get_data(as_text=True)
        for t in HAIR_TYPES:  # an image slot for every pattern
            assert t["image"] == EXPECTED_HAIR_FILES[t["id"]]
            assert len(t["alt"]) > 25  # descriptive alt text
            assert f'data-image-slot="hair_types/{t["id"]}"' in html, t["id"]
            assert f"<code>{t['image']}</code>" in html  # shows the filename to add
        assert html.count('class="media media--empty media--wide type-card__media"') == 5

        for t in HAIR_TYPES:  # every exact file name is wired through url_for
            put_image(root, t["image"])
        html = c.get("/hair-types").get_data(as_text=True)
        for t in HAIR_TYPES:
            assert f'<img class="media__img" src="/static/{t["image"]}"' in html, t["id"]
            assert f'alt="{t["alt"]}"' in html
            assert f'data-image-slot="hair_types/{t["id"]}"' not in html
        assert "/static/img/hair_types/4a-hair.png" in html
        r = c.get("/static/img/hair_types/3c-hair.jpg")
        assert r.status_code == 200
        r.close()


def test_kids_image_slots():
    c = app.test_client()
    assert len(KIDS_IMAGES) == 2 and KIDS_IMAGES[0]["id"] != KIDS_IMAGES[1]["id"]
    with temp_static() as root:
        html = c.get("/hair-types/kids").get_data(as_text=True)
        for k in KIDS_IMAGES:
            assert k["image"].startswith("img/kids/")
            assert f'data-image-slot="kids/{k["id"]}"' in html, k["id"]
            assert f"<code>{k['image']}</code>" in html
            assert k["caption"] in html  # warm, informative caption always shows
        assert html.count("<figcaption>") == 2

        put_image(root, KIDS_IMAGES[0]["image"])
        html = c.get("/hair-types/kids").get_data(as_text=True)
        assert f'<img class="media__img" src="/static/{KIDS_IMAGES[0]["image"]}"' in html
        assert f'data-image-slot="kids/{KIDS_IMAGES[0]["id"]}"' not in html
        assert f'data-image-slot="kids/{KIDS_IMAGES[1]["id"]}"' in html  # other still falls back
        assert KIDS_IMAGES[0]["caption"] in html and KIDS_IMAGES[1]["caption"] in html


def test_image_slots_can_be_hidden():
    c = app.test_client()
    app.config["SHOW_IMAGE_SLOTS"] = False
    try:
        with temp_static():
            for path in ("/hair-types", "/hair-types/kids"):
                html = c.get(path).get_data(as_text=True)
                assert "data-image-slot" not in html, path
    finally:
        app.config["SHOW_IMAGE_SLOTS"] = True


def test_shared_shell_on_every_page():
    c = app.test_client()
    answer_first(c, TOTAL)  # so /results is reachable
    for path in ("/", "/quiz", "/results", "/bundle", "/hair-types", "/hair-types/kids", "/inquiry"):
        r = c.get(path)
        html = r.get_data(as_text=True)
        assert r.status_code == 200, path
        for link in NAV_LINKS:
            assert link in html, (path, link)
        assert "css/style.css" in html, path
        assert "Playfair+Display" in html and "Plus+Jakarta+Sans" in html, path
        low = html.lower()
        assert "not medical advice" in low and "affiliate" in low, path


def test_results_bundle_cta():
    c = app.test_client()
    answer_first(c, TOTAL)
    html = c.get("/results").get_data(as_text=True)
    routine = html.index("Your starting routine")
    cta = html.index('data-slot="bundle-cta"')
    assert routine < cta  # CTA sits below the routine
    cta_html = html[cta:]
    assert 'href="/bundle"' in cta_html  # "See what is inside"
    assert 'href="/checkout"' in cta_html  # purchase goes through the checkout hook
    assert "wash-day workflows" in cta_html.lower()
    assert "product pairing rules" in cta_html.lower()
    assert "styling techniques" in cta_html.lower()
    assert "4A/4B mix" in cta_html  # reflects the user's profile tags
    assert "$19.99" in cta_html and "All-in-One Diagnostic" in cta_html
    assert "Kids' Curl Care &amp; Low-Tension Styling" in cta_html

    # one unified bundle: a kid profile sees the same offer, no separate kids version
    k = app.test_client()
    for qid in IDS:
        answer(k, qid, dict(ANSWERS, audience="kid")[qid])
    kid_cta = k.get("/results").get_data(as_text=True)
    kid_cta = kid_cta[kid_cta.index('data-slot="bundle-cta"'):]
    assert "$19.99" in kid_cta and "Kids' Curl Care &amp; Low-Tension Styling" in kid_cta
    assert "Mom &amp; Kids" not in kid_cta and "Mom &amp; Kids" not in cta_html


def test_stylesheet_served_with_palette():
    c = app.test_client()
    r = c.get("/static/css/style.css")
    assert r.status_code == 200
    css = r.get_data(as_text=True).upper()
    r.close()
    for color in ("#FFF9FB", "#FFFFFF", "#23161C", "#66555E", "#F3DCE6",
                  "#D63384", "#E0488B", "#C59B27"):
        assert color in css, color


# ---------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------
def fresh_db():
    path = app.config["DATABASE"]
    if os.path.exists(path):
        os.remove(path)


def db_rows(sql, params=()):
    path = app.config["DATABASE"]
    if not os.path.exists(path):
        return []
    with closing(sqlite3.connect(path)) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(sql, params)]


# ---------------------------------------------------------------
# Hair types guide
# ---------------------------------------------------------------
def test_hair_types_pages():
    c = app.test_client()

    with captured_templates() as used:
        r = c.get("/hair-types")
    assert r.status_code == 200 and used == ["hair_types.html"]
    html = r.get_data(as_text=True)
    for name in ("3C", "4A", "4B", "4C", "4A/4B"):
        assert f'<span class="type-card__badge">{name}</span>' in html, name
    for term in ("Curl structure", "Shrinkage", "Moisture retention", "Everyday care"):
        assert term in html, term
    assert 'href="/hair-types/kids"' in html  # link to the kids subpage
    assert 'href="/quiz"' in html and "Take the Free Quiz" in html  # quiz CTA

    with captured_templates() as used:
        r = c.get("/hair-types/kids")
    assert r.status_code == 200 and used == ["hair_types_kids.html"]
    html = r.get_data(as_text=True)
    assert 'aria-label="Breadcrumb"' in html
    assert '<a href="/hair-types">Hair Types</a>' in html  # breadcrumb: Hair Types > Kids' Hair
    assert "Kids' Hair" in html
    low = html.lower()
    for term in ("gentle detangling", "low-tension", "tear-free", "moisture"):
        assert term in low, term
    assert 'href="/quiz"' in html and 'href="/bundle"' in html
    # the nav keeps "Hair Types" highlighted on the subpage
    assert '<a href="/hair-types" aria-current="page">Hair Types</a>' in html


# ---------------------------------------------------------------
# Email waitlist
# ---------------------------------------------------------------
def test_waitlist_valid_and_duplicate():
    fresh_db()
    c = app.test_client()
    html = c.get("/bundle").get_data(as_text=True)
    assert 'action="/waitlist"' in html
    assert 'name="email"' in html and 'name="audience"' in html

    r = c.post("/waitlist", data={"email": "  Jane@Example.com ", "audience": "kid"})
    assert r.status_code == 302 and r.headers["Location"].endswith("/bundle#waitlist")
    html = c.get("/bundle").get_data(as_text=True)
    assert "on the list" in html  # warm confirmation on /bundle
    assert 'action="/waitlist"' not in html  # form is swapped for the thank-you
    rows = db_rows("SELECT * FROM waitlist")
    assert len(rows) == 1
    assert rows[0]["email"] == "jane@example.com"  # trimmed and lowercased
    assert rows[0]["audience"] == "kid" and rows[0]["created_at"]
    assert "on the list" not in c.get("/bundle").get_data(as_text=True)  # shown once

    # duplicate (any case) is ignored cleanly; visitor still sees the thank-you
    r = c.post("/waitlist", data={"email": "JANE@example.com", "audience": "adult"})
    assert r.status_code == 302
    assert "on the list" in c.get("/bundle").get_data(as_text=True)
    rows = db_rows("SELECT * FROM waitlist")
    assert len(rows) == 1 and rows[0]["audience"] == "kid"  # first entry kept

    # the audience tag is optional
    c.post("/waitlist", data={"email": "no.tag@example.com"})
    row = db_rows("SELECT * FROM waitlist WHERE email = ?", ("no.tag@example.com",))[0]
    assert row["audience"] is None


def test_waitlist_validation():
    fresh_db()
    c = app.test_client()

    with captured_templates() as used:
        r = c.post("/waitlist", data={"email": "not-an-email"})
    assert r.status_code == 400 and used == ["bundle.html"]
    html = r.get_data(as_text=True)
    assert "valid email" in html
    assert 'value="not-an-email"' in html  # what they typed is kept
    assert 'action="/waitlist"' in html  # form stays so they can fix it

    r = c.post("/waitlist", data={})
    assert r.status_code == 400 and "enter your email" in r.get_data(as_text=True)

    for bad in ("", "   ", "a@b", "two@@example.com", "x y@example.com", "a" * 250 + "@example.com"):
        assert c.post("/waitlist", data={"email": bad}).status_code == 400, bad

    r = c.post("/waitlist", data={"email": "ok@example.com", "audience": "nope"})
    assert r.status_code == 400
    assert db_rows("SELECT * FROM waitlist") == []  # nothing saved

    assert c.get("/waitlist").status_code == 405  # POST only


def test_waitlist_honeypot():
    fresh_db()
    c = app.test_client()
    r = c.post("/waitlist", data={"email": "bot@example.com", "website": "http://spam.test"})
    assert r.status_code == 302  # looks successful to the bot
    assert db_rows("SELECT * FROM waitlist") == []


# ---------------------------------------------------------------
# Guest inquiry form
# ---------------------------------------------------------------
INQUIRY = {
    "name": "Ada",
    "email": "Ada@Example.com",
    "topic": "idea",
    "message": "Could you cover 4C wash days?",
}


def test_inquiry_form_renders():
    c = app.test_client()
    with captured_templates() as used:
        r = c.get("/inquiry")
    assert r.status_code == 200 and used == ["inquiry.html"]
    html = r.get_data(as_text=True)
    assert 'action="/inquiry"' in html
    for field in ('name="name"', 'name="email"', 'name="topic"', 'name="message"'):
        assert field in html, field
    for label in ("Question", "Idea", "Comment", "Brand / Partnership"):
        assert label in html, label


def test_inquiry_valid_submission():
    fresh_db()
    c = app.test_client()
    r = c.post("/inquiry", data=INQUIRY)
    assert r.status_code == 302 and r.headers["Location"].endswith("/inquiry#inquiry-form")
    html = c.get("/inquiry").get_data(as_text=True)
    assert "Thank you" in html
    assert 'name="message"' not in html  # form swapped for the success state
    rows = db_rows("SELECT * FROM inquiries")
    assert len(rows) == 1
    assert rows[0]["name"] == "Ada" and rows[0]["email"] == "ada@example.com"
    assert rows[0]["topic"] == "idea" and rows[0]["message"] == INQUIRY["message"]
    assert rows[0]["created_at"]

    # name is optional
    no_name = {k: v for k, v in INQUIRY.items() if k != "name"}
    assert c.post("/inquiry", data=no_name).status_code == 302
    assert db_rows("SELECT * FROM inquiries ORDER BY id")[1]["name"] is None

    # every topic in the dropdown is accepted
    for value, _ in INQUIRY_TOPICS:
        assert c.post("/inquiry", data=dict(INQUIRY, topic=value)).status_code == 302, value
    assert len(db_rows("SELECT * FROM inquiries")) == 2 + len(INQUIRY_TOPICS)


def test_inquiry_validation():
    fresh_db()
    c = app.test_client()
    cases = {
        "missing email": (dict(INQUIRY, email=""), "enter your email"),
        "bad email": (dict(INQUIRY, email="nope"), "valid email"),
        "blank message": (dict(INQUIRY, message="   "), "write a message"),
        "missing topic": (dict(INQUIRY, topic=""), "choose a topic"),
        "bad topic": (dict(INQUIRY, topic="spam"), "choose a topic"),
        "long message": (dict(INQUIRY, message="x" * 2001), "under 2000"),
        "long name": (dict(INQUIRY, name="n" * 101), "under 100"),
    }
    for label, (data, expected) in cases.items():
        with captured_templates() as used:
            r = c.post("/inquiry", data=data)
        assert r.status_code == 400 and used == ["inquiry.html"], label
        assert expected in r.get_data(as_text=True), label
    assert db_rows("SELECT * FROM inquiries") == []  # nothing saved

    # what they typed is kept, and user text is escaped
    r = c.post(
        "/inquiry",
        data=dict(INQUIRY, email="nope", message="<script>alert(1)</script> hello"),
    )
    html = r.get_data(as_text=True)
    assert r.status_code == 400
    assert "<script>alert(1)</script>" not in html and "&lt;script&gt;" in html
    assert 'value="Ada"' in html and 'value="nope"' in html
    assert '<option value="idea" selected>' in html


def test_inquiry_honeypot():
    fresh_db()
    c = app.test_client()
    r = c.post("/inquiry", data=dict(INQUIRY, website="http://spam.test"))
    assert r.status_code == 302
    assert db_rows("SELECT * FROM inquiries") == []


def test_inquiry_notifier_hook():
    fresh_db()
    c = app.test_client()
    calls = []
    app.config["INQUIRY_NOTIFIER"] = calls.append
    try:
        assert c.post("/inquiry", data=INQUIRY).status_code == 302
        rows = db_rows("SELECT * FROM inquiries")
        assert len(calls) == 1
        assert calls[0]["id"] == rows[0]["id"] and calls[0]["email"] == "ada@example.com"
        assert calls[0]["topic"] == "idea" and calls[0]["message"] == INQUIRY["message"]

        c.post("/inquiry", data=dict(INQUIRY, email="nope"))  # invalid: no notification
        assert len(calls) == 1

        def boom(record):
            raise RuntimeError("smtp down")

        # a failing notifier must not break the visitor's success
        app.config["INQUIRY_NOTIFIER"] = boom
        app.logger.disabled = True
        assert c.post("/inquiry", data=INQUIRY).status_code == 302
        assert len(db_rows("SELECT * FROM inquiries")) == 2
    finally:
        app.config["INQUIRY_NOTIFIER"] = None
        app.logger.disabled = False


def _backup_lines():
    import json

    if not os.path.exists(BACKUP):
        return []
    with open(BACKUP, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def test_mail_routing_defaults_and_backup():
    import mailer

    assert mailer.DEFAULT_TO == "thecurlpress@gmail.com"
    assert app.config["MAIL_TO"] == "thecurlpress@gmail.com"
    if os.path.exists(BACKUP):
        os.remove(BACKUP)
    fresh_db()
    c = app.test_client()
    assert c.post("/waitlist", data={"email": "list@example.com", "audience": "kid"}).status_code == 302
    assert c.post("/inquiry", data=INQUIRY).status_code == 302
    lines = _backup_lines()
    assert [l["kind"] for l in lines] == ["waitlist", "inquiry"]
    assert lines[0]["email"] == "list@example.com" and lines[0]["audience"] == "kid"
    assert lines[1]["message"] == INQUIRY["message"]
    # invalid and honeypot submissions are not forwarded
    c.post("/waitlist", data={"email": "nope"})
    c.post("/waitlist", data={"email": "bot@example.com", "website": "x"})
    assert len(_backup_lines()) == 2


def test_mail_smtp_and_endpoint_hooks():
    import mailer

    sent = []

    class FakeSMTP:
        def __init__(self, host, port, timeout=None):
            sent.append(("connect", host, port))

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def starttls(self):
            sent.append(("starttls",))

        def login(self, u, p):
            sent.append(("login", u))

        def send_message(self, msg):
            sent.append(("msg", msg["To"], msg["Subject"], msg["Reply-To"]))

    posts = []

    class FakeResp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    real_smtp, real_open = mailer.smtplib.SMTP, mailer.urllib.request.urlopen
    mailer.smtplib.SMTP = FakeSMTP
    mailer.urllib.request.urlopen = lambda req, timeout=None: (posts.append(req), FakeResp())[1]
    env = {
        "SMTP_HOST": "smtp.gmail.com", "SMTP_PORT": "587", "SMTP_USER": "thecurlpress@gmail.com",
        "SMTP_PASSWORD": "app-pass", "FORM_ENDPOINT_URL": "https://forms.example.com/x",
    }
    os.environ.update(env)
    try:
        mailer.deliver("waitlist", {"email": "a@example.com", "audience": None})
        assert ("connect", "smtp.gmail.com", 587) in sent and ("starttls",) in sent
        assert ("login", "thecurlpress@gmail.com") in sent
        msg = [s for s in sent if s[0] == "msg"][0]
        assert msg[1] == "thecurlpress@gmail.com" and "sign-up" in msg[2] and msg[3] == "a@example.com"
        assert len(posts) == 1 and posts[0].full_url == "https://forms.example.com/x"

        # a failing channel must not raise or block the others
        def boom(*a, **k):
            raise OSError("down")

        mailer.smtplib.SMTP = boom
        posts.clear()
        app.logger.disabled = mailer.log.disabled = True
        mailer.deliver("inquiry", {"name": "", "email": "b@example.com", "topic": "idea", "message": "hi"})
        assert len(posts) == 1

        os.environ["FORM_ENDPOINT_URL"] = "file:///etc/passwd"  # only http(s) allowed
        posts.clear()
        mailer.deliver("inquiry", {"email": "b@example.com", "topic": "idea", "message": "hi"})
        assert posts == []
    finally:
        mailer.smtplib.SMTP, mailer.urllib.request.urlopen = real_smtp, real_open
        for k in env:
            os.environ.pop(k, None)
        app.logger.disabled = mailer.log.disabled = False


def test_storage_failure_is_friendly():
    good = app.config["DATABASE"]
    app.config["DATABASE"] = os.path.join(_TMP, "missing_dir", "x.db")
    app.logger.disabled = True
    try:
        c = app.test_client()
        r = c.post("/waitlist", data={"email": "ok@example.com"})
        assert r.status_code == 500 and "Something went wrong" in r.get_data(as_text=True)
        r = c.post("/inquiry", data=INQUIRY)
        assert r.status_code == 500 and "Something went wrong" in r.get_data(as_text=True)
    finally:
        app.config["DATABASE"] = good
        app.logger.disabled = False


def test_every_combination_renders():
    c = app.test_client()
    opts = [[v for v, _ in q["options"]] for q in QUESTIONS]
    count = 0
    for combo in itertools.product(*opts):
        with c.session_transaction() as s:
            s["answers"] = dict(zip(IDS, combo))
            s["step"] = LAST
        r = c.get("/results")
        assert r.status_code == 200, combo
        count += 1
    return count


if __name__ == "__main__":
    test_labels_cover_every_option()
    test_one_question_at_a_time()
    test_last_question_shows_submit_label()
    test_validation()
    test_back_and_edit_keep_progress()
    test_edit_after_completion()
    test_restart_clears_state()
    test_results_requires_complete_answers()
    test_stale_and_tampered_step()
    test_unsure_paths_show_notes()
    test_quiz_has_no_images_on_any_question()
    test_image_resolver_forgives_common_mistakes()
    test_hair_types_pages()
    test_waitlist_valid_and_duplicate()
    test_waitlist_validation()
    test_waitlist_honeypot()
    test_inquiry_form_renders()
    test_inquiry_valid_submission()
    test_inquiry_validation()
    test_inquiry_honeypot()
    test_inquiry_notifier_hook()
    test_mail_routing_defaults_and_backup()
    test_mail_smtp_and_endpoint_hooks()
    test_brand_is_the_curl_press()
    test_home_hero_image_above_sample_preview()
    test_3c_and_mix_img_tags()
    test_home_sample_card_below_hero()
    test_kids_exact_files()
    test_results_pattern_photo_and_missing_mailer()
    test_storage_failure_is_friendly()
    test_home_and_bundle_render_their_templates()
    test_home_page()
    test_bundle_page()
    test_unified_bundle_and_price()
    test_checkout_hook()
    test_hair_type_image_slots()
    test_kids_image_slots()
    test_image_slots_can_be_hidden()
    test_shared_shell_on_every_page()
    test_results_bundle_cta()
    test_stylesheet_served_with_palette()
    n = test_every_combination_renders()
    print(f"All Flask tests passed ({n} result pages rendered).")