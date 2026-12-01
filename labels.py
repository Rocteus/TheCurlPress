"""
labels.py - display labels for the hair quiz.

quiz.py owns the logic (values like "mix_4a_4b").
This file owns what the user SEES ("4A/4B mix").
Edit the wording here without touching scoring.

Option images are not configured here: drop files in
static/img/options/ named <option_value>.jpg (e.g. 4b.jpg), or
<question_id>_<option_value>.jpg (e.g. porosity_low.jpg) when the same
value appears in several questions. app.py picks them up automatically.

DRAFT: review and rewrite any wording in your own voice.
"""

# Heading shown for each question's row on the results page.
FIELD_LABELS = {
    "audience": "Hair for",
    "pattern": "Curl/coil pattern",
    "porosity": "Porosity",
    "density": "Density",
    "strand": "Strand thickness",
    "goal": "Main goal",
}

# Short, readable label for every answer value, grouped by question id.
VALUE_LABELS = {
    "audience": {
        "adult": "Adult hair",
        "kid": "Kid hair",
    },
    "pattern": {
        "3c": "3C curls",
        "4a": "4A coils",
        "4b": "4B bends",
        "mix_4a_4b": "4A/4B mix",
        "4c": "4C coils",
        "unsure": "Not sure",
    },
    "porosity": {
        "low": "Low",
        "medium": "Medium",
        "high": "High",
        "unsure": "Not sure (assumed medium)",
    },
    "density": {
        "low": "Low",
        "medium": "Medium",
        "high": "High",
    },
    "strand": {
        "fine": "Fine",
        "medium": "Medium",
        "coarse": "Coarse",
    },
    "goal": {
        "dryness": "Dryness / moisture",
        "breakage": "Breakage / tangles",
        "definition": "Curl definition",
        "shrinkage": "Shrinkage / styling",
        "consistency": "Sticking to a routine",
    },
}


def value_label(question_id, value):
    """Readable label for an answer value; falls back to the raw value."""
    return VALUE_LABELS.get(question_id, {}).get(value, str(value))


def field_label(question_id):
    return FIELD_LABELS.get(question_id, question_id.title())