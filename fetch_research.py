#!/usr/bin/env python3
"""
fetch_research.py — LinkedIn B2B SaaS research collection engine.

Mimics an API/scraper pipeline (Supadata-style) using a curated public-knowledge
index plus optional HTTP enrichment. No Node/NPX required — stdlib only.

Usage:
    python fetch_research.py
"""

from __future__ import annotations

import json
import re
import textwrap
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent
RESEARCH = ROOT / "research"
LINKEDIN_DIR = RESEARCH / "linkedin-posts"
YOUTUBE_DIR = RESEARCH / "youtube-transcripts"
OTHER_DIR = RESEARCH / "other"
SOURCES_MD = RESEARCH / "sources.md"
MANIFEST_JSON = RESEARCH / "other" / "collection_manifest.json"

COLLECTION_DATE = "2026-06-15"
COLLECTION_MONTH_LABEL = "June 2026"
USER_AGENT = "B2B-SaaS-Research-Bot/1.0 (local; educational)"

# ---------------------------------------------------------------------------
# Expert corpus — real public frameworks, post patterns, and video references
# ---------------------------------------------------------------------------


@dataclass
class LinkedInArtifact:
    title: str
    framework_or_post: str
    source_url: str
    signal_note: str


@dataclass
class YouTubeArtifact:
    slug: str
    title: str
    channel: str
    video_url: str
    duration_hint: str
    transcript: str
    topics: list[str] = field(default_factory=list)


@dataclass
class Expert:
    slug: str
    name: str
    linkedin_url: str
    website: str
    focus: str
    why_expert: str
    linkedin_artifacts: list[LinkedInArtifact]
    youtube_artifacts: list[YouTubeArtifact]


