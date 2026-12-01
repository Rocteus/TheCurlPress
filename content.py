"""
content.py - page copy for the Hair Types guide and the Kids' subpage.

DRAFT: general hair-care education only, no medical claims. Everything here
is a starting point for YOU to review and rewrite in your own voice and
real-life experience before it goes live. Care tips echo the routine tips in
quiz.py so the guide and the quiz result never disagree.
"""

HAIR_TYPES = [
    {
        "id": "3c",
        "name": "3C",
        "tagline": "Springy, tight corkscrews",
        "structure": "Defined, springy curls that wind into tight corkscrews. The pattern is usually easy to see when hair is wet.",
        "shrinkage": "Moderate. Curls spring up as they dry, so hair looks shorter than it measures when stretched.",
        "moisture": "Curls are tight enough that natural scalp oils don't travel the full strand easily, so ends can feel dry, especially on fine strands.",
        "tips": [
            "Apply products to damp hair so curls can clump and define.",
            "Touch hair as little as possible while it dries.",
            "Detangle only when hair is wet with conditioner.",
        ],
    },
    {
        "id": "4a",
        "name": "4A",
        "tagline": "Small, springy S-shaped coils",
        "structure": "Small, S-shaped coils that are often easy to spot when hair is wet and defined.",
        "shrinkage": "Moderate to high. Coils spring up as they dry and hair looks shorter than it really is.",
        "moisture": "Dryness is common, because the tight curves slow moisture on its way down the strand. Water-based moisture followed by a seal tends to help.",
        "tips": [
            "Lead with water-based moisture, then seal it in.",
            "Finger-coiling and twist-outs are common ways to define coils.",
            "Keep handling gentle to protect small coils.",
        ],
    },
    {
        "id": "4b",
        "name": "4B",
        "tagline": "Z-shaped bends, tight and dense",
        "structure": "Sharp, Z-shaped bends rather than a smooth spiral, so the curl pattern is less visible to the eye.",
        "shrinkage": "High. Length can look much shorter than it really is.",
        "moisture": "Moisture needs extra patience, and strands can tangle at the bends. Detangling in sections with conditioner helps.",
        "tips": [
            "Detangle in sections with conditioner, and go slowly.",
            "Give tight bends extra moisture and patience.",
            "Stretching styles like twists or braids can make hair easier to manage.",
        ],
    },
    {
        "id": "4c",
        "name": "4C",
        "tagline": "Very tight coils",
        "structure": "Very tight, densely packed coils with sharp bends. Definition is often hard to see without stretching the hair.",
        "shrinkage": "Often the highest of the patterns. Hair can look far shorter than its true length.",
        "moisture": "Very prone to dryness. Layering moisture and sealing it in helps it last longer.",
        "tips": [
            "Expect shrinkage and plan your styling around it.",
            "Twists and braids can help with length and manageability.",
            "Layer moisture, then seal it in so it lasts.",
        ],
    },
    {
        "id": "mix-4a-4b",
        "name": "4A/4B",
        "tagline": "A mix of S-shaped coils and Z-shaped bends",
        "structure": "Different sections form different shapes: S-shaped coils in some areas and tighter Z-shaped bends in others.",
        "shrinkage": "Varies by section. Tighter areas usually shrink more than looser ones.",
        "moisture": "Needs differ across the head. Tighter bends often want extra moisture and sectioning.",
        "tips": [
            "Treat each section based on how it behaves.",
            "Use lighter definition where coils form S-shapes.",
            "Add extra moisture and smaller sections on tighter Z-shaped bends.",
        ],
    },
]

# Image files for the hair types page (inside static/). Each card shows its file when it
# exists and a dashed placeholder until then. Note 4A is a .png. Update each alt so it
# describes the photo you actually use. Only use images you own or have the rights to use.
HAIR_TYPE_HOME_IMAGE = "img/hair_types/home-page-image.jpg"
HAIR_TYPE_HOME_ALT = "Portrait of a person with healthy, defined textured curls, styled and softly lit"
HAIR_TYPE_IMAGES = {
    "3c": "img/hair_types/3c-hair.jpg",
    "4a": "img/hair_types/4a-hair.png",
    "4b": "img/hair_types/4b-hair.jpg",
    "4c": "img/hair_types/4c-hair.jpg",
    "mix-4a-4b": "img/hair_types/4a-4b-hair-mix.jpg",
}
HAIR_TYPE_ALTS = {
    "3c": "Close view of 3C hair: tight, springy corkscrew curls with plenty of volume",
    "4a": "Close view of 4A hair: small, defined S-shaped coils",
    "4b": "Close view of 4B hair: dense Z-shaped bends and angles with strong shrinkage",
    "4c": "Close view of 4C hair: tightly packed coils with high density and shrinkage",
    "mix-4a-4b": "Close view of a 4A/4B mix: defined coils alongside zig-zag bends in the same head of hair",
}
for _t in HAIR_TYPES:
    _t.setdefault("image", HAIR_TYPE_IMAGES[_t["id"]])
    _t.setdefault("alt", HAIR_TYPE_ALTS[_t["id"]])

