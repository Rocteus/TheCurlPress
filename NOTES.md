# Hair Care Brand & Diagnostic Ecosystem Blueprint

## 1. Core Vision & Goals
- **Primary Mission:** [e.g., Diagnostic, realistic textured hair care grounded in lived experience—no fluff or generic advice]
- **Short-Term Milestones:** [e.g., Finalize diagnostic quiz + Flask app, finish e-book draft, launch lead-capture funnel]
- **Long-Term Roadmap:** [e.g., Digital guides -> physical hair-care line / styling tools / community]

## 2. Target Market & Audience Segments
- **Segment A (Adults):** People with 3C–4C textured hair struggling with dryness, shrinkage, breakage, or inconsistent routines
- **Segment B (Parents / Kids):** Caregivers looking for low-tension, tear-free, simple 3-step wash-day routines for kids' textured hair
- **Key Pain Points:** Product overload, not knowing their porosity/density, harsh styling damage, conflicting internet advice

## 3. Ecosystem Funnel (How Everything Connects)
1. **Top of Funnel (Content / TikTok / Blog):** Real-life hair care breakdowns, styling demos, and diagnostic education
2. **Interactive Entry (`quiz.py` + Flask App):** 6-question diagnostic quiz identifying pattern, porosity, density, strand thickness, and main struggle -> outputs a tailored starting routine
3. **Core Digital Product (Diagnostic Hair Care E-Book):** Deep-dive playbook expanding on each profile tag, wash-day workflows, product pairing rules, and styling techniques
4. **Future Product Line / Expansion:** [Physical products, tools, or kits mapped directly to the quiz profiles]

## 4. Technical Build Roadmap
- **Slice 1 (`quiz.py`):** Rule-based scoring engine, validation, and profile tags (Complete)
- **Slice 2 (`app.py` + HTML/Tailwind):** Web interface for quiz input, results page, and e-book/email capture
- **Slice 3 (Deployment):** GitHub + Render hosting
## 5. Brand Identity, Content & Partnership Model
- **Founder Privacy & Aesthetic:** Faceless/brand-led educational platform (no founder face or name disclosed initially; hyperfeminine warm blush/cream/rose-gold editorial vibe inspired by soft beauty curation layouts)
- **Free vs. Paid Value Split:**
  - *Free:* 6-question diagnostic quiz (`/quiz`), tailored starting routine (`/results`), porosity/pattern assumption notes, and real-life educational breakdowns
  - *Paid Bundle:* Diagnostic hair-care e-book expanding on profile tags, wash-day workflows, product pairing rules, and deeper styling/retention guidance grounded in lived experience
- **Social & Curation Strategy (No Solo Product Promo Filming):**
  - Run the website's social page as a faceless diagnostic/curation hub
  - Curate and repost creator clips with explicit permission and credit (`@creator`) plus diagnostic context, or use native platform tools (Remix/Stitch/Repost)
  - Optionally commission UGC creators later to film content *for* the brand's social page or funnel
- **Brand Commission & Partnership Approach:**
  - Pitch small/indie textured hair-care brands for affiliate links, discount codes, or commission programs (e.g., Shopify Collabs, UpPromote, direct founder outreach) based on matching products to quiz profiles
  - Include clear affiliate/partnership disclosures and prioritize honest profile fit over commission size
- **Future Expansions (Phase 2+):** Additional hair types/textures and a men's hair-care section after the core diagnostic + e-book funnel is validated






TODO
## Build Status & Completed Milestones

### Core Quiz Engine & Testing (done)
- **Step-by-step diagnostic quiz (`/quiz`):** 6-question wizard with session state, `Back` button, validation, and `<question_id>_<value>.jpg` / `<value>.jpg` image slots (done)
- **Scoring & content mapping (`quiz.py` & `labels.py`):** Clean separation of diagnostic logic and profile/routine content (done)
- **Personalized results page (`/results`):** Tailored starting routine, assumption notes, and e-book bundle callout (done)
- **Automated test suite (`test_app.py`):** Route, quiz flow, back-navigation, image-slot, waitlist, and inquiry tests (done)