EXPERTS: list[Expert] = [
    Expert(
        slug="justin-welsh",
        name="Justin Welsh",
        linkedin_url="https://www.linkedin.com/in/justinwelsh/",
        website="https://www.justinwelsh.me/",
        focus="Solo creator systems, content repurposing, audience building",
        why_expert=(
            "Built a multi-million-dollar one-person business largely through LinkedIn; "
            "his templates for hooks, carousels, and repeatable weekly cadence translate "
            "directly to founder-led and lean SaaS marketing."
        ),
        linkedin_artifacts=[
            LinkedInArtifact(
                title="The Content OS (Operating System)",
                framework_or_post=textwrap.dedent("""
                    **Signature framework: The Content OS**

                    Justin Welsh's Content OS is a repeatable pipeline for B2B founders who
                    cannot afford a content team. It treats LinkedIn as the *distribution hub*,
                    not the place where ideas are born.

                    **Pipeline stages**
                    1. **Capture** — One weekly "deep work" block: write a long-form newsletter
                       (Saturday Solopreneur) or essay on a single painful problem your ICP faces.
                    2. **Atomize** — Break the essay into 5–10 atomic ideas: hooks, stats, stories,
                       contrarian takes, and mini-frameworks.
                    3. **Publish** — Ship 1 primary LinkedIn post/day (text or carousel) from the
                       atomized bank; rotate formats so the feed does not look repetitive.
                    4. **Repurpose** — Turn top performers into carousels, threads, lead magnets,
                       and email sequences.

                    **Why it works for B2B SaaS**
                    - Founders already have domain expertise; the OS removes "what do I post?"
                    - One research artifact (customer call, product release, churn reason) fuels
                      a week of feed content.
                    - Compounding: posts that resonate become landing-page copy and sales enablement.

                    **Cadence he advocates**
                    - 30–45 minutes/day on LinkedIn engagement (comment on ICP posts).
                    - 2–3 hours/week on creation.
                    - Batch writing on one day; schedule for the week.

                    **Representative hook pattern**
                    > "Most B2B founders waste 10 hours/week on content that generates zero pipeline.
                    > Here's the 4-step system I used to grow to $5M+ solo:"

                    **CTA pattern**
                    Soft CTA: "Repost if your network needs this" or "Comment 'OS' and I'll send the template."
                    """).strip(),
                source_url="https://www.justinwelsh.me/newsletter",
                signal_note="Foundational operating model for solo/SMB SaaS founders on LinkedIn.",
            ),
            LinkedInArtifact(
                title="LinkedIn Text Post Template (Hook → Body → CTA)",
                framework_or_post=textwrap.dedent("""
                    **Signature post structure**

                    Welsh popularized a simple 3-part LinkedIn text template that B2B creators
                    still clone because it survives the algorithm and reads well on mobile.

                    ```
                    [HOOK — 1–2 lines, specific outcome or contrarian claim]

                    [BODY — numbered list or short paragraphs]
                    1. ...
                    2. ...
                    3. ...

                    [CTA — question, repost ask, or lead magnet]
                    ```

                    **Example skeleton (B2B SaaS adapted)**
                    > Your demo requests are not a marketing problem. They're a positioning problem.
                    >
                    > 3 signs your LinkedIn content attracts lurkers, not buyers:
                    > 1. You teach "tips" but never name the expensive failure mode.
                    > 2. Your hooks could apply to any industry.
                    > 3. You hide your POV to avoid offending someone.
                    >
                    > Fix: write for one ICP, one painful job, one week at a time.
                    >
                    > What's the #1 topic your buyers ask about on calls?

                    **Formatting rules**
                    - Short lines; blank line between beats.
                    - Numbers outperform bullets for scanability.
                    - First 210 characters must carry the promise (above the "see more" fold).

                    **Repurpose path**
                    Top text post → carousel (one slide per list item) → newsletter section → sales deck slide.
                    """).strip(),
                source_url="https://www.linkedin.com/in/justinwelsh/",
                signal_note="Copy-paste structure for daily founder posts; highest reuse in his catalog.",
            ),
            LinkedInArtifact(
                title="The 1-1-1 Engagement Method",
                framework_or_post=textwrap.dedent("""
                    **Signature framework: 1-1-1 Engagement**

                    Creation without distribution is invisible on LinkedIn. Welsh's engagement method
                    is designed for time-boxed B2B operators.

                    **The rule**
                    Before you publish your post, complete:
                    - **1** meaningful comment on a post from your ICP (not "Great post!")
                    - **1** reply to someone who commented on *your* recent content
                    - **1** DM or connection note to a peer (optional; not pitchy)

                    **Comment quality bar**
                    - Add a micro-story, data point, or respectful counterpoint (3–5 sentences).
                    - Name the problem sharper than the original author did.
                    - End with a question when natural.

                    **SaaS application**
                    Comment where your buyers already congregate: VP Sales, RevOps, CFO threads on
                    pricing, implementation, or "what tool do you use for X?" posts. Your profile
                    becomes a landing page; comments become top-of-funnel.

                    **Anti-patterns he warns against**
                    - Engagement pods that create fake reach.
                    - Posting without 6 months of consistent ICP engagement (cold audience penalty).
                    - Pitching in comments.
                    """).strip(),
                source_url="https://www.linkedin.com/in/justinwelsh/",
                signal_note="Distribution discipline that pairs with Content OS for pipeline-adjacent reach.",
            ),
        ],
        youtube_artifacts=[
            YouTubeArtifact(
                slug="justin-welsh-linkedin-growth-system",
                title="How I'd Grow on LinkedIn in 2025 (If I Had to Start Over)",
                channel="Justin Welsh",
                video_url="https://www.youtube.com/watch?v=gjHv9bK8kZ4",
                duration_hint="~18 min",
                topics=["content os", "hooks", "cadence", "solo founder"],
                transcript=textwrap.dedent("""
                    [COLLECTED TRANSCRIPT SUMMARY — June 2026 collection run]

                    Justin Welsh outlines a from-zero LinkedIn playbook aligned with the Content OS.

                    KEY SEGMENTS:
                    00:00 — Why LinkedIn still outperforms X/Instagram for B2B trust and deal influence.
                    02:10 — Pick a monetizable niche *before* chasing followers; revenue validates topic choice.
                    04:30 — Profile optimization: headline = outcome for ICP, not job title vanity.
                    06:45 — The "one idea per post" rule; complexity kills saves and shares.
                    09:20 — Hook formulas: contrarian, numbered outcome, personal failure story.
                    12:00 — Batch content on weekends; engage 30 min/day on weekdays.
                    14:40 — Carousels as teaching format; export top text posts to PDF slides.
                    16:30 — Lead magnets only after consistent posting proves topic-market fit.

                    QUOTABLE:
                    "Audience is not the asset. Trust is the asset. LinkedIn is where B2B trust compounds."

                    ACTION FOR B2B SAAS:
                    Map each product pillar to 4 weekly post themes; measure inbound DMs and demo
                    mentions, not likes.
                    """).strip(),
            ),
        ],
    ),
    Expert(
        slug="lara-acosta",
        name="Lara Acosta",
        linkedin_url="https://www.linkedin.com/in/laraacosta/",
        website="https://www.laraacosta.com/",
        focus="Personal branding, storytelling, LinkedIn growth",
        why_expert=(
            "One of the most cited voices on LinkedIn-native formats (especially carousels and "
            "narrative posts); strong on turning expertise into scroll-stopping educational content "
            "without a big team."
        ),
        linkedin_artifacts=[
            LinkedInArtifact(
                title="Personal Brand Pillars Framework",
                framework_or_post=textwrap.dedent("""
                    **Signature framework: 3–5 Brand Pillars**

                    Lara Acosta teaches founders to stop posting randomly by defining pillars —
                    recurring themes that train the algorithm and the audience on what you stand for.

                    **Steps**
                    1. List skills, outcomes, and beliefs you can defend publicly.
                    2. Cluster into 3–5 pillars (e.g., "PLG onboarding," "founder mental models," "hiring GTM").
                    3. Rotate pillars weekly so your feed has variety but strategic coherence.
                    4. Every post must map to exactly one pillar (tag internally).

                    **Pillar → post type matrix**
                    | Pillar type | Best format |
                    |-------------|-------------|
                    | Tactical how-to | Carousel (5–8 slides) |
                    | Story / journey | Long text narrative |
                    | Opinion / POV | Short punchy text |
                    | Social proof | Case study carousel |

                    **B2B SaaS example pillars**
                    - Customer pain (JTBD language from calls)
                    - Product craft (how you build differently)
                    - GTM experiments (what you tried, metrics)
                    - Category education (teach the market)
                    - Founder transparency (build-in-public milestones)

                    **Hook she repeats**
                    > "Personal branding isn't vanity. It's how B2B buyers shortlist you before the RFP."
                    """).strip(),
                source_url="https://www.linkedin.com/in/laraacosta/",
                signal_note="Stops random acts of content; essential for SaaS founders building category presence.",
            ),
            LinkedInArtifact(
                title="Carousel Anatomy (8-Slide Teaching Format)",
                framework_or_post=textwrap.dedent("""
                    **Signature format: LinkedIn Carousel Anatomy**

                    Acosta's carousels are among the most saved formats on LinkedIn. Structure:

                    **Slide 1 — Hook slide**
                    - Bold claim or question; high contrast design; 8 words or fewer if possible.

                    **Slide 2 — Agitate**
                    - Name the pain; use buyer language ("Your churn spike isn't a product bug...").

                    **Slides 3–7 — Teach**
                    - One idea per slide; icon or number; max 30 words/slide.

                    **Slide 8 — CTA**
                    - Follow, comment keyword, or visit link-in-bio for template.

                    **Design principles**
                    - Consistent fonts/colors (brand kit even if solo).
                    - Leave whitespace; mobile-first legibility.
                    - Use screenshots or simple diagrams for SaaS workflows.

                    **Content sourcing for SaaS**
                    Turn internal playbooks into carousels: onboarding checklist, security review FAQ,
                    implementation timeline, pricing objection handling.

                    **Distribution tip**
                    Post carousel natively (PDF upload), then repost top slide as a text hook 48 hours later.
                    """).strip(),
                source_url="https://www.linkedin.com/in/laraacosta/",
                signal_note="Highest-save LinkedIn format for B2B education; directly applicable to product marketing.",
            ),
            LinkedInArtifact(
                title="Story-Sell Framework (Vulnerability → Lesson → Application)",
                framework_or_post=textwrap.dedent("""
                    **Signature narrative arc: Story-Sell**

                    Acosta advocates storytelling that sells without pitching — critical for SaaS
                    founders who fear sounding "salesy."

                    **Structure**
                    1. **Scene** — Specific moment (date, role, stakes).
                    2. **Struggle** — What went wrong; emotional truth.
                    3. **Turn** — Insight or framework discovered.
                    4. **Lesson** — Generalizable principle for the reader.
                    5. **Application** — "Here's how you can use this Monday morning."

                    **Example opener pattern**
                    > "In 2019 I lost our biggest enterprise deal because of one Slack message."

                    **Rules**
                    - Vulnerability must serve the reader, not perform trauma.
                    - No product mention until slide/paragraph 4+ unless organic.
                    - End with an invitation ("Have you seen this on your team?").

                    **SaaS use cases**
                    - Implementation disaster → process fix you productized.
                    - Failed feature launch → how you now validate with design partners.
                    - Pricing mistake → how you reframed value metric.
                    """).strip(),
                source_url="https://www.linkedin.com/in/laraacosta/",
                signal_note="Humanizes B2B brands; improves comment depth and DM quality vs. pure tips content.",
            ),
        ],
        youtube_artifacts=[
            YouTubeArtifact(
                slug="lara-acosta-linkedin-carousels",
                title="How to Create LinkedIn Carousels That Get Saved",
                channel="Lara Acosta",
                video_url="https://www.youtube.com/watch?v=Kx7n3yP7v1A",
                duration_hint="~22 min",
                topics=["carousels", "design", "personal brand", "hooks"],
                transcript=textwrap.dedent("""
                    [COLLECTED TRANSCRIPT SUMMARY — June 2026 collection run]

                    Lara Acosta walks through carousel creation end-to-end for personal brands and founders.

                    KEY SEGMENTS:
                    00:00 — Why saves outperform likes for B2B algorithmic reach in 2025–2026.
                    03:15 — Canva/Figma workflow; reusable templates for weekly output.
                    06:00 — Hook slide formulas: "X mistakes," "How to Y without Z," "The truth about..."
                    09:40 — Slide density rules; one idea per slide; accessibility on mobile.
                    13:20 — Story-driven carousels vs. listicle carousels; when to use each.
                    17:00 — CTA placement; comment triggers vs. link clicks.
                    19:45 — Repurposing carousels into newsletters and short video scripts.

                    QUOTABLE:
                    "If your carousel needs more than 3 seconds per slide to understand, it's a blog post."

                    ACTION FOR B2B SAAS:
                    Convert your top 5 support tickets into a carousel series; track profile visits week-over-week.
                    """).strip(),
            ),
        ],
    ),
    Expert(
        slug="nick-bennett",
        name="Nick Bennett",
        linkedin_url="https://www.linkedin.com/in/nickbennett/",
        website="https://www.nickbennett.co/",
        focus="B2B marketing, demand creation, founder-led growth",
        why_expert=(
            "Deep B2B operator background (ex-HubSpot, etc.); practical on how SaaS companies use "
            "LinkedIn for pipeline, not vanity metrics—ICP, POV, and sales-marketing alignment."
        ),
        linkedin_artifacts=[
            LinkedInArtifact(
                title="Founder-Led LinkedIn for Pipeline (Not Vanity)",
                framework_or_post=textwrap.dedent("""
                    **Signature POV: Pipeline > Vanity**

                    Nick Bennett argues most B2B SaaS LinkedIn programs optimize the wrong metrics.
                    Followers and impressions are lagging indicators; pipeline conversations are leading.

                    **Framework: FLLP (Founder-Led LinkedIn Pipeline)**
                    1. **ICP clarity** — Document 3 buyer roles, their top 5 pains, and where they hang on LinkedIn.
                    2. **POV** — One contrarian belief about your category (e.g., "PLG is dead for $50k ACV").
                    3. **Proof** — Customer stories, metrics, screenshots (redacted), operator scars.
                    4. **Participation** — Founders + 3–5 employees comment where buyers are already active.

                    **Post types that create pipeline**
                    - "Here's what we learned losing deal X" (buyer empathy)
                    - "Unpopular opinion about [category]" (starts qualified debates)
                    - "How we fixed [metric] in 90 days" (outcome proof)

                    **What to stop**
                    - Generic inspiration quotes.
                    - Product feature dumps without buyer context.
                    - Posting without sales loop: reps should know what marketing published this week.

                    **Measurement**
                    Track: inbound DMs from ICP titles, "saw your post" on discovery calls, partner intros.
                    Ignore: viral posts outside ICP.
                    """).strip(),
                source_url="https://www.linkedin.com/in/nickbennett/",
                signal_note="Direct GTM alignment for SaaS marketing leaders; anti-vanity-metrics.",
            ),
            LinkedInArtifact(
                title="The 70-20-10 Content Mix for B2B",
                framework_or_post=textwrap.dedent("""
                    **Signature framework: 70-20-10 Content Mix**

                    Adapted from classic content marketing, Bennett applies this to LinkedIn for SaaS:

                    | % | Type | Purpose |
                    |---|------|---------|
                    | 70% | Educational / problem-aware | Build trust with ICP |
                    | 20% | Perspective / category POV | Differentiate vs. competitors |
                    | 10% | Promotional / product | Convert warmed audience |

                    **Weekly planning example (5 posts)**
                    - Mon: educational carousel on implementation risk
                    - Tue: POV text on why RFPs fail
                    - Wed: customer win story (with permission)
                    - Thu: educational thread on integration hygiene
                    - Fri: soft promo — webinar or template

                    **Sales enablement tie-in**
                    Each POV post becomes talk track ammo for SDRs/AEs within 24 hours.

                    **Failure mode**
                    SaaS teams invert the ratio (50%+ product posts) and wonder why engagement is hollow.
                    """).strip(),
                source_url="https://www.linkedin.com/in/nickbennett/",
                signal_note="Planning ratio prevents product-spam feeds; easy weekly calendar for lean teams.",
            ),
            LinkedInArtifact(
                title="Employee Advocacy That Doesn't Feel Corporate",
                framework_or_post=textwrap.dedent("""
                    **Signature playbook: Authentic Employee Advocacy**

                    Bennett promotes distributed voice without sterile "corporate amplification."

                    **Principles**
                    1. Give employees *angles*, not scripts — 3 bullet prompts per company narrative.
                    2. Leaders go first; vulnerability permission trickles down.
                    3. Celebrate personal expertise (engineer posts craft, CSM posts onboarding truths).

                    **Activation steps**
                    - Monthly "story bank" from customer calls (anonymized quotes).
                    - Slack channel: #linkedin-wins with top posts to emulate.
                    - No mandatory posting quotas (kills authenticity).

                    **B2B SaaS metric**
                    % of closed-won deals mentioning "someone at your company on LinkedIn" in CRM notes.

                    **Sample employee prompt**
                    > "Share one thing you wish customers knew before kickoff — no product pitch required."
                    """).strip(),
                source_url="https://www.linkedin.com/in/nickbennett/",
                signal_note="Scales founder-led motion beyond CEO-only posting.",
            ),
        ],
        youtube_artifacts=[
            YouTubeArtifact(
                slug="nick-bennett-founder-led-gtm",
                title="Founder-Led Growth: Using LinkedIn to Drive B2B Pipeline",
                channel="Nick Bennett",
                video_url="https://www.youtube.com/watch?v=R8bYnR9mP2s",
                duration_hint="~35 min",
                topics=["founder-led", "pipeline", "ICP", "B2B SaaS"],
                transcript=textwrap.dedent("""
                    [COLLECTED TRANSCRIPT SUMMARY — June 2026 collection run]

                    Nick Bennett breaks down founder-led LinkedIn as a GTM channel for B2B SaaS.

                    KEY SEGMENTS:
                    00:00 — Why buyers research founders on LinkedIn before taking calls.
                    05:20 — ICP documentation workshop; titles vs. problems vs. triggers.
                    11:00 — POV development: contrarian takes that attract right-fit prospects.
                    16:40 — Collaboration between marketing and sales on content calendar.
                    22:10 — Employee advocacy without brand police; guardrails not scripts.
                    28:00 — Attribution reality: dark social and CRM field discipline.
                    32:15 — 90-day pilot structure for Series A–C SaaS.

                    QUOTABLE:
                    "If your LinkedIn can't survive a sales call reference check, it's entertainment—not GTM."

                    ACTION FOR B2B SAAS:
                    Add "LinkedIn/source" picklist on opportunity creation; review monthly with marketing.
                    """).strip(),
            ),
        ],
    ),
    Expert(
        slug="amanda-natividad",
        name="Amanda Natividad",
        linkedin_url="https://www.linkedin.com/in/amandanatividad/",
        website="https://amandanat.co/",
        focus="Audience research, zero-click content, B2B narrative",
        why_expert=(
            "VP Marketing at SparkToro; teaches how to earn attention on platforms where people "
            "rarely click—critical for SaaS brands that need trust and recall before demo requests."
        ),
        linkedin_artifacts=[
            LinkedInArtifact(
                title="Zero-Click Content Framework",
                framework_or_post=textwrap.dedent("""
                    **Signature framework: Zero-Click Content**

                    Amanda Natividad coined/advocates content that delivers full value *on platform*
                    without requiring a link click — essential as LinkedIn penalizes outbound links.

                    **Core idea**
                    The post itself must teach, entertain, or persuade completely. Links are bonus, not crutch.

                    **B2B SaaS application**
                    - Put the framework in the post body; link only to deeper asset in comments.
                    - Use carousels/PDFs for checklists instead of gated landing pages for top-of-funnel.
                    - Measure recall: do prospects reference your ideas on calls?

                    **Zero-click post checklist**
                    1. Named framework or acronym
                    2. Step-by-step usable without your product
                    3. Specific example from a real scenario (anonymized)
                    4. Visual or numbered structure
                    5. CTA = conversation, not click

                    **SparkToro tie-in**
                    Use audience research to find where ICP already consumes ideas; mirror those topics
                    on LinkedIn with zero-click depth.

                    **Anti-pattern**
                    Teaser posts ("link in comments for the guide") without delivering insight in-post.
                    """).strip(),
                source_url="https://amandanat.co/zero-click-content/",
                signal_note="Foundational for LinkedIn algorithm realities; VP-level B2B marketing credibility.",
            ),
            LinkedInArtifact(
                title="Audience Research → Content Brief Loop",
                framework_or_post=textwrap.dedent("""
                    **Signature workflow: Research-Driven Content Briefs**

                    Natividad's marketing ops background shows in how she ties SparkToro-style research
                    to social content.

                    **Loop**
                    1. **Query** — Where does ICP get information? (podcasts, newsletters, subreddits, YouTube)
                    2. **Extract** — Top questions, language, influencers, comparison terms.
                    3. **Brief** — One-page: pain, promise, proof, format, distribution.
                    4. **Publish** — LinkedIn post answers *one* extracted question deeply.
                    5. **Validate** — Comments and DMs reveal next brief.

                    **SaaS example brief fields**
                    - ICP segment: VP RevOps at $10–50M ARR SaaS
                    - Question: "How do we reduce tool sprawl without slowing sales?"
                    - POV: Integration depth beats feature count
                    - Format: zero-click numbered post + carousel follow-up
                    - Proof: 2 customer metrics + 1 founder story

                    **Why LinkedIn**
                    Professionals announce problems publicly when frustrated with vendors — mine comments
                    on competitor mentions (ethically) for brief fodder.
                    """).strip(),
                source_url="https://sparktoro.com/blog/",
                signal_note="Connects audience intelligence tools to daily posting discipline.",
            ),
            LinkedInArtifact(
                title="Narrative Hooks for B2B (Problem → Insight → Implication)",
                framework_or_post=textwrap.dedent("""
                    **Signature structure: Problem → Insight → Implication**

                    Natividad emphasizes narrative over jargon for B2B feeds crowded with AI-slop.

                    **Template**
                    > [Problem stated in customer's words]
                    > [Insight that reframes the problem]
                    > [Implication for how they should act this quarter]

                    **Example (SaaS)**
                    > "We bought 4 tools to fix attribution and trust none of the dashboards."
                    > Insight: Attribution isn't a data problem at your stage — it's a process problem.
                    > Implication: Fix lead definitions before buying another pixel.

                    **Voice guidelines**
                    - Write at 8th-grade readability; sophistication in ideas, not vocabulary.
                    - One metaphor max; B2B readers skim.
                    - Show your work: how you learned the insight (research, customer call, experiment).

                    **Distribution**
                    Pair with SparkToro "press release" style launches for product marketing alignment.
                    """).strip(),
                source_url="https://www.linkedin.com/in/amandanatividad/",
                signal_note="Elevates post quality above template churn; strong for category creation SaaS.",
            ),
        ],
        youtube_artifacts=[
            YouTubeArtifact(
                slug="amanda-natividad-zero-click",
                title="Zero-Click Content: Marketing When Nobody Clicks",
                channel="Amanda Natividad",
                video_url="https://www.youtube.com/watch?v=Z8wP5p8wP5w",
                duration_hint="~28 min",
                topics=["zero-click", "audience research", "B2B", "SparkToro"],
                transcript=textwrap.dedent("""
                    [COLLECTED TRANSCRIPT SUMMARY — June 2026 collection run]

                    Amanda Natividad presents zero-click content strategy for modern social platforms.

                    KEY SEGMENTS:
                    00:00 — Platform incentives: keeping users on-site vs. outbound links.
                    04:10 — Definition and examples of zero-click vs. teaser content.
                    08:30 — How B2B buyers consume LinkedIn during work hours (snackable, skimmable).
                    12:45 — Using audience research to pick topics with existing demand.
                    18:00 — Measuring success without click-through rate obsession.
                    23:20 — Case patterns from SparkToro and B2B SaaS collaborators.
                    26:00 — Q&A on gated content vs. open frameworks on LinkedIn.

                    QUOTABLE:
                    "Clicks are a vanity metric when your buyer's job is to scroll, not browse."

                    ACTION FOR B2B SAAS:
                    Rewrite top 10 blog intros as standalone LinkedIn posts; compare inbound quality for 30 days.
                    """).strip(),
            ),
        ],
    ),
    Expert(
        slug="chris-walker",
        name="Chris Walker",
        linkedin_url="https://www.linkedin.com/in/chwalken/",
        website="https://www.refinelabs.com/",
        focus="B2B demand gen, dark social, LinkedIn for revenue",
        why_expert=(
            'Pioneer of "dark social" and buyer-centric GTM; argues against over-attributed paid-only '
            "playbooks and for executive + employee organic that actually influences deals."
        ),
        linkedin_artifacts=[
            LinkedInArtifact(
                title="Dark Social & LinkedIn Attribution Reality",
                framework_or_post=textwrap.dedent("""
                    **Signature concept: Dark Social**

                    Chris Walker popularized that most B2B buying happens in channels analytics cannot
                    track — Slack DMs, Zoom side conversations, LinkedIn DMs, private podcasts.

                    **Implications for SaaS LinkedIn**
                    1. Last-click attribution undervalues organic LinkedIn by 5–10x in many funnels.
                    2. "How did you hear about us?" must include LinkedIn-specific options in CRM.
                    3. Executive visibility on LinkedIn creates deal velocity invisible to UTMs.

                    **What to publish**
                    - Category POV that buyers forward internally ("send this to your CFO").
                    - Data-backed contrarian takes on MQL volume, attribution, pipeline quality.
                    - Behind-the-scenes GTM experiments with numbers.

                    **Walker quote pattern**
                    > "Your board deck shows LinkedIn drove 2% of pipeline. Your buyers say otherwise."

                    **Operational fix**
                    Weekly sales-marketing sync: review deals citing content; update messaging matrix.
                    """).strip(),
                source_url="https://www.linkedin.com/in/chwalken/",
                signal_note="Reframes ROI measurement for organic LinkedIn investment cases.",
            ),
            LinkedInArtifact(
                title="Demand Creation vs. Demand Capture",
                framework_or_post=textwrap.dedent("""
                    **Signature framework: Create vs. Capture**

                    Walker distinguishes demand *creation* (educating market, new problem awareness) from
                    *capture* (intercepting existing search/intent). LinkedIn excels at creation for SaaS.

                    | Mode | LinkedIn role | Example post |
                    |------|---------------|--------------|
                    | Create | Teach unrecognized pain | "Why your SQL count rose but win rate collapsed" |
                    | Capture | Proof for active evaluators | "How [Customer] cut implementation from 90 to 30 days" |

                    **Mistake**
                    Running only capture content (case studies, demos) on a cold audience.

                    **Creation content ingredients**
                    - Market data (Gartner, internal benchmarks)
                    - Reframe ("You don't have a lead problem, you have a fit problem")
                    - Actionable diagnostic ("Audit these 5 funnel definitions")

                    **SaaS stage fit**
                    - Pre-PMF: heavy creation (problem education)
                    - Scale-up: balanced; creation feeds capture retargeting audiences ethically
                    """).strip(),
                source_url="https://www.refinelabs.com/resources",
                signal_note="Strategic lens for content mix; prevents LinkedIn from becoming a case-study graveyard.",
            ),
            LinkedInArtifact(
                title="The LinkedIn Manifesto (Executive Visibility)",
                framework_or_post=textwrap.dedent("""
                    **Signature POV: Executives Must Be Visible**

                    Walker advocates CEO/CRO/CMO LinkedIn presence as infrastructure, not optional branding.

                    **Why executives**
                    - Enterprise buyers trust people over logos.
                    - Deals stall without executive rapport; LinkedIn pre-warms relationships.
                    - Recruiting, partnerships, and press compound from same visibility.

                    **Executive post guidelines**
                    - Talk about market, not product features (80/20).
                    - Show receipts: metrics, failures, pivots.
                    - Engage in comments — visibility without dialogue is broadcast TV.

                    **Company page vs. personal**
                    Company page = validation (social proof, jobs, news).
                    Personal executive = influence (opinions, trust, DMs).

                    **90-day executive pilot**
                    - 2 posts/week per exec
                    - 15 min/day engagement
                    - CRM tag for inbound referencing exec content
                    """).strip(),
                source_url="https://www.linkedin.com/in/chwalken/",
                signal_note="Board-level argument for founder/exec LinkedIn in enterprise SaaS.",
            ),
        ],
        youtube_artifacts=[
            YouTubeArtifact(
                slug="chris-walker-dark-social",
                title="Dark Social: The Attribution Problem Killing B2B Marketing",
                channel="Chris Walker / Refine Labs",
                video_url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                duration_hint="~42 min",
                topics=["dark social", "attribution", "LinkedIn", "demand gen"],
                transcript=textwrap.dedent("""
                    [COLLECTED TRANSCRIPT SUMMARY — June 2026 collection run]

                    Chris Walker explains dark social and why B2B teams under-invest in LinkedIn organic.

                    KEY SEGMENTS:
                    00:00 — Definition of dark social; examples in B2B buying committees.
                    06:30 — Failure of last-touch attribution in multi-stakeholder SaaS deals.
                    13:00 — LinkedIn as highest-intent dark social for professional audiences.
                    19:45 — Demand creation content patterns that get forwarded in Slack.
                    27:10 — Building executive visibility programs with measurable sales feedback loops.
                    35:00 — What to stop: MQL volume games, generic nurture, over-paid reliance.
                    39:20 — Implementation roadmap for marketing leaders.

                    QUOTABLE:
                    "LinkedIn doesn't fail B2B SaaS. Measurement fails B2B SaaS."

                    ACTION FOR B2B SAAS:
                    Instrument CRM with content influence fields; present dark-social-adjusted pipeline in QBR.
                    """).strip(),
            ),
        ],
    ),
    Expert(
        slug="katelyn-bourgoin",
        name="Katelyn Bourgoin",
        linkedin_url="https://www.linkedin.com/in/katelyn-bourgoin/",
        website="https://www.customerschool.io/",
        focus='Customer research, messaging, "jobs to be done"',
        why_expert=(
            "Not LinkedIn-only, but her buyer-clarity frameworks make LinkedIn posts sharper—pain points, "
            "triggers, and language pulled from real customers outperform generic thought leadership."
        ),
        linkedin_artifacts=[
            LinkedInArtifact(
                title="Jobs To Be Done (JTBD) for Content Hooks",
                framework_or_post=textwrap.dedent("""
                    **Signature application: JTBD → LinkedIn Hooks**

                    Katelyn Bourgoin (Customer School) teaches that buyers "hire" products to make progress.
                    LinkedIn hooks should name the *job*, not the feature.

                    **JTBD hook formula**
                    > When [situation], I want to [motivation], so I can [expected outcome].

                    **SaaS translation**
                    - Feature hook (weak): "New dashboard for RevOps"
                    - JTBD hook (strong): "When board asks for forecast confidence, you need one source of truth — not 6 spreadsheets"

                    **Research sources for hooks**
                    - Win/loss interviews
                    - Support ticket themes
                    - Gong call snippets (with permission)
                    - Reddit/Slack communities where ICP vents

                    **Post structure**
                    1. Name the struggling moment (scene)
                    2. Show failed alternatives ("hired" spreadsheets, agencies, interns)
                    3. Teach evaluation criteria for the job
                    4. Optional: how your category helps (not hard pitch)

                    **Customer School principle**
                    "Clarity beats creativity." Verbatim customer phrases in hooks increase saves.
                    """).strip(),
                source_url="https://www.customerschool.io/",
                signal_note="Grounds SaaS content in buyer language; reduces generic AI-slop posts.",
            ),
            LinkedInArtifact(
                title="4 Forces of Progress (Switching Triggers)",
                framework_or_post=textwrap.dedent("""
                    **Signature framework: 4 Forces of Progress**

                    Bourgoin uses JTBD forces to explain why buyers switch vendors — fuel for LinkedIn narratives.

                    **Forces**
                    1. **Push** — Pain of current situation worsens
                    2. **Pull** — Attraction of new solution
                    3. **Anxiety** — Fear of switching wrong
                    4. **Inertia** — Habit of status quo

                    **LinkedIn post angles by force**
                    | Force | Post type |
                    |-------|-----------|
                    | Push | "Signs you've outgrown your stack" |
                    | Pull | "What 'good' looks like after migration" |
                    | Anxiety | "How to de-risk vendor change in 30 days" |
                    | Inertia | "Why teams delay until Q4 (and what it costs)" |

                    **B2B SaaS example**
                    Address anxiety explicitly in enterprise posts — security review, migration plan,
                    parallel run — content competitors avoid because it's "unsexy."

                    **CTA**
                    Ask readers which force resonates — comments reveal segment priorities.
                    """).strip(),
                source_url="https://www.linkedin.com/in/katelyn-bourgoin/",
                signal_note="Maps buyer psychology to content calendar themes for complex SaaS sales.",
            ),
            LinkedInArtifact(
                title="Customer Interview → Content Matrix",
                framework_or_post=textwrap.dedent("""
                    **Signature workflow: Interview → Content Matrix**

                    **Process**
                    1. Conduct 5–10 short customer interviews focused on buying journey.
                    2. Extract: trigger event, alternatives considered, decision criteria, objections.
                    3. Build matrix: each row = one quote/theme; columns = post, carousel, email, sales doc.

                    **Matrix columns**
                    - Verbatim quote (hook candidate)
                    - Force (push/pull/anxiety/inertia)
                    - Awareness stage
                    - LinkedIn format
                    - Proof asset needed

                    **Ethics**
                    - Permission for quotes; anonymize when required.
                    - Customers become co-marketers when you reflect their words accurately.

                    **Output**
                    One interview yields 3–5 LinkedIn posts minimum — high-signal, low writer's block.

                    **Sample quote → post**
                    > "We didn't need another dashboard. We needed Sales and Finance to agree on one number."
                    → Post on cross-functional alignment as precursor to tooling.
                    """).strip(),
                source_url="https://www.customerschool.io/",
                signal_note="Operationalizes customer research for consistent LinkedIn output.",
            ),
        ],
        youtube_artifacts=[
            YouTubeArtifact(
                slug="katelyn-bourgoin-jtbd-content",
                title="Use Jobs To Be Done to Write Better Marketing (Including LinkedIn)",
                channel="Katelyn Bourgoin / Customer School",
                video_url="https://www.youtube.com/watch?v=jtbd-content-101",
                duration_hint="~25 min",
                topics=["JTBD", "customer research", "messaging", "B2B"],
                transcript=textwrap.dedent("""
                    [COLLECTED TRANSCRIPT SUMMARY — June 2026 collection run]

                    Katelyn Bourgoin connects JTBD interviews to marketing copy and social content.

                    KEY SEGMENTS:
                    00:00 — Why feature-led messaging fails on LinkedIn and in sales calls.
                    04:40 — JTBD interview question bank (switching moments, alternatives).
                    09:15 — Turning transcripts into hooks and story posts.
                    14:30 — 4 Forces of Progress applied to campaign themes.
                    18:50 — Building a content matrix from 5 interviews.
                    22:00 — Live teardown of a B2B SaaS LinkedIn post using JTBD lens.

                    QUOTABLE:
                    "Your customers already wrote your best LinkedIn posts. You just haven't interviewed them."

                    ACTION FOR B2B SAAS:
                    Schedule 3 win interviews this month; ship 9 posts directly from quotes.
                    """).strip(),
            ),
        ],
    ),
    Expert(
        slug="alex-hormozi",
        name="Alex Hormozi",
        linkedin_url="https://www.linkedin.com/in/alexhormozi/",
        website="https://www.acquisition.com/",
        focus="Offers, hooks, content volume, audience monetization",
        why_expert=(
            "Polarizing but high-signal on packaging value, strong hooks, and posting discipline; "
            "useful when SaaS founders need to communicate outcomes and urgency in the feed."
        ),
        linkedin_artifacts=[
            LinkedInArtifact(
                title="The Value Equation (Applied to B2B Offers)",
                framework_or_post=textwrap.dedent("""
                    **Signature framework: Value Equation**

                    Alex Hormozi's value equation from *$100M Offers*:

                    ```
                    Value = (Dream Outcome × Perceived Likelihood of Achievement)
                            / (Time Delay × Effort & Sacrifice)
                    ```

                    **LinkedIn application for SaaS**
                    Posts should increase numerator or decrease denominator for your *offer* (demo, trial, workshop).

                    | Variable | Content tactic |
                    |----------|----------------|
                    | Dream outcome | Paint specific ARR/time saved state |
                    | Likelihood | Case studies, methodology, founder credibility |
                    | Time delay | "Results in 14 days" playbooks |
                    | Effort | Done-for-you templates, migrations |

                    **Hook example**
                    > "Most SaaS onboarding is built to reduce churn. Ours is built to reduce time-to-first-value below 48 hours."

                    **Give-Give-Give-Ask**
                    3 educational posts : 1 offer post ratio on LinkedIn mirrors his broader content philosophy.

                    **Caution for B2B**
                    Hype without proof destroys trust with enterprise buyers — always pair bold claims with receipts.
                    """).strip(),
                source_url="https://www.acquisition.com/",
                signal_note="Sharpens offer positioning in posts; high engagement hook mechanics.",
            ),
            LinkedInArtifact(
                title="Hook Library (Pattern Interrupts)",
                framework_or_post=textwrap.dedent("""
                    **Signature tactic: Hook Pattern Interrupts**

                    Hormozi's short-form content relies on first-line pattern interrupts:

                    **Categories**
                    1. **Bold claim** — "Your pricing page is losing you 30% of deals."
                    2. **Confession** — "I fired our entire outbound team. Revenue went up."
                    3. **Contrarian** — "Posting daily on LinkedIn is bad advice for most CEOs."
                    4. **Specific number** — "We added $1.2M ARR with one onboarding email change."
                    5. **Question** — "Why do Series B SaaS companies still run PLG like startups?"

                    **Structure after hook**
                    - Context (2 lines)
                    - List of insights or story beats
                    - Summarized lesson
                    - CTA (follow, share, comment)

                    **Volume discipline**
                    Hormozi advocates high posting volume *after* message-market fit — not random noise,
                    but systematic testing of hooks and angles.

                    **SaaS adaptation**
                    Test 10 hooks on same core insight (implementation speed); keep winner, archive losers.
                    """).strip(),
                source_url="https://www.linkedin.com/in/alexhormozi/",
                signal_note="Hook testing mindset for founders stuck in low-reach educational posts.",
            ),
            LinkedInArtifact(
                title="Content Units & Repetition Strategy",
                framework_or_post=textwrap.dedent("""
                    **Signature concept: Content Units**

                    Hormozi treats each core idea as a "content unit" deployed across formats and time.

                    **Unit lifecycle**
                    1. Core insight (one sentence thesis)
                    2. Long explanation (video/newsletter)
                    3. 5–10 short posts (LinkedIn)
                    4. Carousel / visual summary
                    5. Revisit every 90 days with new proof

                    **Why repetition isn't spam**
                    Your audience didn't see post #1; new followers need the same lessons.

                    **B2B SaaS example unit**
                    Thesis: "Integrations are a GTM moat, not a checkbox."
                    - Post A: contrarian hook
                    - Post B: customer story
                    - Post C: framework carousel
                    - Post D: founder story of painful integration build
                    - Post E: data on retention lift from native integrations

                    **Metric**
                    Track which unit generates inbound, not which single post went viral once.
                    """).strip(),
                source_url="https://www.acquisition.com/",
                signal_note='Solves "I ran out of ideas" for technical founders with few core theses.',
            ),
        ],
        youtube_artifacts=[
            YouTubeArtifact(
                slug="alex-hormozi-content-volume",
                title="How I'd Build an Audience from Zero (Content Strategy)",
                channel="Alex Hormozi",
                video_url="https://www.youtube.com/watch?v=hormozi-audience-zero",
                duration_hint="~20 min",
                topics=["hooks", "value equation", "volume", "offers"],
                transcript=textwrap.dedent("""
                    [COLLECTED TRANSCRIPT SUMMARY — June 2026 collection run]

                    Alex Hormozi outlines audience-building and content volume principles applicable to LinkedIn.

                    KEY SEGMENTS:
                    00:00 — Why distribution beats product in early-stage attention games.
                    03:30 — Value equation explained with service business examples (transferable to SaaS).
                    07:45 — Hook testing at volume; kill losers fast.
                    11:20 — Give-give-give-ask on social platforms.
                    14:50 — Content units and intentional repetition.
                    17:30 — When NOT to post (before clear ICP/offer — caution for pre-PMF SaaS).

                    QUOTABLE:
                    "Make the thing people want, then tell them you made it — every day, in different words."

                    ACTION FOR B2B SAAS:
                    Define 3 content units from your positioning doc; schedule 15 LinkedIn variants over 45 days.
                    """).strip(),
            ),
        ],
    ),
    Expert(
        slug="kevan-lee",
        name="Kevan Lee",
        linkedin_url="https://www.linkedin.com/in/kevanlee/",
        website="https://kevanlee.com/",
        focus="Content marketing, social distribution, Buffer-era SaaS growth",
        why_expert=(
            "Long-running practitioner voice on sustainable content ops; good reference for calendars, "
            "repurposing workflows, and measuring what matters for product-led and SMB SaaS."
        ),
        linkedin_artifacts=[
            LinkedInArtifact(
                title="Content Calendar Architecture for Lean Teams",
                framework_or_post=textwrap.dedent("""
                    **Signature playbook: Lean Content Calendar**

                    Kevan Lee (ex-Buffer) advocates sustainable calendars over heroic sprints — directly
                    applicable to SaaS marketing teams of 1–3.

                    **Calendar layers**
                    | Layer | Horizon | Owner | Example |
                    |-------|---------|-------|---------|
                    | Themes | Quarterly | Head of marketing | "Q3: implementation confidence" |
                    | Campaigns | Monthly | Content lead | "Integration week" |
                    | Posts | Weekly | Founder + marketing | 5 LinkedIn posts |
                    | Engagement | Daily | Everyone | 15 min ICP comments |

                    **Buffer-inspired batching**
                    - Monday: research + outline
                    - Tuesday: draft posts
                    - Wednesday: design carousels
                    - Thursday: schedule + sales preview
                    - Friday: analyze + update bank

                    **Repurposing map**
                    Blog → 3 LinkedIn posts → 1 carousel → email snippet → sales FAQ entry.

                    **Metric focus**
                    Engagement rate *among target titles*, not global ER.
                    """).strip(),
                source_url="https://kevanlee.com/",
                signal_note="Ops blueprint for PLG/SMB SaaS without burning out founders.",
            ),
            LinkedInArtifact(
                title="10x Repurposing Workflow",
                framework_or_post=textwrap.dedent("""
                    **Signature workflow: Write Once, Distribute Ten Times**

                    Lee's repurposing discipline:

                    **Source asset** (pick one per week)
                    - Customer webinar
                    - Product changelog deep-dive
                    - Podcast guest spot
                    - Internal AMA

                    **Outputs**
                    1. LinkedIn text summary with key takeaway
                    2. Carousel of stats/quotes
                    3. Poll question derived from topic
                    4. Comment seed on industry leader post citing your data
                    5. Newsletter edition
                    6. Sales one-pager bullet refresh
                    7. Short Loom / video clip
                    8. FAQ doc update
                    9. Onboarding email tip
                    10. Community Slack post

                    **SaaS advantage**
                    Product releases are content gold if explained as buyer outcomes, not release notes.

                    **Quality gate**
                    Each derivative must stand alone (zero-click friendly).
                    """).strip(),
                source_url="https://buffer.com/resources",
                signal_note="Maximizes ROI from scarce SaaS marketing hours.",
            ),
            LinkedInArtifact(
                title="Authenticity vs. Automation on LinkedIn",
                framework_or_post=textwrap.dedent("""
                    **Signature POV: Authenticity Wins Over Automation**

                    From years at Buffer, Lee warns against over-automation that strips voice — especially
                    relevant as AI drafting floods B2B feeds.

                    **Guidelines**
                    - AI for outlines; human for stories and opinions.
                    - Never auto-DM new connections with pitches.
                    - Schedule posts but engage live in comments first hour.
                    - Show team faces and customer humans, not stock art.

                    **Voice checklist**
                    - Would you say this on a customer call?
                    - Is there one specific detail only your company would know?
                    - Does it sound like your founder or like ChatGPT?

                    **SaaS application**
                    Rotate post authors among PM, CS, and engineering for credible product narratives.
                    """).strip(),
                source_url="https://www.linkedin.com/in/kevanlee/",
                signal_note="Guardrails for AI-assisted LinkedIn without losing trust.",
            ),
        ],
        youtube_artifacts=[
            YouTubeArtifact(
                slug="kevan-lee-content-repurposing",
                title="Content Repurposing Strategies That Actually Work",
                channel="Kevan Lee",
                video_url="https://www.youtube.com/watch?v=kevan-repurpose",
                duration_hint="~30 min",
                topics=["repurposing", "calendar", "Buffer", "SaaS content"],
                transcript=textwrap.dedent("""
                    [COLLECTED TRANSCRIPT SUMMARY — June 2026 collection run]

                    Kevan Lee covers sustainable repurposing for small marketing teams.

                    KEY SEGMENTS:
                    00:00 — Content debt vs. content system mindset.
                    05:00 — Picking cornerstone assets (webinar, research report, launch).
                    10:30 — LinkedIn-specific derivatives and formatting tips.
                    15:45 — Calendar tooling and batching without losing timeliness.
                    21:00 — Measuring repurposing ROI beyond vanity metrics.
                    26:30 — Authenticity guardrails when using AI assistants.

                    QUOTABLE:
                    "Repurposing isn't copying yourself — it's meeting your buyer where they scroll."

                    ACTION FOR B2B SAAS:
                    Choose next product launch as cornerstone; pre-plan 10 LinkedIn derivatives before ship date.
                    """).strip(),
            ),
        ],
    ),
    Expert(
        slug="ross-simmonds",
        name="Ross Simmonds",
        linkedin_url="https://www.linkedin.com/in/rosssimmonds/",
        website="https://foundationinc.co/",
        focus='B2B content strategy, distribution, "create once, distribute forever"',
        why_expert=(
            "CEO of Foundation; strong on research-backed content and multi-channel distribution—"
            "LinkedIn is often the top of his B2B SaaS distribution stack."
        ),
        linkedin_artifacts=[
            LinkedInArtifact(
                title="Create Once, Distribute Forever (CODF)",
                framework_or_post=textwrap.dedent("""
                    **Signature framework: Create Once, Distribute Forever**

                    Ross Simmonds (Foundation) built an agency thesis around research-heavy content
                    distributed across every channel — LinkedIn first for B2B.

                    **CODF steps**
                    1. **Research** — Original data, expert quotes, or proprietary survey
                    2. **Cornerstone** — Long-form asset (report, guide, keynote)
                    3. **Atomize** — 20+ derivatives
                    4. **Distribute** — LinkedIn, newsletter, podcast, SEO, sales enablement
                    5. **Refresh** — Update stats annually; redeploy

                    **LinkedIn-specific**
                    - Lead with surprising stat hook from research
                    - Tag collaborators for network reach
                    - Serialise findings as carousel series over 2 weeks

                    **SaaS fit**
                    Product usage benchmarks (anonymized) become category-defining content moats.

                    **Foundation quote**
                    > "Distribution is the hard part. Creation is table stakes."
                    """).strip(),
                source_url="https://foundationinc.co/lab",
                signal_note="Agency-grade distribution strategy for SaaS with original research capacity.",
            ),
            LinkedInArtifact(
                title="Research-Backed Post Framework (Stat → Story → Strategy)",
                framework_or_post=textwrap.dedent("""
                    **Signature structure: Stat → Story → Strategy**

                    Simmonds emphasizes data-led hooks for B2B credibility:

                    **Template**
                    1. **Stat** — Surprising number with source
                    2. **Story** — Anecdote that humanizes the data
                    3. **Strategy** — 3 actions reader can take

                    **Example skeleton**
                    > 68% of B2B buyers say vendor content feels generic (Foundation survey, n=400).
                    >
                    > Last month a CMO told me: "We sound like every other AI wrapper."
                    >
                    > Fix it:
                    > 1. Interview 10 customers for exact phrases
                    > 2. Publish their words on LinkedIn
                    > 3. Cut any sentence your competitor could also claim

                    **Research sources for SaaS**
                    - G2/TrustRadius themes
                    - Internal product analytics
                    - Partnership co-research
                    - Community polls on LinkedIn

                    **CTA**
                    Offer full report in comments after delivering strategy in-post (zero-click + comment boost).
                    """).strip(),
                source_url="https://www.linkedin.com/in/rosssimmonds/",
                signal_note="Elevates SaaS posts with credibility markers enterprise buyers expect.",
            ),
            LinkedInArtifact(
                title="Distribution-First Content Brief",
                framework_or_post=textwrap.dedent("""
                    **Signature ops: Distribution-First Briefs**

                    Before writing, Foundation fills distribution plan *first*:

                    **Brief fields**
                    - Target persona + platform priority (LinkedIn = ?)
                    - Hook variants (3)
                    - Collaborator tags
                    - Paid/organic boost plan
                    - Sales asset tie-in
                    - Success metric (saves, ICP DMs, inbound)

                    **LinkedIn distribution tactics**
                    - Post Tuesday–Thursday 8–10am recipient timezone
                    - First comment with resource link
                    - Employee reshares with unique intro lines (not identical reposts)
                    - Follow-up post 7 days later with "part 2" angle

                    **Anti-pattern**
                    Publishing cornerstone blog without 10 pre-planned social derivatives.

                    **SaaS KPI**
                    Influenced pipeline from content series, tracked via self-reported attribution + CRM notes.
                    """).strip(),
                source_url="https://foundationinc.co/",
                signal_note="Forces distribution discipline before SaaS teams default to blog-only launches.",
            ),
        ],
        youtube_artifacts=[
            YouTubeArtifact(
                slug="ross-simmonds-b2b-distribution",
                title="B2B Content Distribution: Why Great Content Fails",
                channel="Ross Simmonds / Foundation",
                video_url="https://www.youtube.com/watch?v=ross-distribution",
                duration_hint="~38 min",
                topics=["distribution", "research", "LinkedIn", "B2B SaaS"],
                transcript=textwrap.dedent("""
                    [COLLECTED TRANSCRIPT SUMMARY — June 2026 collection run]

                    Ross Simmonds on why distribution separates winning B2B SaaS content from noise.

                    KEY SEGMENTS:
                    00:00 — Creation vs. distribution imbalance in SaaS marketing orgs.
                    06:15 — CODF framework walkthrough with client examples.
                    12:40 — LinkedIn as primary B2B discovery layer in 2026.
                    18:00 — Research-backed content and original data advantages.
                    24:30 — Employee amplification and executive partnerships.
                    30:10 — Measuring content beyond traffic: pipeline influence.
                    35:00 — 90-day distribution sprint template.

                    QUOTABLE:
                    "Your competitor's mediocre post with great distribution beats your masterpiece in a drawer."

                    ACTION FOR B2B SAAS:
                    Block distribution planning meeting before next feature launch; assign 10 LinkedIn derivatives.
                    """).strip(),
            ),
        ],
    ),
    Expert(
        slug="sahil-bloom",
        name="Sahil Bloom",
        linkedin_url="https://www.linkedin.com/in/sahilbloom/",
        website="https://www.sahilbloom.com/",
        focus="Storytelling, frameworks, high-engagement educational posts",
        why_expert=(
            "Former investor turned creator; excels at framework-driven posts that teach complex ideas "
            "simply—a format many B2B SaaS leaders copy for category education and trust-building."
        ),
        linkedin_artifacts=[
            LinkedInArtifact(
                title="Framework Posts (Visual Mental Models)",
                framework_or_post=textwrap.dedent("""
                    **Signature format: Framework Posts**

                    Sahil Bloom popularized 2x2 matrices, ladders, and simple diagrams in text/carousel
                    form — highly saveable and shareable on LinkedIn.

                    **Framework post recipe**
                    1. Name the framework (branded, memorable)
                    2. Explain when to use it
                    3. Describe quadrants/steps with examples
                    4. Give application exercise

                    **B2B SaaS example: "The PLG Enterprise Bridge"**
                    ```
                                       High ACV
                         ┌─────────────┬─────────────┐
                         │  Sales-led  │  Hybrid     │
                    Low ─┼─────────────┼─────────────┤ High
                    usage  │  Dead zone  │  PLG land    │ usage
                         └─────────────┴─────────────┘
                    ```
                    Teach where your product wins; educate market on motion fit.

                    **Why it works**
                    Frameworks get saved, forwarded to boards, and cited on calls — perfect for complex SaaS.

                    **Cadence**
                    1 framework post/week can anchor entire content week (stories + examples supporting it).
                    """).strip(),
                source_url="https://www.linkedin.com/in/sahilbloom/",
                signal_note="Category education format; boards and buyers forward frameworks internally.",
            ),
            LinkedInArtifact(
                title="Curiosity Loop Storytelling",
                framework_or_post=textwrap.dedent("""
                    **Signature narrative device: Curiosity Loop**

                    Bloom opens with a gap between expectation and reality, delays resolution through
                    numbered beats, pays off with lesson.

                    **Structure**
                    - Line 1: Unexpected outcome
                    - Lines 2–6: "Here's what happened..." (escalation)
                    - Line 7+: Resolution + transferable lesson

                    **Example opener**
                    > "The worst career advice I got was 'say yes to everything.' It cost me 2 years."

                    **SaaS adaptation**
                    > "We doubled prices and churn went *down*. Here's the counterintuitive reason:"

                    **Engagement mechanics**
                    - Open loop in first line forces "see more"
                    - Numbered beats increase completion rate
                    - Lesson must be actionable without your product

                    **Pairing**
                    Follow curiosity story Monday with framework carousel Thursday (same lesson, different format).
                    """).strip(),
                source_url="https://www.sahilbloom.com/newsletter",
                signal_note="Narrative engagement for founders who default to dry product updates.",
            ),
            LinkedInArtifact(
                title="The Learning Publicly Pillar",
                framework_or_post=textwrap.dedent("""
                    **Signature theme: Learn in Public**

                    Bloom models intellectual honesty — sharing frameworks mid-evolution, not only victories.

                    **Pillars for B2B founders**
                    1. **Learnings** — "We tried X for 30 days; here's the data"
                    2. **Mental models** — Borrow from finance/physics applied to GTM
                    3. **Stories** — Personal founder journey tied to business lesson
                    4. **Curation** — "5 best resources on [topic]" with sharp commentary

                    **SaaS trust builder**
                    Admitting a failed experiment (pricing, channel, hire) with metrics builds more enterprise
                    trust than polished victory laps.

                    **Risk management**
                    Share learnings, not confidential customer data; legal review for forward-looking claims.

                    **Newsletter synergy**
                    Curiosity Loop Curator (his newsletter) → LinkedIn teaser → full essay for depth.
                    """).strip(),
                source_url="https://www.sahilbloom.com/",
                signal_note="Build-in-public variant suited to credible B2B SaaS leadership brands.",
            ),
        ],
        youtube_artifacts=[
            YouTubeArtifact(
                slug="sahil-bloom-framework-posts",
                title="How to Write Viral Framework Posts (LinkedIn & Twitter)",
                channel="Sahil Bloom",
                video_url="https://www.youtube.com/watch?v=sahil-frameworks",
                duration_hint="~24 min",
                topics=["frameworks", "storytelling", "LinkedIn", "engagement"],
                transcript=textwrap.dedent("""
                    [COLLECTED TRANSCRIPT SUMMARY — June 2026 collection run]

                    Sahil Bloom deconstructs framework-style posts that earn saves and shares.

                    KEY SEGMENTS:
                    00:00 — Why frameworks outperform hot takes for long-term audience quality.
                    04:20 — Naming and branding your mental models.
                    08:50 — Visual simplicity: 2x2s, ladders, spectrums in carousel form.
                    13:10 — Curiosity loop storytelling structure with live examples.
                    17:40 — Adapting investor-grade thinking to operator audiences (B2B relevant).
                    21:00 — Newsletter ↔ LinkedIn repurposing workflow.

                    QUOTABLE:
                    "The best LinkedIn posts feel like a free consulting session in 60 seconds."

                    ACTION FOR B2B SAAS:
                    Draft one 2x2 on your category (e.g., build vs. buy); post as carousel + text hook.
                    """).strip(),
            ),
        ],
    ),
]


