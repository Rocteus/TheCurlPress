"""
Hair Diagnostic Quiz - Slice 1 (plain Python, no Flask yet)

DRAFT: All routine text below is placeholder guidance for YOU to review,
edit, and replace with your own real-life experience before anything goes live.
No medical claims. This is general hair-care guidance only.

Run it:
    python quiz.py            -> interactive quiz in the terminal
    python quiz.py --test     -> run built-in tests
    python quiz.py --demo     -> print a sample result
"""

import sys

# ---------------------------------------------------------------
# 1. QUESTIONS
# Each option is (value, label). The value is what the scorer uses.
# ---------------------------------------------------------------
QUESTIONS = [
    {
        "id": "audience",
        "text": "Whose hair is this routine for?",
        "options": [
            ("adult", "Me (adult hair)"),
            ("kid", "My child (kid hair)"),
        ],
    },
    {
        "id": "pattern",
        "text": "Which best describes the curl/coil pattern?",
        "options": [
            ("3c", "Defined springy curls / tight corkscrews (3C)"),
            ("4a", "Small, S-shaped coils (4A)"),
            ("4b", "Z-shaped bends, tight and dense (4B)"),
            ("mix_4a_4b", "Mix of 4A and 4B coils/bends"),
            ("4c", "Very tight coils, high shrinkage (4C)"),
            ("unsure", "Not sure"),
        ],
    },
    {
        "id": "porosity",
        "text": "Float test: clean strand in a glass of water for ~3 minutes. What happened?",
        "options": [
            ("low", "It floated (low porosity)"),
            ("medium", "It slowly sank (medium porosity)"),
            ("high", "It sank fast (high porosity)"),
            ("unsure", "Haven't tried / not sure"),
        ],
    },
    {
        "id": "density",
        "text": "Gather your hair into a ponytail. How thick does it feel?",
        "options": [
            ("low", "Thin ponytail (low density)"),
            ("medium", "Average ponytail (medium density)"),
            ("high", "Very thick ponytail (high density)"),
        ],
    },
    {
        "id": "strand",
        "text": "Hold one strand next to a sewing thread. How does it compare?",
        "options": [
            ("fine", "Thinner than the thread (fine)"),
            ("medium", "About the same (medium)"),
            ("coarse", "Thicker than the thread (coarse)"),
        ],
    },
    {
        "id": "goal",
        "text": "What is your biggest struggle right now?",
        "options": [
            ("dryness", "Dryness / hair won't hold moisture"),
            ("breakage", "Breakage / tangles"),
            ("definition", "Curls or coils won't define"),
            ("shrinkage", "Shrinkage / hard to style"),
            ("consistency", "I can't stick to a routine"),
        ],
    },
]

VALID = {q["id"]: {v for v, _ in q["options"]} for q in QUESTIONS}


# ---------------------------------------------------------------
# 2. VALIDATION
# ---------------------------------------------------------------
def validate_answers(answers):
    """Raise ValueError if answers are missing or invalid."""
    for qid, allowed in VALID.items():
        if qid not in answers:
            raise ValueError(f"Missing answer: {qid}")
        if answers[qid] not in allowed:
            raise ValueError(f"Invalid answer for {qid}: {answers[qid]!r}")


# ---------------------------------------------------------------
# 3. SCORING / PROFILE
# Rule-based: no AI, no fake precision. Each answer adds routine
# "tags". Tags map to routine tips below.
# ---------------------------------------------------------------
def build_profile(answers):
    """Turn answers into a profile dict with a list of tags."""
    validate_answers(answers)
    tags = []

    # audience
    tags.append("kid_simple" if answers["audience"] == "kid" else "adult_full")

    # porosity (treat 'unsure' as medium, and flag it)
    por = answers["porosity"]
    porosity_unsure = por == "unsure"
    if por == "unsure":
        por = "medium"
    tags.append(f"porosity_{por}")

    # density
    tags.append(f"density_{answers['density']}")

    # strand thickness
    tags.append(f"strand_{answers['strand']}")

    # pattern (unsure gets a gentle default)
    pattern = answers["pattern"]
    pattern_unsure = pattern == "unsure"
    tags.append("pattern_unsure" if pattern_unsure else f"pattern_{pattern}")

    # main goal
    tags.append(f"goal_{answers['goal']}")

    return {
        "answers": dict(answers),
        "tags": tags,
        "porosity_assumed": porosity_unsure,
        "pattern_assumed": pattern_unsure,
    }