### Multi-Page Website & Editorial Aesthetic (done)
- **Brand identity & stylesheet (`static/css/style.css` + `base.html`):** Faceless editorial aesthetic with warm blush/ivory surfaces, champagne-gold accents, rose CTAs, *Playfair Display*, and *Plus Jakarta Sans* (done)
- **Home page (`/` -> `home.html`):** Editorial hero, 3-step overview, and previews of the Hair Types guide and E-Book bundle (done)
- **Hair Types Guide (`/hair-types` -> `hair_types.html`):** Friendly, informative breakdown of 3C–4C and mixed curl/coil patterns (done)
- **Kids' Curl Patterns Subpage (`/hair-types/kids` -> `hair_types_kids.html`):** Dedicated parent/caregiver guide with breadcrumb navigation, low-tension styling, and tear-free wash-day routines (done)
- **The Bundle & Email Waitlist (`/bundle` -> `bundle.html` & `POST /waitlist`):** Free vs. paid comparison plus working email waitlist saved to local SQLite storage (done)
- **Guest Inquiry Form (`/inquiry` -> `inquiry.html` & `POST /inquiry`):** Visitor comment, idea, question, and partnership inquiry form saved to local SQLite storage (done)








## Remaining / Upcoming Milestones
- **Image Assets (`static/img/options/`):** Add final curl-pattern and hair-profile reference photos for the quiz option cards
- **Business Email & Deployment:** Create the dedicated business email, wire inquiry notifications/forwarding, and deploy the Flask app (e.g., GitHub + Render)
- **Paid E-Book Bundle Content:** Finalize the diagnostic hair-care e-book PDF/digital bundle and connect checkout to replace or upgrade the waitlist
- **Brand Partnerships & Social Curation:** Launch the faceless social curation page (reposting with permission/credit) and pitch small indie textured-hair brands for affiliate codes/links
- **Phase 2+ Expansions:** Add additional hair types/textures and a dedicated men's hair-care section after initial launch traction
### Pricing & Content Page Visuals (Done)
- **E-Book Bundle Pricing:** Set the paid diagnostic hair-care e-book bundle price at **$20** across `/bundle`, `/results` callout cards, and launch messaging.
- **Hair Types Guide Visuals (`/hair-types`):** Add a dedicated visual/image slot for each hair type / curl-coil profile covered on the page (with clean fallback/placeholder styling while final assets are added).
- **Kids' Curl Patterns Subpage Visuals (`/hair-types/kids`):** Add **2 images** tailored to children's textured curls/coils to illustrate gentle care and styling on the subpage.
### E-Book Bundle Structure & Future Checkout Plan
- **Product Packaging (Launch):** Sell as **one unified $20 All-in-One Diagnostic E-Book Bundle** covering adult textured-hair routines *plus* a dedicated Kids' Curl Care & Low-Tension Styling section (avoids splitting launch writing, marketing, and checkout links).
- **Future Checkout Wiring:** When the e-book bundle is ready for sale, attach a checkout flow/page to the bundle button on `/bundle` (e.g., Stripe Payment Link, Gumroad, Lemon Squeezy, or a dedicated checkout route) for the single $20 bundle.


## Tomorrow's Launch Goal
- **Add All Images:** Drop the final images into `static/img/options/`, `static/img/hair_types/`, and `static/img/kids/` so every quiz card, hair type section, and kids' subpage slot is populated.
- **Choose Business Name:** Lock in a clear, faceless editorial name for the textured-hair diagnostic platform and $19.99 all-in-one bundle.
- **Set Up Social Accounts:** Create the brand's TikTok, Instagram, and Facebook accounts to support the social curation marketing model.
- **Launch v1:** Push/deploy the site live so visitors can take the quiz, view routines/guides, join the waitlist, and submit inquiries.
- **Deferred (Post-Traction):** Business registration / formal entity paperwork can wait until after initial traction.

PASSWORD FOR APP: pxdi qonj yaxk otgx

day before launch: add sign in code for users