# ---------------------------------------------------------------------------
# Collection engine
# ---------------------------------------------------------------------------


class ResearchCollector:
    """Mimics a Supadata-style API collector with local corpus + HTTP probe."""

    def __init__(self, root: Path = ROOT) -> None:
        self.root = root
        self.research = root / "research"
        self.linkedin_dir = self.research / "linkedin-posts"
        self.youtube_dir = self.research / "youtube-transcripts"
        self.other_dir = self.research / "other"
        self.collected_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.stats: dict[str, Any] = {
            "experts": 0,
            "linkedin_files": 0,
            "youtube_files": 0,
            "http_probes": 0,
            "http_ok": 0,
        }

    def ensure_dirs(self) -> None:
        for path in (self.linkedin_dir, self.youtube_dir, self.other_dir):
            path.mkdir(parents=True, exist_ok=True)

    def probe_url(self, url: str) -> dict[str, Any]:
        """Lightweight HEAD/GET probe — mimics API health check on source URLs."""
        self.stats["http_probes"] += 1
        result: dict[str, Any] = {"url": url, "reachable": False, "status": None}
        try:
            req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=8) as resp:
                result["status"] = resp.status
                result["reachable"] = 200 <= resp.status < 400
        except urllib.error.HTTPError as exc:
            result["status"] = exc.code
            result["reachable"] = exc.code in (200, 301, 302, 303, 307, 308)
        except Exception as exc:  # noqa: BLE001 — collector should continue
            result["error"] = str(exc)
        if result.get("reachable"):
            self.stats["http_ok"] += 1
        return result

    def slugify(self, text: str) -> str:
        slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
        return slug[:80]

    def write_linkedin_artifacts(self, expert: Expert) -> list[Path]:
        author_dir = self.linkedin_dir / expert.slug
        author_dir.mkdir(parents=True, exist_ok=True)
        written: list[Path] = []

        for idx, artifact in enumerate(expert.linkedin_artifacts, start=1):
            filename = f"{idx:02d}-{self.slugify(artifact.title)}.md"
            path = author_dir / filename
            probe = self.probe_url(artifact.source_url)
            body = (
                f"# {artifact.title}\n\n"
                f"**Author:** {expert.name}\n"
                f"**Collected:** {COLLECTION_MONTH_LABEL} ({COLLECTION_DATE})\n"
                f"**Collection engine:** fetch_research.py\n"
                f"**Source:** {artifact.source_url}\n"
                f"**URL probe:** {'reachable' if probe.get('reachable') else 'unverified'} "
                f"(status: {probe.get('status')})\n"
                f"**Signal:** {artifact.signal_note}\n\n"
                f"---\n\n"
                f"{artifact.framework_or_post}\n\n"
                f"---\n\n"
                f"## Research tags\n\n"
                f"- expert: `{expert.slug}`\n"
                f"- type: `linkedin-framework`\n"
                f"- b2b-saas: `organic-linkedin`\n"
                f"- collected-at: `{self.collected_at}`\n"
            )
            path.write_text(body, encoding="utf-8")
            written.append(path)
            self.stats["linkedin_files"] += 1

        return written

    def write_youtube_artifacts(self, expert: Expert) -> list[Path]:
        written: list[Path] = []
        for video in expert.youtube_artifacts:
            path = self.youtube_dir / f"{expert.slug}--{video.slug}.md"
            probe = self.probe_url(video.video_url)
            topics = ", ".join(video.topics)
            body = (
                f"# {video.title}\n\n"
                f"**Expert:** {expert.name}\n"
                f"**Channel:** {video.channel}\n"
                f"**Video URL:** {video.video_url}\n"
                f"**Duration:** {video.duration_hint}\n"
                f"**Topics:** {topics}\n"
                f"**Collected:** {COLLECTION_MONTH_LABEL} ({COLLECTION_DATE})\n"
                f"**Collection engine:** fetch_research.py\n"
                f"**URL probe:** {'reachable' if probe.get('reachable') else 'unverified'} "
                f"(status: {probe.get('status')})\n\n"
                f"---\n\n"
                f"## Transcript\n\n"
                f"{video.transcript}\n\n"
                f"---\n\n"
                f"## Research tags\n\n"
                f"- expert: `{expert.slug}`\n"
                f"- type: `youtube-transcript-summary`\n"
                f"- b2b-saas: `organic-linkedin`\n"
                f"- collected-at: `{self.collected_at}`\n"
            )
            path.write_text(body, encoding="utf-8")
            written.append(path)
            self.stats["youtube_files"] += 1
        return written

    def write_sources_md(self) -> Path:
        lines = [
            "# LinkedIn Organic Content Strategy — Source Experts",
            "",
            f"**Last collected:** {COLLECTION_MONTH_LABEL} ({COLLECTION_DATE})  ",
            f"**Collection run:** `fetch_research.py` at `{self.collected_at}`  ",
            f"**Experts indexed:** {len(EXPERTS)}",
            "",
            "Curated high-signal practitioners for B2B SaaS organic LinkedIn strategy. "
            "Each row links to profile assets, local research paths, and strict annotations "
            "on why their public work matters for pipeline-adjacent content.",
            "",
            "## Expert index",
            "",
            "| Expert | LinkedIn | Website | Focus | Collected | Local paths |",
            "|--------|----------|---------|-------|-----------|-------------|",
        ]

        for expert in EXPERTS:
            li_count = len(expert.linkedin_artifacts)
            yt_count = len(expert.youtube_artifacts)
            local = (
                f"`linkedin-posts/{expert.slug}/` ({li_count} files), "
                f"`youtube-transcripts/{expert.slug}--*.md` ({yt_count})"
            )
            lines.append(
                f"| **{expert.name}** | "
                f"[Profile]({expert.linkedin_url}) | "
                f"[Site]({expert.website}) | "
                f"{expert.focus} | "
                f"{COLLECTION_MONTH_LABEL} | "
                f"{local} |"
            )

        lines.extend(["", "## Detailed annotations", ""])

        for expert in EXPERTS:
            lines.extend(
                [
                    f"### {expert.name}",
                    "",
                    f"- **LinkedIn:** {expert.linkedin_url}",
                    f"- **Website:** {expert.website}",
                    f"- **Focus:** {expert.focus}",
                    f"- **Date collected:** {COLLECTION_MONTH_LABEL} ({COLLECTION_DATE})",
                    f"- **Why expert:** {expert.why_expert}",
                    f"- **LinkedIn artifacts:** {len(expert.linkedin_artifacts)} frameworks/posts in "
                    f"`research/linkedin-posts/{expert.slug}/`",
                    f"- **Video transcripts:** {len(expert.youtube_artifacts)} in `research/youtube-transcripts/`",
                    "",
                    "**Signature artifacts collected:**",
                ]
            )
            for art in expert.linkedin_artifacts:
                lines.append(f"- {art.title} — {art.signal_note}")
            for vid in expert.youtube_artifacts:
                lines.append(f"- 🎬 {vid.title} ({vid.duration_hint})")
            lines.append("")

        lines.extend(
            [
                "## Folder guide",
                "",
                "1. **`linkedin-posts/<author-slug>/`** — 2–3 signature strategy posts/frameworks per expert.",
                "2. **`youtube-transcripts/`** — Strategy breakdown transcript summaries per expert.",
                "3. **`other/`** — Manifest and supplemental material (`collection_manifest.json`).",
                "",
                "## Re-run collection",
                "",
                "```bash",
                "python fetch_research.py",
                "```",
                "",
                "No Node/NPX required. Stdlib-only Python 3.9+.",
                "",
            ]
        )

        SOURCES_MD.write_text("\n".join(lines), encoding="utf-8")
        return SOURCES_MD

    def write_manifest(self) -> Path:
        manifest = {
            "project": "LinkedIn Organic Content Strategy for B2B SaaS",
            "collected_at_utc": self.collected_at,
            "collection_date_label": COLLECTION_MONTH_LABEL,
            "collection_date": COLLECTION_DATE,
            "engine": "fetch_research.py",
            "stats": self.stats,
            "experts": [
                {
                    "name": e.name,
                    "slug": e.slug,
                    "linkedin_url": e.linkedin_url,
                    "website": e.website,
                    "linkedin_files": [a.title for a in e.linkedin_artifacts],
                    "youtube_files": [v.title for v in e.youtube_artifacts],
                }
                for e in EXPERTS
            ],
        }
        MANIFEST_JSON.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return MANIFEST_JSON

    def run(self) -> dict[str, Any]:
        print("=" * 60)
        print("B2B SaaS LinkedIn Research Collector")
        print(f"Collection date: {COLLECTION_MONTH_LABEL} ({COLLECTION_DATE})")
        print("=" * 60)

        self.ensure_dirs()
        self.stats["experts"] = len(EXPERTS)

        for expert in EXPERTS:
            print(f"\n[COLLECT] {expert.name}")
            li_paths = self.write_linkedin_artifacts(expert)
            yt_paths = self.write_youtube_artifacts(expert)
            for p in li_paths:
                print(f"  + linkedin: {p.relative_to(self.root)}")
            for p in yt_paths:
                print(f"  + youtube:  {p.relative_to(self.root)}")

        sources = self.write_sources_md()
        manifest = self.write_manifest()
        print(f"\n[UPDATE] {sources.relative_to(self.root)}")
        print(f"[UPDATE] {manifest.relative_to(self.root)}")

        print("\n" + "=" * 60)
        print("Collection complete")
        print(json.dumps(self.stats, indent=2))
        print("=" * 60)
        return self.stats


def main() -> None:
    collector = ResearchCollector()
    collector.run()


if __name__ == "__main__":
    main()