# ---------------------------------------------------------------
# 4. ROUTINE MAPPING (DRAFT TEXT - EDIT IN YOUR OWN VOICE)
# ---------------------------------------------------------------
TIPS = {
    "kid_simple": "Keep it to 3 steps: gentle cleanse, moisturize, low-tension style. Short and calm beats perfect.",
    "adult_full": "Build a simple wash-day flow: cleanse, condition, leave-in, seal/style. Add extras only once the basics are steady.",
    "porosity_low": "Low porosity: lighter products, apply to damp hair, and use gentle warmth to help products absorb.",
    "porosity_medium": "Medium porosity: a balanced routine usually works. Adjust based on how your hair feels after 2-3 days.",
    "porosity_high": "High porosity: layer moisture and seal it in with a cream or butter so it lasts longer.",
    "density_low": "Lower density: avoid overloading with heavy product; start with small amounts.",
    "density_medium": "Medium density: section into 4 parts for even product distribution.",
    "density_high": "High density: section into smaller parts so product reaches every strand and detangling is easier.",
    "strand_fine": "Fine strands: go lightweight and be gentle when detangling.",
    "strand_medium": "Medium strands: most standard products should work; adjust to how it feels.",
    "strand_coarse": "Coarse strands: richer creams and butters often work well.",
    "pattern_3c": "3C: focus on definition with products applied to damp hair and minimal touching while it dries.",
    "pattern_mix_4a_4b": "4A/4B mix: treat sections based on how they behave—use lighter definition where coils form S-shapes and extra moisture/sectioning on tighter 4B bends.",
    "pattern_4a": "4A: moisture plus gentle definition; finger-coiling or twist-outs are common styles.",
    "pattern_4b": "4B: tight bends need extra moisture and patience; detangle in sections with conditioner.",
    "pattern_4c": "4C: expect shrinkage; stretching styles (twists, braids) can help with length and manageability.",
    "pattern_unsure": "Pattern not confirmed: treat your routine as a test. Note what works for 2-3 weeks.",
    "goal_dryness": "Goal - dryness: prioritize water-based moisture first, then seal.",
    "goal_breakage": "Goal - breakage: detangle only when hair is wet with conditioner, using fingers or a wide-tooth comb.",
    "goal_definition": "Goal - definition: apply products to soaking-wet hair in small sections.",
    "goal_shrinkage": "Goal - shrinkage: try stretching styles like twists or braids, and don't judge length when wet vs dry.",
    "goal_consistency": "Goal - consistency: pick one wash day and one 10-minute mid-week refresh. Same day each week.",
}

# Tag order controls the order tips appear in the result.
TIP_ORDER = ["audience", "goal", "porosity", "density", "strand", "pattern"]


PREFIX_MAP = {
    "audience": ["kid_", "adult_"],
    "goal": ["goal_"],
    "porosity": ["porosity_"],
    "density": ["density_"],
    "strand": ["strand_"],
    "pattern": ["pattern_"],
}


def get_routine(profile):
    """Return an ordered list of tip strings for a profile."""
    tags = profile["tags"]
    ordered = []
    for group in TIP_ORDER:
        for prefix in PREFIX_MAP.get(group, []):
            for t in tags:
                if t.startswith(prefix):
                    ordered.append(TIPS[t])
    return ordered


def format_result(profile):
    """Human-readable result text."""
    a = profile["answers"]
    lines = []
    lines.append("YOUR HAIR PROFILE")
    lines.append(f"  For: {a['audience']} | Pattern: {a['pattern']} | Porosity: {a['porosity']}")
    lines.append(f"  Density: {a['density']} | Strand: {a['strand']} | Goal: {a['goal']}")
    lines.append("")
    lines.append("YOUR STARTING ROUTINE")
    for i, tip in enumerate(get_routine(profile), 1):
        lines.append(f"  {i}. {tip}")
    notes = []
    if profile["porosity_assumed"]:
        notes.append("Porosity unknown: we assumed medium. Try the float test and retake.")
    if profile["pattern_assumed"]:
        notes.append("Pattern unknown: results are a general starting point.")
    if notes:
        lines.append("")
        lines.append("NOTES")
        for n in notes:
            lines.append(f"  - {n}")
    return "\n".join(lines)


# ---------------------------------------------------------------
# 5. TERMINAL RUNNER (so you can test without Flask)
# ---------------------------------------------------------------
def run_interactive():
    answers = {}
    for q in QUESTIONS:
        print(f"\n{q['text']}")
        for i, (_, label) in enumerate(q["options"], 1):
            print(f"  {i}. {label}")
        while True:
            raw = input("Pick a number: ").strip()
            if raw.isdigit() and 1 <= int(raw) <= len(q["options"]):
                answers[q["id"]] = q["options"][int(raw) - 1][0]
                break
            print("Please enter a valid number.")
    print("\n" + format_result(build_profile(answers)))


# ---------------------------------------------------------------
# 6. TESTS
# ---------------------------------------------------------------
SAMPLE = {
    "audience": "adult",
    "pattern": "4b",
    "porosity": "low",
    "density": "high",
    "strand": "fine",
    "goal": "dryness",
}


def run_tests():
    # valid profile builds
    p = build_profile(SAMPLE)
    assert "adult_full" in p["tags"]
    assert "porosity_low" in p["tags"]
    assert "pattern_4b" in p["tags"]
    assert p["porosity_assumed"] is False

    # unsure porosity falls back to medium and is flagged
    s = dict(SAMPLE, porosity="unsure")
    p2 = build_profile(s)
    assert "porosity_medium" in p2["tags"] and p2["porosity_assumed"] is True

    # unsure pattern is flagged
    p3 = build_profile(dict(SAMPLE, pattern="unsure"))
    assert "pattern_unsure" in p3["tags"] and p3["pattern_assumed"] is True

    # kid path
    p4 = build_profile(dict(SAMPLE, audience="kid"))
    assert "kid_simple" in p4["tags"]

    # missing / invalid answers raise errors
    for bad in [{}, dict(SAMPLE, goal="nope")]:
        try:
            build_profile(bad)
            raise AssertionError("should have raised")
        except ValueError:
            pass

    # every possible tag has a tip (no KeyError anywhere)
    import itertools
    keys = [q["id"] for q in QUESTIONS]
    opts = [[v for v, _ in q["options"]] for q in QUESTIONS]
    count = 0
    for combo in itertools.product(*opts):
        prof = build_profile(dict(zip(keys, combo)))
        assert len(get_routine(prof)) >= 6
        count += 1
    print(f"All tests passed ({count} answer combinations checked).")


if __name__ == "__main__":
    if "--test" in sys.argv:
        run_tests()
    elif "--demo" in sys.argv:
        print(format_result(build_profile(SAMPLE)))
    else:
        run_interactive()