CARE_BASICS = [
    {
        "title": "Moisture first, then seal",
        "text": "Start with water-based moisture, then seal it in with a cream or butter so it lasts.",
    },
    {
        "title": "Detangle wet, with conditioner",
        "text": "Use your fingers or a wide-tooth comb, and work in small sections.",
    },
    {
        "title": "Stretch to see true length",
        "text": "Shrinkage hides length. Twists and braids give a better sense of how long your hair really is.",
    },
    {
        "title": "Keep it consistent",
        "text": "One wash day and a short mid-week refresh, on the same days each week, beats a complicated routine you can't keep.",
    },
]

# ---------------------------------------------------------------
# Kids' Curl Patterns subpage
# ---------------------------------------------------------------
KIDS_SECTIONS = [
    {
        "id": "detangling",
        "title": "Gentle detangling",
        "intro": "Detangling is often the hardest part of the day. Slow, wet, and in small sections is the goal.",
        "tips": [
            "Detangle only when hair is wet and coated with conditioner.",
            "Use your fingers or a wide-tooth comb, working in small sections and starting at the ends.",
            "Keep sessions short and take breaks. A show, a song, or a snack can help.",
        ],
    },
    {
        "id": "low-tension",
        "title": "Low-tension styles",
        "intro": "Soft, loose styles are more comfortable for little scalps and hairlines.",
        "tips": [
            "Choose loose twists, braids, or puffs that don't pull at the hairline.",
            "If your child says a style hurts, loosen it or take it down.",
            "Give hair a rest between styles and keep the ends moisturized.",
        ],
    },
    {
        "id": "tear-free",
        "title": "Tear-free wash days",
        "intro": "A calm wash day starts before the water turns on.",
        "tips": [
            "Detangle with conditioner before shampooing so hair isn't tangled when it's wet.",
            "Split hair into a few sections and wash one section at a time.",
            "Keep water off the face with a dry washcloth over the eyes, and consider tear-free products made for kids.",
        ],
    },
    {
        "id": "moisture",
        "title": "Simple moisture routines",
        "intro": "Short and calm beats perfect.",
        "tips": [
            "Keep it to three steps: gentle cleanse, moisturize, low-tension style.",
            "Use water-based moisture first, then seal it in.",
            "Pick one wash day each week so the routine becomes familiar for both of you.",
        ],
    },
]

# Two image slots on the Kids' subpage: static/img/kids/<id>.jpg. A dashed placeholder
# shows until the file exists. Update each "alt" to describe your actual photo.
# PRIVACY: only use photos you own, with a parent or guardian's clear permission for
# any child who appears in them (or photos that don't show a child's face).
KIDS_IMAGES = [
    {
        "id": "gentle-detangling",
        "image": "img/kids/kids-photo-1.jpg",
        "alt": "A child with soft, healthy curls during a calm, gentle hair-care moment",
        "title": "Gentle detangling.",
        "caption": "Small sections, plenty of conditioner, and an unhurried pace make detangling calmer for both of you.",
    },
    {
        "id": "low-tension-styling",
        "image": "img/kids/kids-photo-2.jpg",
        "alt": "A child wearing a loose, comfortable curly style that sits gently at the hairline",
        "title": "Low-tension styling.",
        "caption": "Loose twists and braids that sit comfortably at the hairline are gentler on little scalps.",
    },
]

KIDS_NOTES = [
    "Children's curl patterns can look different from one section to the next and may change as they grow, so treat any pattern label as a starting point.",
    "If you notice scalp irritation, soreness, or hair loss, check with your child's pediatrician or another qualified professional.",


    ]
PRESS_POSTS = [
    {
        "slug": "draft-post-1",
        "status": "draft",  # Flip to "published" when ready to go live
        "title": "[Add Title]",
        "subtitle": "[Add Subtitle]",
        "date": "[Add Date]",
        "category": "[Add Category]",
        "body": "[Paste Article Body Here]",
    },
    {
        "slug": "draft-post-2",
        "status": "draft",
        "title": "[Add Title]",
        "subtitle": "[Add Subtitle]",
        "date": "[Add Date]",
        "category": "[Add Category]",
        "body": "[Paste Article Body Here]",
    },
]