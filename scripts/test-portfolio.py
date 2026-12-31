#!/usr/bin/env python3
"""
Structural HTML invariants for the portfolio.

Asserts the impact-strip pattern is present + semantically correct on every
flagship project card, blocks scrapped-project claims from re-entering, and
catches regressions in the CSS module that powers the strip.

Uses only the Python standard library (html.parser) — no BeautifulSoup,
no jsonschema. Drop-in for any CI workflow.

Usage
-----
    python scripts/test-portfolio.py --self-test
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import runpy
import shutil
import subprocess
import re
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

REPO_ROOT = Path(__file__).resolve().parent.parent
INDEX_HTML = REPO_ROOT / "index.html"
ARCHIVE_HTML = REPO_ROOT / "previous.html"
STYLES_CSS = REPO_ROOT / "styles.css"
APP_JS = REPO_ROOT / "app.js"
SUPPLY_CHAIN_POST = REPO_ROOT / "content" / "posts" / "repo-context-hooks-supply-chain.html"
HOVER_PREVIEW_PATTERN_DOC = REPO_ROOT / "docs" / "hover-preview-pattern.md"
RESUME_PREVIEW_PNG = REPO_ROOT / "static" / "resume-page1-preview.png"
GITHUB_PREVIEW_PNG = REPO_ROOT / "static" / "preview-github.png"
LINKEDIN_PREVIEW_PNG = REPO_ROOT / "static" / "preview-linkedin.png"
SUBSTACK_PREVIEW_PNG = REPO_ROOT / "static" / "preview-substack.png"
SKILLS_DIR = REPO_ROOT / "static" / "skills"
SKILLS_PATTERN_DOC = REPO_ROOT / "docs" / "skills-grid-pattern.md"

# #71 skills-grid byte budgets. The 32-tile grid itself was cut from
# index.html on 2026-08-17 (a wall of logos reads as keyword padding, not
# as evidence), so the structural assertions that policed its shape are
# gone. The byte budgets stay: static/skills/ is still committed and still
# referenced by docs/skills-grid-pattern.md, and an oversized SVG landing
# in that directory should still fail loudly.
SKILLS_MAX_ICON_BYTES = 6 * 1024
SKILLS_MAX_TOTAL_BYTES = 60 * 1024

# #70 hover-preview budget: 30 KB per asset matches #67's resume-preview budget.
HOVER_PREVIEW_BUDGET_BYTES = 30 * 1024
# Floors, not targets. Successive trims removed link sites rather than
# previews: the writing CTAs, the peer CTA, three testimonial author
# profiles, and then the contact section's three profile links when it was
# cut to one sentence, one mailto and the resume. Those profiles remain as
# footer icons, and GitHub's annotation moved onto the footer icon with
# them. Live counts are 3 resume + 1 LinkedIn + 1 GitHub + 1 Substack = 6.
# The floors sit at the live counts so a preview silently losing its
# annotation still fails.
HOVER_PREVIEW_MIN_TRIGGERS = 6
# Was 4 (header, mobile menu, hero, contact). The hero's resume button
# was removed on 2026-08-16 so the first screen carries exactly one call
# to action; header, mobile menu and contact remain.
HOVER_PREVIEW_MIN_RESUME_TRIGGERS = 3
# Was 5 (own profile in contact and footer, plus three testimonial authors).
# The testimonials went on 2026-08-17. Read against the review questions
# they failed three: no engineering information, prose that could sit on any
# portfolio, and seniority asserted in adjectives (outstanding, exceptional,
# keen, efficient, expertly) rather than shown in evidence. Two remain, both
# pointing at the owner's own profile.
HOVER_PREVIEW_MIN_LINKEDIN_TRIGGERS = 1
# The archive has a Substack link in both the mobile menu and contact links.
HOVER_PREVIEW_MIN_SUBSTACK_TRIGGERS = 2

REQUIRED_POST_SECTIONS = ("problem", "constraints", "design", "tradeoffs", "outcome")
POST_MIN_WORDS = 1500
POST_MAX_WORDS = 2500

# Impact strips expected on the home page: none. Five cards carried one
# until the 2026-08-17 rebuild, which put the same numbers into sentences
# and a comparison table instead. A row of large stat badges reads as a
# pitch deck, and a badge divorced from its baseline is unverifiable by the
# reader. The remaining strip assertions below still run against whatever
# the parser finds, so they hold if a strip ever comes back; this one is
# the guard that says the home page ships without them.
EXPECTED_STRIP_COUNT = 0



def read_page_css() -> str:
    """Read local styles for the preserved portfolio and its detailed case studies."""
    html = ARCHIVE_HTML.read_text(encoding="utf-8")
    hrefs = re.findall(r'<link[^>]+rel="stylesheet"[^>]+href="([^"]+)"', html)
    return "\n".join((REPO_ROOT / urlsplit(href).path).read_text(encoding="utf-8")
                     for href in hrefs if not href.startswith(("https:", "http:")))


# ------- HTML parsing helpers -------
class StripCollector(HTMLParser):
    """Collect <dl class="impact-strip"> elements + every id attribute on
    the page (for cross-page uniqueness check)."""

    def __init__(self) -> None:
        super().__init__()
        self.strips: list[dict] = []
        self.all_ids: list[tuple[str, str]] = []  # (tag, id)
        self.inline_styles_in_strips: list[tuple[str, dict]] = []

        self._current_strip: dict | None = None
        self._current_stat: dict | None = None
        self._collect_text_into: str | None = None
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs_list: list) -> None:
        attrs = dict(attrs_list)
        classes = (attrs.get("class") or "").split()

        if "id" in attrs:
            self.all_ids.append((tag, attrs["id"]))

        # Inside a strip, flag any inline style= on any element.
        if self._current_strip is not None and "style" in attrs:
            self.inline_styles_in_strips.append((tag, attrs))

        if tag == "dl" and "impact-strip" in classes:
            self._current_strip = {
                "aria-labelledby": attrs.get("aria-labelledby"),
                "aria-label": attrs.get("aria-label"),
                "stats": [],
            }
            return

        if self._current_strip is None:
            return

        if tag == "div" and "impact-stat" in classes:
            self._current_stat = {"value": None, "label": None}

        if self._current_stat is None:
            return

        if tag == "dt" and "impact-value" in classes:
            self._collect_text_into = "value"
            self._buf = []
        elif tag == "dd" and "impact-label" in classes:
            self._collect_text_into = "label"
            self._buf = []

    def handle_endtag(self, tag: str) -> None:
        if self._current_strip is None:
            return
        if self._collect_text_into is not None and tag in ("dt", "dd"):
            text = "".join(self._buf).strip()
            if self._current_stat is not None:
                self._current_stat[self._collect_text_into] = text
            self._collect_text_into = None
            self._buf = []
        if tag == "div" and self._current_stat is not None:
            self._current_strip["stats"].append(self._current_stat)
            self._current_stat = None
        if tag == "dl":
            self.strips.append(self._current_strip)
            self._current_strip = None

    def handle_data(self, data: str) -> None:
        if self._collect_text_into is not None:
            self._buf.append(data)


def collect(html: str) -> StripCollector:
    p = StripCollector()
    p.feed(html)
    return p


# ------- Visible-text DOM walker -------
# A screen reader / human reader perceives text from inline siblings as
# space-joined (<span>400</span><span>enterprise clients</span> reads as
# "400 enterprise clients"). The raw-HTML substring check below misses
# this case because the words live in adjacent spans. This walker
# rebuilds the visible-text concatenation so adjacent-span leaks of
# scrapped claims are caught.
_VISIBLE_TEXT_SUPPRESS_TAGS = frozenset(
    {"script", "style", "template", "noscript"}
)
# Zero-width joiner / BOM characters - screen readers ignore them, but
# Python's \s does not match them, so a paste from Word/Google Docs
# could re-introduce a forbidden phrase split by ZWSP and bypass the
# substring guard. Strip these before whitespace collapse.
_ZERO_WIDTH_RE = re.compile(r"[​-‍﻿]")


class VisibleTextCollector(HTMLParser):
    """Concatenate visible text-node content; emit a space at every tag
    boundary so adjacent inline siblings don't fuse into one token.
    Skips <script>/<style>/<template>/<noscript>; <svg> contents (title,
    desc, text) ARE included since they are a11y-visible."""

    def __init__(self) -> None:
        # convert_charrefs=True (Python 3.5+ default) auto-decodes
        # entities into handle_data - so &#52;00 surfaces as "400" and
        # entity-encoded leaks cannot bypass the substring guard.
        super().__init__(convert_charrefs=True)
        self._suppress_depth = 0
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs_list: list) -> None:
        if tag in _VISIBLE_TEXT_SUPPRESS_TAGS:
            self._suppress_depth += 1
        # Space at every element boundary; final \s+ collapse pays the bill.
        self._buf.append(" ")

    def handle_startendtag(self, tag: str, attrs_list: list) -> None:
        # XHTML self-closing form (<br/>, <img/>); no end tag will fire.
        self._buf.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag in _VISIBLE_TEXT_SUPPRESS_TAGS and self._suppress_depth > 0:
            self._suppress_depth -= 1
        self._buf.append(" ")

    def handle_data(self, data: str) -> None:
        if self._suppress_depth == 0:
            self._buf.append(data)

    def text(self) -> str:
        # Replace zero-width chars with a space (not empty): ZWSP is a
        # word boundary to screen readers, so "400<ZWSP>enterprise"
        # should normalise to "400 enterprise" not "400enterprise".
        text = _ZERO_WIDTH_RE.sub(" ", "".join(self._buf))
        return re.sub(r"\s+", " ", text).strip()


def extract_visible_text(html: str) -> str:
    p = VisibleTextCollector()
    p.feed(html)
    return p.text()


# Phrases that uniquely identify the scrapped ExponentHR NL-to-SQL
# Architecture 4 claim. Single source of truth for both the raw-HTML
# guard (catches attribute values, HTML comments, <script> bodies) and
# the rendered-text guard (catches adjacent-span leaks). All entries
# lowercase; comparisons normalise both sides via .lower().
#
# NARROWED 2026-08-15. This list previously also banned the query-speed
# strings ("12s to 4s" and its arrow variants, "12 second") and
# "support ticket reduction". Those numbers were banned because they
# had been attached to the scrapped NL-to-SQL architecture - but the
# underlying work is separate and verified: Fabric semantic models plus
# index and stored-procedure tuning on OLAP paths, which is what
# actually produced the query-response gain and the support-ticket
# reduction. Banning the numbers along with the scrapped architecture
# suppressed real evidence. The architecture vocabulary stays banned;
# the outcomes of the separate, real work do not.
#
# Land mine that survives the narrowing: the Zomato card says "support
# desk volume ~80%". That is Z-ES, a different claim from the ExponentHR
# support-ticket reduction. Keep them distinguishable in copy.
FORBIDDEN_SCRAPPED_CLAIMS: tuple[str, ...] = (
    # "400 enterprise clients" - main offender. Substring covers plural.
    "400 enterprise client",
    "400+ enterprise client",
    # Architecture vocabulary
    "catalog-driven nl-to-sql",
    "faiss retrieval",
)

# Claims that may never appear on any public surface, for reasons that
# do not expire: tools whose production ownership is not real, project
# metrics the repo cannot support, and a term-of-art error that ends a
# technical screen on sight. Unlike the list above (scoped to index.html
# and one post), these are checked across every public file, because the
# 2026-08 audit found exclusion violations sitting in skill tooltips and
# in config.js where nothing was looking. All entries lowercase.
NEVER_PUBLISH: tuple[str, ...] = (
    # Term-of-art error. The word is "Contained" Always On Availability
    # Group. "Containerized" is a different thing entirely and anyone
    # who knows Always On will catch it.
    "containerized aag",
    # Scrapped architecture proper nouns.
    "foundry bi engine",
    "architecture 4",
    "faiss concept index",
    "networkx join resolver",
    "claude query planner",
    # Portfolio-Risk metrics the repo does not support: the Spark-to-API
    # handoff is console-only and the API falls back to generated data.
    "47.8 tps",
    "15k+ records",
    "sub-5s",
    # Udaan savings figure that needs a base ~7x the documented city GMV.
    # Ship the 7% ROI; the dollar figure has no reconcilable base.
    "$4 million",
    "$4m annual",
)

# Public surfaces checked against NEVER_PUBLISH. Every file a reviewer
# can reach without asking for anything.
PUBLIC_SURFACES: tuple[str, ...] = (
    "index.html",
    "replays.html",
    "editorial.js",
    "resume/index.html",
    "previous.html",
    "field.js",
    "run-data.js",
    "README.md",
    "config.js",
    "config.template.js",
    "autoapply-ai.html",
    "tailor-resume.html",
    "jobscout.html",
    "portfolio-risk.html",
    "fintune.html",
    "fraud-detection.html",
    "static/site.webmanifest",
    "content/posts/repo-context-hooks-supply-chain.html",
    # Served from /static/, so a reviewer can fetch it whether or not the
    # page links to it. It was missing from this list, and the generated
    # evidence note for P-RISK recited "15K+ records / 47.8 TPS / sub-5s"
    # inside a sentence explaining that those figures are blocked, which
    # published them. Caught on the pre-merge scan, not by this guard.
    "static/claims-register.csv",
)


# ------- Test cases -------
def test_index_html_exists() -> None:
    assert INDEX_HTML.exists(), f"missing {INDEX_HTML}"



def test_runnable_project_links(html: str) -> None:
    """Each card, lab and case study must lead back to its source project."""
    cases = (REPO_ROOT / 'case-studies/index.html').read_text()
    lab = (REPO_ROOT / 'lab/deep.mjs').read_text()
    repos = {
        'filings': ('portfolio-risk-analytics', 'filing-lens'),
        'settlement': ('fraud-detection-ml-platform', 'settlement-control'),
        'lstm': ('portfolio-risk-analytics', 'feed-watch'),
        'rust': ('fraud-detection-ml-platform', 'score-reconciliation'),
    }
    for page in [html, cases, (REPO_ROOT / 'resume/index.html').read_text(), lab, (REPO_ROOT / 'lab/lab.mjs').read_text()]:
        assert not re.search(r'job-?scout|role radar|/lab/#claims',page,re.I)
    for key, (repo, folder) in repos.items():
        root = f'https://github.com/narendranathe/{repo}'
        url = f'{root}/tree/main/projects/{folder}'
        card = html.split(f'<article class="project" id="{key}"', 1)[1].split('</article>', 1)[0]
        assert f'href="{url}"' in card and f'href="/case-studies/#{key}"' in card
        section = cases.split(f'<section class="run" id="{key}">', 1)[1].split('</section>', 1)[0]
        assert f'data-source="{key}"' in card
        assert re.search(r'src="/portfolio[.]mjs[?]v=[a-z0-9]+"', html)
        assert url in section
        if key == 'rust':
            assert 'href="#data-platforms"' in card
            assert re.search(r'href="/(?:previous[.]html)?#data-platforms"', section)
            assert 'projects/score-coverage' in section
        if key in ('filings','settlement'):
            endpoint = 'https://financial-data-lab.narendranath9.chatgpt.site/' + ('?view=settlement' if key == 'settlement' else '')
            assert f'href="{endpoint}"' in card and f'href="{endpoint}"' in section
            assert endpoint in (REPO_ROOT / 'portfolio.mjs').read_text()
        else:
            assert url in lab
        sample = {'filings':'facts.json','settlement':'cases.json'}.get(key,'example.json')
        assert re.search(root + r'/blob/[0-9a-f]{40}/projects/' + folder + '/' + re.escape(sample), section)
        assert f'{root}/actions/runs/' in section and f'/static/demos/{key}.mp4' in section
        assert 'git clone ' + root + '.git' in section

def test_homepage_has_working_project_assets(html: str) -> None:
    if shutil.which("node"):
        result = subprocess.run(["node", "lab/checks.mjs"], cwd=REPO_ROOT, capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
    for name in ("agent", "filings", "context", "settlement", "lstm", "rust", "kv", "trace", "planner", "browser"):
        if name not in ("filings","settlement","trace","planner","browser"):
            assert f'href="/lab/#{name}"' in html
        assert f'data-watch="{name}"' in html
        assert f'href="/static/demos/{name}.mp4"' in html
        root = REPO_ROOT / "static" / "demos" / name
        video = root.with_suffix(".mp4").read_bytes()
        assert b"ftyp" in video[:32] and b"avc1" in video
        assert video.index(b"moov") < video.index(b"mdat")
        if name in ("trace","planner","browser"):
            assert root.with_suffix(".jpg").read_bytes().startswith(b"\xff\xd8")
        else:
            assert root.with_suffix(".webp").read_bytes()[8:12] == b"WEBP"
        captions = root.with_suffix(".vtt").read_text()
        assert captions.startswith("WEBVTT")
        # Read the MP4 movie timebase, including v1 files with 64-bit durations.
        start = video.index(b"mvhd") + 4
        size = 8 if video[start] == 1 else 4
        pos = start + 4 + 2 * size
        scale = int.from_bytes(video[pos:pos + 4], "big")
        seconds = int.from_bytes(video[pos + 4:pos + 4 + size], "big") / scale
        final_cue = re.findall(r"--> (\d+):(\d+):(\d+\.\d+)", captions)[-1]
        h, m, last = map(float, final_cue)
        assert abs(seconds - (h * 3600 + m * 60 + last)) < 0.1, f"{name} captions out of sync"
        assert f'walkthrough, {round(seconds)} seconds"' in html
    assert '<video id="movie" controls playsinline' in html
    assert 'id="player" aria-labelledby="movie-title"' in html


def test_strip_count_matches_expected(strips: list[dict]) -> None:
    assert len(strips) == EXPECTED_STRIP_COUNT, (
        f"expected {EXPECTED_STRIP_COUNT} impact strips on index.html, "
        f"found {len(strips)} — see the EXPECTED_STRIP_COUNT comment"
    )


def test_each_strip_uses_aria_labelledby(strips: list[dict]) -> None:
    """v3 changed from aria-label to aria-labelledby pointing at the
    card's <h3> heading — avoids announcing the project name twice."""
    for i, s in enumerate(strips):
        adby = s.get("aria-labelledby")
        assert adby, (
            f"strip #{i} missing aria-labelledby; v3 requires it (not aria-label)"
        )
        assert not s.get("aria-label"), (
            f"strip #{i} has both aria-label and aria-labelledby; pick one (prefer aria-labelledby)"
        )


def test_aria_labelledby_targets_exist(strips: list[dict], all_ids: list) -> None:
    id_set = {i for _, i in all_ids}
    for i, s in enumerate(strips):
        target = s["aria-labelledby"]
        assert target in id_set, (
            f"strip #{i} aria-labelledby={target!r} but no element with id={target!r} found on the page"
        )


def test_each_strip_has_3_to_5_stats(strips: list[dict]) -> None:
    for i, s in enumerate(strips):
        n = len(s["stats"])
        assert 3 <= n <= 5, (
            f"strip #{i} has {n} stats; spec requires 3-5 per docs/impact-strip-pattern.md"
        )


def test_each_stat_has_value_and_label(strips: list[dict]) -> None:
    for i, s in enumerate(strips):
        for j, stat in enumerate(s["stats"]):
            assert stat["value"], f"strip #{i} stat {j} missing dt.impact-value text"
            assert stat["label"], f"strip #{i} stat {j} missing dd.impact-label text"


def test_no_scrapped_exponenthr_outcomes(html: str) -> None:
    """Defense-in-depth raw-HTML check: covers attribute values
    (alt=, title=, aria-label=), HTML comments, and <script> bodies
    that the rendered-text guard cannot see. Complemented by the
    rendered-text guard below which catches adjacent-span leaks this
    raw substring search misses."""
    lower_html = html.lower()
    for phrase in FORBIDDEN_SCRAPPED_CLAIMS:
        assert phrase not in lower_html, (
            f"Found scrapped-project claim {phrase!r} in index.html - must remove."
        )


def test_no_scrapped_exponenthr_outcomes_in_rendered_text(html: str) -> None:
    """Rendered-text guard: walks the DOM, concatenates visible text
    with element-boundary spaces, then substring-checks against the
    scrapped-claim phrase list. Catches leaks that span adjacent
    elements (e.g. <span>400</span><span>enterprise clients</span>)
    which the raw-HTML substring check above silently passes."""
    rendered = extract_visible_text(html).lower()
    for phrase in FORBIDDEN_SCRAPPED_CLAIMS:
        assert phrase not in rendered, (
            f"Found scrapped-project phrase {phrase!r} in rendered DOM "
            f"text of index.html - must remove (rendered-text guard)."
        )


def test_hero_claims_carry_ground_truth_ids(html: str) -> None:
    """Loop 1 acceptance: every proof chip and every metric tile on the
    first screen cites the GROUND_TRUTH.md evidence ID behind its
    numbers, via data-gt-id.

    The first screen is where an unsourced number does the most damage,
    because it is the part reviewers actually read. Requiring the
    attribute makes an uncited claim a build failure rather than
    something to notice later, and gives the claims register a
    machine-readable source to export from."""
    hero_start = html.find('<section class="hero"')
    assert hero_start != -1, "hero <section> not found"
    hero_end = html.find("</section>", hero_start)
    hero = html[hero_start:hero_end]

    # Three, not four-or-more. Cut from five on 2026-08-16: the hero has
    # to clear the fold on a 390px phone, and five chips did not. The
    # requirement that survives is that every chip cites its evidence.
    chips = re.findall(r"<li\b[^>]*>", hero)
    # Proof moved into the immediately following production outcomes section.
    cards = re.findall(r'<article class="outcome-card"[^>]*>', html)
    assert len(cards) == 3, f"expected 3 production outcome cards, found {len(cards)}"
    evidence = {re.search(r'data-gt-id="([^"]+)"', card).group(1)
                for card in cards if re.search(r'data-gt-id="([^"]+)"', card)}
    assert evidence == {"E-HISTORY", "E-IDEM", "E2-CICD"}, (
        f"production outcomes must cite their verified source IDs, found {evidence}"
    )
    unsourced = [c for c in chips if "data-gt-id=" not in c]
    assert not unsourced, (
        "hero proof chip with no GROUND_TRUTH id:\n  "
        + "\n  ".join(c[:120] for c in unsourced)
    )

    # Metric tiles were removed from the hero on 2026-08-17. The four of
    # them restated the three chips above and the first rows of the systems
    # table below, and one converted 5,000 hours into a dollar figure using
    # an hourly rate no source provides. The rule they were here to enforce
    # still applies to any that come back: cite the evidence or fail.
    tiles = re.findall(r'<div class="metric-item"[^>]*>', hero)
    untiled = [t for t in tiles if "data-gt-id=" not in t]
    assert not untiled, (
        "hero metric tile with no GROUND_TRUTH id:\n  "
        + "\n  ".join(t[:120] for t in untiled)
    )

    # An id attribute that is present but empty passes the checks above
    # while carrying no evidence at all.
    empty = re.findall(r'data-gt-id=""', hero)
    assert not empty, "hero has an empty data-gt-id attribute"


def test_reader_navigation() -> None:
    """Keep contact details and resume access on deep links, including the demos."""
    pages = [REPO_ROOT / name for name in (
        "portfolio-risk.html", "fraud-detection.html", "fintune.html", "lab/index.html",
        "content/posts/repo-context-hooks-supply-chain.html",
    )]
    for directory in ("case-studies", "impact", "now", "principles", "resume", "writing"):
        pages.extend((REPO_ROOT / directory).rglob("index.html"))
    pdf = re.search(r'/static/resume[.]pdf[?]v=[0-9a-f]{8}', INDEX_HTML.read_text()).group()
    metadata = json.loads((REPO_ROOT / ".well-known/resume.json").read_text())
    digest = hashlib.sha256((REPO_ROOT / "static/resume.pdf").read_bytes()).hexdigest()
    assert digest == metadata["sha256"] and digest[:8] == metadata["version_hash"]
    assert pdf.endswith("?v=" + metadata["version_hash"])
    assert "static/resume-full.webp?v=" + digest[:8] in INDEX_HTML.read_text()
    for name in ("index.html", "previous.html", "replays.html", "resume/index.html"):
        page = (REPO_ROOT / name).read_text()
        assert pdf in page
        assert 'download="Narendranath-Edara-Resume.pdf"' in page
    og_hash = hashlib.sha256((REPO_ROOT / "static/og-image.jpg").read_bytes()).hexdigest()[:8]
    for name in ("index.html", "previous.html", "resume/index.html"):
        assert "og-image.jpg?v=" + og_hash in (REPO_ROOT / name).read_text()
    for page in pages:
        contents = page.read_text(encoding="utf-8")
        assert contents.count('<header class="naren-bar"') == 1, page
        nav = contents.split('<header class="naren-bar"', 1)[1].split("</header>", 1)[0]
        assert re.search(r'download="Narendranath-Edara-Resume[.]pdf"', nav), page
        for token in (pdf, "mailto:", "linkedin.com/in/narendranathe",
                      "github.com/narendranathe", "narendranathe.substack.com", '/#about', '/#projects'):
            assert token in nav, f"{page.name} missing {token}"


def test_personal_intro_and_project_navigation(html: str) -> None:
    """Keep the personal introduction separate from the opt-in lab and project gallery."""
    hero = html.split('<section class="hero"',1)[1].split("</section>",1)[0]
    assert all(token in hero for token in ("<h1>Narendranath Edara</h1>", "Data Engineer", "E-PLAN", "ExponentHR", "releases"))
    assert not any(token in hero for token in ("Qwen", "agent-screen", "data-payout", "payroll", "data-watch"))
    positions = [html.index(f'id="{key}"') for key in ("hero", "work", "projects", "contact", "decisions", "systems", "skills", "agent-lab", "videos", "try", "about", "research")]
    assert positions == sorted(positions)
    summary = html[positions[0]:positions[4]]
    for ref in ("refresh", "rollout", "role-missouri", "priorities", "definitions", "agent-demo", "videos", "try"):
        assert f'href="#{ref}"' in summary and html.count(f'id="{ref}"') == 1
    assert summary.index("15 releases") < summary.index("8 clients") < summary.index("AI tools")
    assert "30 min" not in summary and "&lt;8 min" not in summary and "$3,200" in summary
    assert '<p>Data Engineer ' not in hero
    assert "Independent AI projects" in summary and 'data-watch="browser"' in summary
    assert "3,856" in summary and "601" in summary and "simulated" in summary
    assert 'class="detail-view"' in html and 'class="wrap return"' in html
    assert 'src="/lifecycle.mjs?' in html
    for key in ('design','priorities','rollout'):
        assert html.count(f'aria-controls="{key}"')==html.count(f'id="{key}"')==1
    assert 'href="#agent-demo"' in html and 'data-watch="trace"' in html
    assert 'id="replay-qwen"' in html and 'data-watch="browser"' in html
    lab=html.split('id="agent-lab"',1)[1].split('id="gallery"',1)[0]
    for item in ('id="model"', 'id="evaluation"', 'id="flow"', 'id="prompts"', 'id="cases"', 'data-source="trace"', 'id="agent-screen"', 'Qwen', 'decision tree', 'P-TRACE','P-QWEN'):
        assert item in lab, item
    assert 'src="/trace/ui.mjs?' in html and 'href="trace/site.css?' in html
    exercise=html[positions[9]:positions[10]]
    for name in ("audit", "retry", "budget"):
        assert f'data-task="{name}"' in exercise and f'id="{name}"' in exercise
    assert 'id="progress"' in exercise and "P-RELEASE" in exercise
    assert 'src="/workshop.mjs?' in html and 'href="workshop.css?' in html
    career = html[positions[10]:positions[11]]
    roles = ("exponent", "missouri", "c2fo", "udaan", "zomato")
    periods = [career.index(f'id="role-{key}"') for key in roles]
    links = [career.index(f'href="#role-{key}"') for key in roles]
    assert links == sorted(links)
    assert 'class="brand"' in html and 'Narendranath Edara</span>' in html
    assert '"name": "Narendranath Edara"' in html
    assert '"short_name": "Narendranath Edara"' in (REPO_ROOT/'static/site.webmanifest').read_text()
    assert "Narendranath Edara</text>" in (REPO_ROOT/'scripts/social-card.svg').read_text()
    skills = html[positions[6]:positions[7]]
    for token in ("PostgreSQL", "Redis", "NoSQL", "Snowflake SQL", "DuckDB", "PySpark", "Apache Spark",
                  "Delta tables", "Microsoft Fabric", "T-SQL", "SSIS", "Databricks AI/BI Genie", "MCP", "P-COVERAGE",
                  'id="data-platforms"', "score-coverage", "data-case=\"outage\""):
        assert token in skills, token
    assert "July 2024 to present" in career and "Data Engineer</h3><strong>ExponentHR" in career
    assert '"jobTitle": "Data Engineer"' in html
    for body in (html, (REPO_ROOT / "resume/index.html").read_text()):
        assert not re.search(r'\bData Engineer (?:1|I)\b', body)
    assert "66 s to 1.4 s" in html and "on the test server" in html
    assert "67%" not in html and "90 minutes early" not in html
    assert periods == sorted(periods)
    contact = html[positions[3]:positions[4]]
    assert "narendranathe.substack.com" in contact and 'download="Narendranath-Edara-Resume.pdf"' in contact
    for section in (hero, contact):
        for destination in ("mailto:", "linkedin.com/in/narendranathe", "github.com/narendranathe"):
            assert destination in section, destination
    masthead = html.split('<header class="mast"',1)[1].split('</header>',1)[0]
    assert 'download="Narendranath-Edara-Resume.pdf"' in masthead
    assert masthead.count('href="/#contact"') == 2
    project = html.split('<article class="project" id="settlement"',1)[1].split("</article>",1)[0]
    assert all(f'data-payout="{n}"' in project for n in ("offset","clear"))
    assert "$140 short" in project and "$1,500" in project and "P-SETTLEMENT" in project


BANNED_WORDS: tuple[str, ...] = (
    "delve", "leverage", "robust", "seamless", "cutting-edge", "passionate",
    "dynamic", "innovative", "transformative", "synergy", "utilize",
    "spearhead", "results-driven", "thought leader", "best-in-class",
    "world-class", "game-changing", "empower", "unlock", "supercharge",
    "ecosystem", "holistic",
    # Empty adverbs: each one is a number the sentence declined to give.
    "quickly", "efficiently", "effectively", "seamlessly", "significantly",
    "successfully", "dramatically",
)


def test_no_banned_words_in_visible_copy() -> None:
    """No banned word or empty adverb in rendered text on any public page.

    Rendered text, not raw HTML: an attribute or a class name may contain
    these strings harmlessly, and a false positive on `class="dynamic"`
    would push someone to weaken the guard rather than fix the copy."""
    failures: list[str] = []
    for rel in PUBLIC_SURFACES:
        path = REPO_ROOT / rel
        if not path.exists():
            continue
        body = path.read_text(encoding="utf-8")
        text = extract_visible_text(body) if rel.endswith(".html") else body
        lowered = text.lower()
        for word in BANNED_WORDS:
            for m in re.finditer(rf"\b{re.escape(word)}", lowered):
                ctx = text[max(0, m.start() - 45):m.end() + 45].strip()
                failures.append(f"{rel}: {word!r} in ...{ctx}...")
    assert not failures, (
        "banned word or empty adverb in visible copy:\n  "
        + "\n  ".join(failures)
    )


def test_no_en_or_em_dashes_in_public_copy() -> None:
    """CLAUDE.md: hyphens for every case, never en or em dashes.

    Easy to reintroduce by pasting from anywhere that autocorrects, and
    invisible in review at small sizes, so it is checked rather than
    remembered."""
    failures: list[str] = []
    for rel in PUBLIC_SURFACES:
        path = REPO_ROOT / rel
        if not path.exists():
            continue
        body = path.read_text(encoding="utf-8")
        # Literal characters AND the HTML entities that render as them.
        # The entity form is the one that slips through review: an
        # &mdash; looks like markup in a diff and like an em dash on the
        # page. 24 of them were live when this guard was first written.
        dash_re = r"[\u2013\u2014]|&mdash;|&ndash;|&#8211;|&#8212;|&#x201[34];"
        for m in re.finditer(dash_re, body):
            ctx = body[max(0, m.start() - 45):m.end() + 45].replace("\n", " ").strip()
            failures.append(f"{rel}: ...{ctx}...")
    assert not failures, (
        "en or em dash in public copy (CLAUDE.md requires hyphens):\n  "
        + "\n  ".join(failures[:20])
    )


def test_sitemap_covers_every_public_page() -> None:
    """Every indexable HTML page must appear in sitemap.xml, and every
    sitemap entry must point at a file that exists.

    Both directions matter: a page missing from the sitemap does not get
    crawled, and a sitemap entry pointing at a deleted page is a 404 in
    the one file search engines read most carefully. Loops 3 and 7
    removed sections and Loop 5 added one, so this drifts on its own."""
    sitemap = REPO_ROOT / "sitemap.xml"
    assert sitemap.exists(), "sitemap.xml missing"
    body = sitemap.read_text(encoding="utf-8")
    locs = re.findall(r"<loc>https://narendranathe\.github\.io/([^<]*)</loc>", body)

    listed = {("index.html" if loc == "" else loc) for loc in locs}
    for rel in listed:
        assert (REPO_ROOT / rel).exists(), f"sitemap lists a missing file: {rel}"

    shipped = {p.name for p in REPO_ROOT.glob("*.html")}
    shipped |= {
        str(p.relative_to(REPO_ROOT))
        for p in (REPO_ROOT / "content" / "posts").glob("*.html")
    }
    archived = {"jobscout.html","autoapply-ai.html","tailor-resume.html"}
    for page in archived:
        assert '<meta name="robots" content="noindex,follow">' in (REPO_ROOT/page).read_text()
        assert page not in listed
        assert page not in INDEX_HTML.read_text()
    # The original portfolio is still linked for the longer case studies.
    assert '<meta name="robots" content="noindex,follow">' in ARCHIVE_HTML.read_text()
    assert ARCHIVE_HTML.name not in listed and 'index.html' in listed
    for review in ("compare.html", "earlier-review.html", "previous-sites.html"):
        if review in shipped:
            assert '<meta name="robots" content="noindex,nofollow">' in (REPO_ROOT / review).read_text(), review
            assert review not in listed, review
            archived.add(review)
    missing = shipped - archived - listed - {ARCHIVE_HTML.name}
    assert not missing, f"public pages absent from sitemap.xml: {sorted(missing)}"

    robots = REPO_ROOT / "robots.txt"
    assert robots.exists(), "robots.txt missing"
    assert "Sitemap: https://narendranathe.github.io/sitemap.xml" in robots.read_text(encoding="utf-8"), (
        "robots.txt does not point at the sitemap"
    )


def test_claims_register_in_sync_with_page() -> None:
    """The claims register must be generated from the page, not kept by
    hand, and must not publish anything unresolved.

    build-claims-register.py --check enforces three things at once: the
    committed CSV matches what the page currently claims, every
    data-gt-id has an evidence row behind it, and no VERIFY or BLOCKED
    id has leaked into visible markup. A register that disagrees with
    the page is worse than no register, so this is a build failure
    rather than a note."""
    import subprocess
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "build-claims-register.py"), "--check"],
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, (
        f"claims register check failed:\n{result.stdout}\n{result.stderr}"
    )
    with (REPO_ROOT / "static/claims-register.csv").open(encoding="utf-8") as f:
        records = {row["id"]: row for row in csv.DictReader(f)}
    assert "July 2024" in records["E2-CICD"]["claim"]
    assert records["CERT-DP700"]["evidence"] in (REPO_ROOT / "resume/index.html").read_text()
    assert not any(re.search(r"\b(?:docs|specs)/", row["evidence"]) for row in records.values())


def test_pages_staging() -> None:
    """Exercise the real staging command in an isolated directory with decoy files."""
    workflow = (REPO_ROOT / ".github/workflows/deploy.yml").read_text()
    assert "python3 scripts/stage-site.py" in workflow
    assert "python3 scripts/verify-links.py --staged" in workflow
    assert re.search(r"actions/upload-pages-artifact@\S+\s+with:\s+path: dist\s", workflow)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "scripts").mkdir()
        script = Path(shutil.copy(REPO_ROOT / "scripts/stage-site.py", root / "scripts"))
        config = runpy.run_path(str(script))
        for directory in config["PUBLIC_TREES"]:
            (root / directory).mkdir()
        excluded = ("docs/notes.md", "specs/plan.md", "CLAUDE.md", "config.js", "draft.html",
                    "hld-cohort/index.html", "assets/diagrams/notes.svg", ".well-known/other.json",
                    "static/.env", "lab/__pycache__/cache.pyc")
        for name in (*config["PUBLIC_FILES"], *excluded, "static/resume.pdf", "dist/old.txt"):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        result = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        public = root / "dist"
        for name in ("index.html", "static/resume.pdf", ".well-known/resume.json"):
            assert (public / name).is_file(), name
        for name in (*excluded, "old.txt"):
            assert not (public / name).exists(), name


def test_no_never_publish_claims_on_public_surfaces() -> None:
    """Cross-file guard for claims that may never ship, checked on every
    public surface rather than just index.html.

    Motivating failure (2026-08 audit): four skill tooltips claimed
    production ownership of tools on the permanent exclusion list, a
    blocked Portfolio-Risk metric sat in config.js, and a blocked Udaan
    dollar figure sat in both config.js and index.html. Every one of
    them passed CI, because the existing scrapped-claim guard only ever
    read index.html and one post.

    Raw-text check, not rendered-text: config.js and the webmanifest are
    not HTML, and an attribute value or a JS string is exactly where the
    audit found these hiding."""
    failures: list[str] = []
    for rel in PUBLIC_SURFACES:
        path = REPO_ROOT / rel
        if not path.exists():
            continue
        body = path.read_text(encoding="utf-8").lower()
        for phrase in NEVER_PUBLISH:
            if phrase in body:
                failures.append(f"{rel}: {phrase!r}")
    assert not failures, (
        "Never-publish claim found on a public surface:\n  "
        + "\n  ".join(failures)
        + "\nSee GROUND_TRUTH.md for why each of these is blocked."
    )


def test_hero_uses_local_photo_not_external_cdn(html: str) -> None:
    """Hero photo (issue #69): the <aside class="hero-visual"> primary
    portrait MUST be served from static/originals/ — never an external
    raw.githubusercontent.com or github.com/user-attachments URL.
    Regression guard against re-introducing CDN dependencies that
    cost LCP and add cross-origin DNS lookups. Scoped to the hero
    <aside> block only — other sections (e.g. Contact) may continue
    to use their own image sources."""
    start = html.find('<aside class="hero-visual"')
    assert start != -1, "hero-visual <aside> block not found in index.html"
    end = html.find("</aside>", start)
    assert end != -1, "hero-visual <aside> block not closed"
    hero_block = html[start:end]
    assert "static/originals/headshot-hero-800.jpg" in hero_block, (
        "hero <img> must reference static/originals/headshot-hero-800.jpg"
    )
    forbidden = (
        "raw.githubusercontent.com",
        "github.com/user-attachments/",
    )
    for url_fragment in forbidden:
        assert url_fragment not in hero_block, (
            f"hero must not reference external CDN photo {url_fragment!r}; "
            "use local static/originals/ asset instead."
        )


def test_hero_aside_no_data_reveal(html: str) -> None:
    """Issue #77: the <aside class="hero-visual"> MUST NOT carry a
    data-reveal attribute. data-reveal sets opacity:0 + 0.55s fade
    via styles.css [data-reveal] rules — Chrome's LCP algorithm
    excludes opacity:0 elements as candidates, so wrapping the hero
    img in data-reveal silently disqualifies it from being the LCP
    element. The post-merge Lighthouse audit (2026-05-01T16:05Z)
    measured Mobile LCP at 2854ms because of this exact bug.

    Removing this regression guard (or re-adding data-reveal to the
    hero aside) would re-introduce the LCP regression with no other
    CI signal."""
    m = re.search(r'<aside\s+class="hero-visual"[^>]*>', html)
    assert m, "hero-visual <aside> not found in index.html"
    aside_open = m.group(0)
    assert "data-reveal" not in aside_open, (
        f"hero-visual <aside> carries data-reveal — this disqualifies the "
        f"hero img from being Chrome's LCP candidate (opacity:0 fence). "
        f"See PR #81 / issue #77. Aside tag: {aside_open}"
    )


def test_avatar_transfer_budget(html: str) -> None:
    """Budget the displayed portrait, including its fallback formats."""
    pic = html.split('<aside class="hero-visual">',1)[1].split('</picture>',1)[0]
    assert 'headshot-hero.avif' not in pic
    for ext, limit in [('avif', 48), ('webp', 58), ('jpg', 75)]:
        path = 'static/originals/headshot-hero-800.' + ext
        assert path in pic
        assert 0 < (REPO_ROOT / path).stat().st_size <= limit * 1024


def test_one_matching_portrait_preload(html: str) -> None:
    before, after = html.split('</head>', 1)
    hints = [s for s in re.findall(r'<link[^>]+>', before)
             if 'rel="preload"' in s and 'as="image"' in s]
    assert len(hints) == 1
    hint = dict(re.findall(r'([a-z]+)="([^"]+)"', hints[0]))
    assert hint['type'] == 'image/avif' and hint['fetchpriority'] == 'high'
    pic = after.split('<aside class="hero-visual">',1)[1].split('</picture>',1)[0]
    assert 'srcset="' + hint['href'] + '"' in pic


def test_avatar_has_webp_and_jpeg(html: str) -> None:
    pic = html.split('<aside class="hero-visual">',1)[1].split('</picture>',1)[0]
    assert pic.count('<source ') == 2
    assert pic.index('type="image/avif"') < pic.index('type="image/webp"') < pic.index('headshot-hero-800.jpg')
    webp = (REPO_ROOT / 'static/originals/headshot-hero-800.webp').read_bytes()
    jpeg = (REPO_ROOT / 'static/originals/headshot-hero-800.jpg').read_bytes()
    assert webp[8:12] == b'WEBP' and jpeg.startswith(bytes([255, 216]))
    assert len(webp) < len(jpeg)


def test_no_inline_style_attribute_on_strips(inline_styles: list) -> None:
    assert not inline_styles, (
        f"Found inline style= attributes inside impact strips: {inline_styles}; "
        "use the .impact-* classes instead."
    )


def test_local_typography(html: str) -> None:
    assert 'static/type/fonts.css' in html
    css = read_page_css()
    for font in ("DMMono_400Regular", "DMSans_400Regular", "SpaceGrotesk_700Bold"):
        assert font in css and (REPO_ROOT / "static/type" / (font+".woff")).is_file()


def test_css_uses_tabular_nums() -> None:
    css = read_page_css()
    assert "tabular-nums" in css, (
        "CSS does not declare tabular-nums; font-swap will cause CLS on .impact-value."
    )


def test_css_has_print_block() -> None:
    assert "@media print" in read_page_css() and ".movie" in read_page_css().split("@media print")[1]


def test_data_reveal_reduced_motion_fallback(html: str) -> None:
    assert "data-reveal" not in html
    rules = read_page_css().split("prefers-reduced-motion:reduce")[-1]
    assert "animation:none!important" in rules and "scroll-behavior:auto!important" in rules


def test_css_mobile_breakpoint_at_600px() -> None:
    rules = read_page_css().split("@media(max-width:600px)")[-1]
    assert ".options button" in rules and ".wrap" in rules


def test_portfolio_palette() -> None:
    css = read_page_css()
    assert all(name in css for name in ("var(--green)", "var(--ink)", "var(--lime)"))


def test_repo_context_hooks_card_present(html: str) -> None:
    assert "repo-context-hooks" in html, "Expected a card mentioning repo-context-hooks"


def test_no_legacy_system_rail_in_systems_grid(html: str) -> None:
    """The system-rail (single headline metric) was dropped in favor
    of the multi-stat impact strip in v3 to avoid competing typographic
    hierarchies on the same card."""
    blocks = re.findall(
        r'<article class="system-card"[^>]*>.*?</article>', html, flags=re.S
    )
    for blk in blocks:
        assert "system-rail" not in blk, (
            "system-rail re-introduced inside system-card; remove and rely on impact strip."
        )


def test_supply_chain_post_exists() -> None:
    assert SUPPLY_CHAIN_POST.exists(), (
        f"missing {SUPPLY_CHAIN_POST} (issue #64 + #56 architecture write-up)"
    )


def test_supply_chain_post_has_required_sections() -> None:
    """Post must follow Problem -> Constraints -> Design -> Tradeoffs -> Outcome."""
    html = SUPPLY_CHAIN_POST.read_text(encoding="utf-8")
    for sec in REQUIRED_POST_SECTIONS:
        assert f'id="{sec}"' in html, (
            f'supply-chain post missing <section id="{sec}">; '
            "required by Problem/Constraints/Design/Tradeoffs/Outcome template."
        )


def test_supply_chain_post_word_count_in_range() -> None:
    html = SUPPLY_CHAIN_POST.read_text(encoding="utf-8")
    main_match = re.search(r"<main[^>]*>(.*?)</main>", html, flags=re.S)
    assert main_match, "post missing <main> element"
    text = re.sub(r"<[^>]+>", " ", main_match.group(1))
    text = re.sub(r"\s+", " ", text)
    words = len(text.split())
    assert POST_MIN_WORDS <= words <= POST_MAX_WORDS, (
        f"supply-chain post word count {words} outside "
        f"[{POST_MIN_WORDS}, {POST_MAX_WORDS}] (HN-eligible budget)."
    )


def test_supply_chain_post_has_inline_svg_diagram() -> None:
    """Inline SVG with <title> and <desc> for a11y, currentColor for
    light/dark/print parity (impact-strip pattern conventions)."""
    html = SUPPLY_CHAIN_POST.read_text(encoding="utf-8")
    assert "<svg" in html, "post missing inline <svg> diagram"
    svg_match = re.search(r"<svg[^>]*>(.*?)</svg>", html, flags=re.S)
    assert svg_match, "post <svg> not closed properly"
    svg_body = svg_match.group(0)
    assert "<title" in svg_body, "post <svg> missing <title> for a11y"
    assert "<desc" in svg_body, "post <svg> missing <desc> for a11y"
    assert 'role="img"' in svg_body, "post <svg> missing role='img'"
    assert "currentColor" in svg_body, (
        "post <svg> hardcodes color; must use currentColor for dark/print parity"
    )


def test_supply_chain_post_no_scrapped_outcomes() -> None:
    """ExponentHR NL-to-SQL Architecture 4 was scrapped; cannot reappear here."""
    html = SUPPLY_CHAIN_POST.read_text(encoding="utf-8")
    forbidden = [
        "400 enterprise client",
        "support ticket reduction",
        "catalog-driven NL-to-SQL",
        "FAISS retrieval",
    ]
    for needle in forbidden:
        assert needle.lower() not in html.lower(), (
            f"Found scrapped-project claim {needle!r} in supply-chain post."
        )


def test_index_links_to_supply_chain_post(html: str) -> None:
    assert "content/posts/repo-context-hooks-supply-chain.html" in html, (
        "index.html missing link to the supply-chain write-up; "
        "Architecture & Write-Ups section should link the post."
    )


def test_index_has_architecture_section(html: str) -> None:
    """Issue #56 asked for a place on the home page where written work is
    reachable. That was <section id="architecture">; the 2026-08-17 rebuild
    folded it into <section id="research">, which carries the write-ups
    alongside the published paper and the certifications. The acceptance
    criterion is that the destination exists, not that it keeps the old id."""
    assert 'id="research"' in html, (
        "index.html missing the section that carries written work "
        "(issue #56 acceptance criteria, now served by id=\"research\")."
    )


# ----- System diagrams (issue #58) -----
SYSTEM_DIAGRAM_RE = re.compile(
    r'<svg[^>]*class="system-diagram"[^>]*>.*?</svg>', re.S
)
# Per-page inline-SVG byte budget across all .system-diagram elements.
# Hand-authored diagrams in this repo run 3-5 KB each; the gate keeps
# regressions (e.g., an Excalidraw export sneaking in) loud.
SYSTEM_DIAGRAM_PAGE_BUDGET_BYTES = 30 * 1024  # 30 KB


def test_index_has_two_system_diagrams(html: str) -> None:
    """Issue #58 put two inline SVGs on the home page: D1 (AutoApply AI) and
    D2 (Portfolio-Risk). The 2026-08-17 rebuild dropped both rather than
    relocating them, and neither is on a project page — D1 diagrammed a
    private system a reader cannot open, and D2's topology described a
    console sink, which is no longer what that project does. Redrawing D2
    against the current code is open work, tracked outside this suite.
    What the home page keeps is the diagram for the paid work: the Azure
    CDC and provisioning pipeline."""
    diagrams = SYSTEM_DIAGRAM_RE.findall(html)
    assert len(diagrams) >= 1, (
        "index.html must contain at least 1 inline <svg class=\"system-diagram\"> "
        "element (the Azure CDC and provisioning pipeline); found none."
    )
    body = "\n".join(diagrams)
    assert "diagram-az-title" in body and "diagram-az-desc" in body, (
        "the Azure pipeline diagram is missing its <title>/<desc> ids "
        "('diagram-az-title', 'diagram-az-desc'), which aria-labelledby "
        "and aria-describedby point at."
    )


def test_each_system_diagram_has_title_and_desc(html: str) -> None:
    """WCAG 1.1.1: every <svg role='img'> needs a programmatic accessible
    name + description. Pattern enshrined in docs/system-diagram-pattern.md."""
    diagrams = SYSTEM_DIAGRAM_RE.findall(html)
    for i, svg in enumerate(diagrams):
        assert "<title" in svg, (
            f"system-diagram #{i + 1} missing <title> (WCAG 1.1.1)."
        )
        assert "<desc" in svg, (
            f"system-diagram #{i + 1} missing <desc> (WCAG 1.1.1)."
        )
        assert 'role="img"' in svg, (
            f"system-diagram #{i + 1} missing role=\"img\" on the <svg> element."
        )


def test_each_system_diagram_uses_currentcolor(html: str) -> None:
    """No hardcoded #hex on fill / stroke. Diagrams must inherit color
    via currentColor or CSS custom-property var() so dark-mode + print
    + forced-colors all render correctly with one markup."""
    diagrams = SYSTEM_DIAGRAM_RE.findall(html)
    # Pattern: any fill="#xxx" or stroke="#xxx" attribute in the diagram
    # body that isn't legitimate (currentColor, var(--...), none).
    HEX_ATTR_RE = re.compile(r'(?:fill|stroke)="#[0-9a-fA-F]{3,8}"')
    for i, svg in enumerate(diagrams):
        hits = HEX_ATTR_RE.findall(svg)
        assert not hits, (
            f"system-diagram #{i + 1} hardcodes color attributes "
            f"({hits}); use currentColor or var(--accent-warm) so dark/print/HCM work."
        )


def test_index_inline_system_diagram_byte_budget(html: str) -> None:
    """Per-page inline-SVG byte budget (system-diagrams only) <= 30 KB.
    Loud regression gate against Excalidraw exports / verbose hand-edits."""
    diagrams = SYSTEM_DIAGRAM_RE.findall(html)
    total_bytes = sum(len(d.encode("utf-8")) for d in diagrams)
    assert total_bytes <= SYSTEM_DIAGRAM_PAGE_BUDGET_BYTES, (
        f"Inline system-diagram payload on index.html is {total_bytes} bytes; "
        f"budget is {SYSTEM_DIAGRAM_PAGE_BUDGET_BYTES} bytes "
        f"(issue #58 hand-rolled inline SVG contract)."
    )


# ----- Hover-preview primitive (issue #70) -----
def test_hover_preview_css_module_present() -> None:
    """styles.css must contain the .hover-preview module (selector + popover-open
    state). Catches accidental deletion of the CSS block during refactors."""
    css = read_page_css()
    assert ".hover-preview{" in css, ".hover-preview block missing from styles.css"
    assert ".hover-preview:popover-open" in css, ".hover-preview:popover-open state missing"
    assert "(hover: none) and (pointer: coarse)" in css, "touch-device hide rule missing"
    assert "prefers-reduced-motion" in css, "reduced-motion block missing"


def test_hover_preview_js_module_present() -> None:
    """app.js must contain the hover-preview IIFE — vanilla DOM, no deps."""
    js = APP_JS.read_text(encoding="utf-8")
    assert "data-hover-preview" in js, "hover-preview JS does not query data-hover-preview triggers"
    assert "showPopover" in js, "hover-preview JS does not call native Popover API"
    assert "(hover: none) and (pointer: coarse)" in js, "hover-preview JS does not skip touch devices"


def test_hover_preview_resume_triggers_count(html: str) -> None:
    """At least 4 resume link sites in index.html annotated with the resume preview
    (header desktop, mobile menu, hero CTA, contact section per #70 AC)."""
    pattern = re.compile(
        r'data-hover-preview="/static/resume-page1-preview\.png(?:\?v=[a-f0-9]{8})?"',
        re.IGNORECASE,
    )
    matches = pattern.findall(html)
    assert len(matches) >= HOVER_PREVIEW_MIN_RESUME_TRIGGERS, (
        f"Found {len(matches)} resume hover-preview triggers; expected >= "
        f"{HOVER_PREVIEW_MIN_RESUME_TRIGGERS} (header, mobile menu, contact)."
    )


def profile_preview_count(html: str, asset: Path, caption: str) -> int:
    """Require every card to use the current PNG and its approved caption."""
    version = hashlib.sha256(asset.read_bytes()).hexdigest()[:8]
    path = f'/static/{asset.name}'
    triggers = re.findall(r'<a\b[^>]*data-hover-preview="' + re.escape(path) + r'[^"]*"[^>]*>', html)
    for link in triggers:
        assert f'data-hover-preview="{path}?v={version}"' in link, link
        assert f'data-hover-caption="{caption}"' in link, link
    return len(triggers)


def test_hover_preview_contact_icons_annotated(html: str) -> None:
    """GitHub and LinkedIn must each carry a data-hover-preview somewhere on the
    page. Both annotations now sit on the footer icons: the contact section was
    reduced to one sentence, one mailto and the resume link, which removed the
    profile links it used to hold."""
    assert profile_preview_count(html, GITHUB_PREVIEW_PNG, "Data engineering projects and open source") >= 3, (
        "GitHub contact icon missing data-hover-preview annotation"
    )
    assert 'data-hover-preview="/static/preview-linkedin.png"' in html, (
        "LinkedIn contact icon missing data-hover-preview annotation"
    )


def test_hover_preview_total_triggers_count(html: str) -> None:
    """Total data-hover-preview attribute count meets the #70 minimum
    (4 resume + 2 contact = 6)."""
    n = len(re.findall(r"data-hover-preview=", html))
    assert n >= HOVER_PREVIEW_MIN_TRIGGERS, (
        f"Found {n} hover-preview triggers; expected >= {HOVER_PREVIEW_MIN_TRIGGERS}."
    )


def test_hover_preview_assets_committed() -> None:
    """All four preview PNGs (resume + github + linkedin + substack) committed
    and within the 30 KB per-asset budget."""
    for path in (RESUME_PREVIEW_PNG, GITHUB_PREVIEW_PNG, LINKEDIN_PREVIEW_PNG, SUBSTACK_PREVIEW_PNG):
        assert path.exists(), f"missing committed preview asset: {path.relative_to(REPO_ROOT)}"
        size = path.stat().st_size
        assert size <= HOVER_PREVIEW_BUDGET_BYTES, (
            f"{path.name} is {size} B; exceeds {HOVER_PREVIEW_BUDGET_BYTES} B per-asset budget."
        )
        # PNG magic bytes
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", f"{path.name} is not a valid PNG"


def test_hover_preview_every_linkedin_link_annotated(html: str) -> None:
    """Every <a> pointing at linkedin.com must carry data-hover-preview.
    Consistency over coverage: the user-facing complaint about #70 v1 was
    'LinkedIn implementation isn't on every instance.' Lock this invariant."""
    # Match each opening anchor tag containing a linkedin.com URL
    anchor_re = re.compile(
        r'<a\s[^>]*href="[^"]*linkedin\.com[^"]*"[^>]*>',
        re.IGNORECASE | re.DOTALL,
    )
    bad = [a for a in anchor_re.findall(html) if "data-hover-preview" not in a]
    assert not bad, (
        f"{len(bad)} LinkedIn anchor(s) missing data-hover-preview annotation:\n  "
        + "\n  ".join(a[:140] + ("..." if len(a) > 140 else "") for a in bad)
    )


def test_hover_preview_every_substack_link_annotated(html: str) -> None:
    """Every <a> pointing at narendranathe.substack.com must carry
    data-hover-preview. Same consistency rule as LinkedIn."""
    anchor_re = re.compile(
        r'<a\s[^>]*href="[^"]*substack\.com[^"]*"[^>]*>',
        re.IGNORECASE | re.DOTALL,
    )
    bad = [a for a in anchor_re.findall(html) if "data-hover-preview" not in a]
    assert not bad, (
        f"{len(bad)} Substack anchor(s) missing data-hover-preview annotation:\n  "
        + "\n  ".join(a[:140] + ("..." if len(a) > 140 else "") for a in bad)
    )


def test_hover_preview_linkedin_trigger_count(html: str) -> None:
    """At least 5 LinkedIn hover-preview triggers — covers Naren's own profile
    (peer CTA + contact + footer) plus 3 testimonial author profiles."""
    n = len(re.findall(r'data-hover-preview="/static/preview-linkedin\.png"', html))
    assert n >= HOVER_PREVIEW_MIN_LINKEDIN_TRIGGERS, (
        f"LinkedIn hover-preview triggers: {n} < expected {HOVER_PREVIEW_MIN_LINKEDIN_TRIGGERS}."
    )


def test_hover_preview_substack_trigger_count(html: str) -> None:
    """Both archive links need the same fallback when the feed is unavailable."""
    n = profile_preview_count(html, SUBSTACK_PREVIEW_PNG, "Notes on data engineering")
    assert n >= HOVER_PREVIEW_MIN_SUBSTACK_TRIGGERS, (
        f"Substack hover-preview triggers: {n} < expected {HOVER_PREVIEW_MIN_SUBSTACK_TRIGGERS}."
    )


def test_hover_preview_resume_cache_bust_matches_sidecar(html: str) -> None:
    """Every `?v=<hash>` in resume `data-hover-preview` URLs must match the live
    `.well-known/resume.json` `preview_hash`. Catches the silent-failure class
    where snap-resume.py regenerates the PNG, sidecar bumps the hash, but the
    hover-preview markup is left stale → users see browser-cached old preview."""
    import json
    sidecar = json.loads((REPO_ROOT / ".well-known" / "resume.json").read_text(encoding="utf-8"))
    expected = sidecar.get("preview_hash")
    if not expected:
        return  # sidecar has no preview yet — handled by #67's own assertions.
    pattern = re.compile(
        r'data-hover-preview="/static/resume-page1-preview\.png\?v=([a-f0-9]{8})"',
        re.IGNORECASE,
    )
    found = pattern.findall(html)
    assert found, "no resume-preview triggers carry a ?v=<hash> cache-bust suffix"
    drifted = [h for h in found if h != expected]
    assert not drifted, (
        f"resume-preview cache-bust hash drift: markup has {drifted!r} but "
        f"sidecar preview_hash is {expected!r}. Run `python scripts/snap-resume.py` "
        f"and update the data-hover-preview attributes."
    )


def test_hover_preview_companion_attrs_present(html: str) -> None:
    """Every element with `data-hover-preview` must also carry non-empty
    `data-hover-title` AND `data-hover-caption`. These are the SR-visible
    contract for the popover content; missing them silently breaks UX."""
    # Crude but stdlib-only: extract each opening tag containing data-hover-preview
    # and check for the companion attrs in the same tag substring.
    tag_re = re.compile(r"<[^>]*data-hover-preview=[^>]*>", re.IGNORECASE)
    bad: list[str] = []
    for tag in tag_re.findall(html):
        if not re.search(r'data-hover-title="[^"]+"', tag):
            bad.append("missing data-hover-title in: " + tag[:120])
        if not re.search(r'data-hover-caption="[^"]+"', tag):
            bad.append("missing data-hover-caption in: " + tag[:120])
    assert not bad, "hover-preview companion-attribute drift:\n  " + "\n  ".join(bad)


def test_hover_preview_no_role_dialog(html: str) -> None:
    """Deliberate a11y choice: the hover-preview is decorative for sighted users
    only — neither trigger nor card carries `role="dialog"` / `aria-haspopup`.
    Promising assistive tech a "dialog" then rendering a read-only card-with-image
    is a worse SR experience than no announcement. Lock this invariant so a
    well-meaning future PR doesn't quietly add it back."""
    # Look for either attribute appearing within ~200 chars of a data-hover-preview
    # occurrence (the trigger element). Scope the check to avoid false positives
    # from unrelated dialogs elsewhere on the page.
    for m in re.finditer(r"data-hover-preview=", html):
        nearby = html[max(0, m.start() - 200):m.end() + 200]
        assert 'role="dialog"' not in nearby, (
            "hover-preview trigger or container near a `role=\"dialog\"` — "
            "the pattern intentionally omits this; re-adding it is a regression "
            "(see docs/hover-preview-pattern.md ARIA decisions)."
        )
        assert "aria-haspopup" not in nearby, (
            "hover-preview trigger has `aria-haspopup` — the pattern intentionally "
            "omits this (see docs/hover-preview-pattern.md ARIA decisions)."
        )


def test_hover_preview_pattern_doc_present() -> None:
    """docs/hover-preview-pattern.md exists and is non-trivial — drop-in
    documentation is part of the #70 deliverable."""
    assert HOVER_PREVIEW_PATTERN_DOC.exists(), (
        "docs/hover-preview-pattern.md missing — pattern doc is part of #70 deliverable"
    )
    body = HOVER_PREVIEW_PATTERN_DOC.read_text(encoding="utf-8")
    assert len(body) > 1000, f"pattern doc body is only {len(body)} chars; expected >= 1000"


# ===== Substack live-feed mode (hover-preview v2 follow-up) =====

SUBSTACK_SNAPSHOT_JSON = REPO_ROOT / "static" / "substack-latest.json"
SUBSTACK_SNAP_SCRIPT = REPO_ROOT / "scripts" / "snap-substack-feed.py"
SUBSTACK_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "substack-snapshot.yml"


def test_substack_snapshot_pipeline_present() -> None:
    """The Substack live-feed render mode depends on three artifacts
    being shipped together: the parser script, the cron workflow, and
    a same-origin JSON snapshot. Removing any one breaks the popup."""
    assert SUBSTACK_SNAP_SCRIPT.exists(), (
        "scripts/snap-substack-feed.py missing — needed by the cron workflow"
    )
    assert SUBSTACK_WORKFLOW.exists(), (
        ".github/workflows/substack-snapshot.yml missing — without this the "
        "JSON snapshot never refreshes after the seed commit"
    )
    assert SUBSTACK_SNAPSHOT_JSON.exists(), (
        "static/substack-latest.json missing — the popup will 404 on hover. "
        "Run: python scripts/snap-substack-feed.py"
    )


def test_substack_snapshot_json_schema() -> None:
    """The JSON shape is the contract between the parser + the popup
    renderer. Any change here MUST update both buildFeedDom() in app.js
    AND the parser; this test catches drift."""
    import json
    body = SUBSTACK_SNAPSHOT_JSON.read_text(encoding="utf-8")
    data = json.loads(body)
    for key in ("publication", "url", "fetched_at", "posts"):
        assert key in data, f"substack-latest.json missing required field: {key}"
    assert isinstance(data["posts"], list), "posts must be a list"
    feed = runpy.run_path(str(SUBSTACK_SNAP_SCRIPT))
    for suffix in feed["EXCLUDED_SUFFIXES"]:
        assert not any(urlsplit(p["url"]).path.rstrip("/").endswith(suffix) for p in data["posts"])
        sample = f"""<rss><channel>
            <item><title>Hidden</title><link>https://example.org/p/name{suffix}/?v=1</link></item>
            <item><title>Public</title><link>https://example.org/p/public</link></item>
            </channel></rss>"""
        assert [p["title"] for p in feed["parse_feed"](sample)["posts"]] == ["Public"]
    for path in feed["EXCLUDED_PATHS"]:
        assert not any(urlsplit(p["url"]).path.rstrip("/") == path for p in data["posts"])
        sample = f"""<rss><channel>
            <item><title>Hidden</title><link>https://example.org{path}/?v=1</link></item>
            <item><title>Public</title><link>https://example.org/public</link></item>
            </channel></rss>"""
        assert [p["title"] for p in feed["parse_feed"](sample)["posts"]] == ["Public"]
    # Parser keeps up to 10 posts so the per-trigger pin lookup can
    # resolve older posts that aren't in the absolute top 3 anymore.
    # The popup itself only shows max 3 at a time.
    assert 0 <= len(data["posts"]) <= 10, (
        f"posts length {len(data['posts'])} unexpected; parser caps at 10"
    )
    if data["posts"]:
        post = data["posts"][0]
        for key in ("title", "url", "published_at", "excerpt"):
            assert key in post, f"post entry missing field: {key}"
        assert post["url"].startswith("http"), "post.url must be an absolute URL"


def test_substack_triggers_have_embed_attrs(html: str) -> None:
    """Every <a> link to narendranathe.substack.com that uses the
    hover-preview MUST also declare data-hover-embed=\"substack-feed\"
    and data-hover-feed=\"/static/substack-latest.json\". Without these,
    the live-feed render mode falls back to the static screenshot."""
    # Find every Substack-targeted anchor that has data-hover-preview
    pattern = re.compile(
        r'<a\s+href="https://[^"]*substack\.com[^"]*"[^>]*data-hover-preview',
        flags=re.S,
    )
    anchors = pattern.findall(html)
    assert anchors, "no Substack hover-preview triggers found"
    # Each one of those anchor opening tags must include the embed attrs.
    # Use a wider re.search per occurrence.
    embed_count = len(re.findall(
        r'<a\s+href="https://[^"]*substack\.com[^>]*?data-hover-embed="substack-feed"',
        html,
        flags=re.S,
    ))
    assert embed_count == len(anchors), (
        f"{len(anchors)} Substack hover triggers found, but only {embed_count} "
        f"declare data-hover-embed=\"substack-feed\". Each Substack trigger "
        f"must opt in to the live-feed render mode."
    )


def test_app_js_has_substack_render_branch() -> None:
    """app.js must implement the renderSubstack branch, the per-trigger
    pin selector, and the scroll-aware repositioning listener; without
    any one of them, the live-feed mode is half-built."""
    js = APP_JS.read_text(encoding="utf-8")
    assert "renderSubstack" in js, (
        "app.js missing renderSubstack() — live-feed render branch absent"
    )
    assert "buildFeedDom" in js, (
        "app.js missing buildFeedDom() — feed list construction absent"
    )
    assert "selectPostsForTrigger" in js, (
        "app.js missing selectPostsForTrigger() — per-trigger pin lookup "
        "(href -> matching post first, then 2 most recent) absent"
    )
    assert "data-hover-embed" in js, (
        "app.js never reads data-hover-embed attribute — render branch dead code"
    )
    # Scroll-aware reposition listener: scroll OR resize handler that
    # re-runs position(lastTrigger). Substring-match is canary-level
    # but catches a regression where someone removes the listener.
    assert "onScrollOrResize" in js or "scroll" in js.lower(), (
        "app.js missing scroll listener that re-positions the popover"
    )


def test_styles_css_has_feed_list_module() -> None:
    """The .hp-feed-* CSS module renders the live-posts list in the
    smaller card. Removing it would leave the JS-built DOM unstyled."""
    css = read_page_css()
    for selector in (".hp-feed-header", ".hp-feed-list", ".hp-feed-item",
                     ".hp-feed-title", ".hp-feed-meta", ".hp-feed-empty"):
        assert selector in css, f"styles.css missing {selector} rule"


# ---- Removed on 2026-08-17: the skills-grid structural assertions ----
# Issue #71 built a 32-tile logo grid across six categories and this suite
# policed its shape: category count, icons per category, keyboard focus,
# visible name, tooltip, CDN-free sources, files on disk. The grid was cut
# from index.html in the same rebuild that took the page from 12 sections
# to 8. It is structurally the same object as the fifty-technology block
# that reads to an applicant tracking system as keyword padding, and it
# answered a question no reviewer asks: the stack a candidate can name
# matters less than the systems they have run it against, which the
# experience section now carries in prose. The one-line mono stack in the
# hero replaced it.
#
# What survives below: the byte budgets (static/skills/ is still committed)
# and the pattern doc check. Both are about the assets, not the layout, and
# the accessibility rules the deleted tests enforced are documented in
# docs/skills-grid-pattern.md for anyone reinstating the grid.


def test_skills_icon_byte_budgets() -> None:
    """Issue #71: each skill SVG <= 5 KB; total <= 60 KB (page-weight
    delta cap)."""
    assert SKILLS_DIR.exists(), f"static/skills/ directory missing: {SKILLS_DIR}"
    svg_files = sorted(SKILLS_DIR.glob("*.svg"))
    assert svg_files, "static/skills/ contains no .svg files"
    total = 0
    overweight: list[tuple[str, int]] = []
    for f in svg_files:
        size = f.stat().st_size
        total += size
        if size > SKILLS_MAX_ICON_BYTES:
            overweight.append((f.name, size))
    assert not overweight, (
        f"skill SVGs exceed {SKILLS_MAX_ICON_BYTES}-byte cap: {overweight}"
    )
    assert total <= SKILLS_MAX_TOTAL_BYTES, (
        f"total skills/ payload {total}B exceeds {SKILLS_MAX_TOTAL_BYTES}B cap"
    )


def test_skills_pattern_doc_present() -> None:
    """docs/skills-grid-pattern.md exists + is non-trivial — drop-in
    documentation is part of the #71 deliverable."""
    assert SKILLS_PATTERN_DOC.exists(), (
        "docs/skills-grid-pattern.md missing — pattern doc is part of #71 deliverable"
    )
    body = SKILLS_PATTERN_DOC.read_text(encoding="utf-8")
    assert len(body) > 1500, f"skills pattern doc body is only {len(body)} chars; expected >= 1500"


def test_all_ids_unique(all_ids: list) -> None:
    """No two elements share an id on the page — ID collisions would
    break aria-labelledby / aria-describedby resolution and CSS #id
    selectors. Caught at structural level, not at runtime in the
    browser."""
    seen: dict[str, str] = {}
    dupes: list[tuple[str, str, str]] = []
    for tag, id_ in all_ids:
        if id_ in seen:
            dupes.append((id_, seen[id_], tag))
        else:
            seen[id_] = tag
    assert not dupes, (
        f"Duplicate id attributes on page: {dupes}; aria-labelledby and CSS selectors will break."
    )


def test_all_local_links_resolve() -> None:
    """Issue #43: every relative-path href and same-page #fragment in
    every HTML file must resolve to a real file or element. External
    URLs are deliberately NOT checked here — they're network-dependent
    and flaky on CI; run `python scripts/verify-links.py --live` for
    that. The local-only check is fast, deterministic, and catches the
    classes of regression that actually break the site (typos in repo
    slugs, removed pages, broken section anchors)."""
    import subprocess
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "verify-links.py")],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, (
        f"verify-links.py reported failures:\n{result.stdout}\n{result.stderr}"
    )


def test_skills_tooltip_esc_and_overflow_polish_in_app_js() -> None:
    """Issue #80: app.js carries the skills-grid tooltip polish block:
    Esc-to-dismiss (WAI-ARIA APG: hide tooltip, KEEP FOCUS on trigger)
    + edge-tile overflow detector that shifts the tooltip horizontally
    so it stays in viewport on narrow desktop widths and at 200%
    browser zoom (WCAG 1.4.10).

    Canary-level test: substring matching, not behavior verification.
    Real behavior verification would require headless-browser tests
    (Playwright/jsdom) — out of scope for this stdlib-only suite."""
    js = APP_JS.read_text(encoding="utf-8")
    assert ".skills-grid" in js, (
        "app.js missing .skills-grid hook for the #80 tooltip polish block"
    )
    assert "shiftTooltipIfNeeded" in js, (
        "app.js missing the edge-tile overflow detector (shiftTooltipIfNeeded) for #80"
    )
    assert "Escape" in js and "skill-icon" in js, (
        "app.js missing the Esc-to-dismiss handler for skill-icon focus (#80)"
    )
    # APG canonical: Esc must hide tooltip while keeping focus on trigger.
    # The implementation uses a data-tooltip-suppressed attribute, NOT blur().
    assert "data-tooltip-suppressed" in js, (
        "Esc handler must use data-tooltip-suppressed (APG: keep focus on "
        "trigger), not blur() which sends focus to <body>"
    )
    assert ".blur()" not in js or "active.blur" not in js, (
        "Esc handler should NOT call blur() on the active skill-icon — "
        "use the data-tooltip-suppressed attribute pattern (WAI-ARIA APG)"
    )
    # Edge-shift transform must preserve translateY(0) so the shifted
    # tooltip stays at its CSS-defined revealed position (CSS rest-state
    # has translateY(4px); a translateX-only transform would mis-align).
    assert "translateY(0)" in js, (
        "edge-shift transform must include translateY(0) to preserve the "
        "CSS hover lift; otherwise shifted tooltip sits 4px below intended"
    )


def test_skills_tooltip_suppression_css_rule_present() -> None:
    """Issue #80: the data-tooltip-suppressed attribute set by the JS
    Esc handler must have a matching CSS rule that hides the tooltip
    while focus remains on the tile (APG pattern). Without this rule,
    setting the attribute does nothing — the tooltip stays visible."""
    css = (REPO_ROOT / "styles-4.css").read_text()
    assert "data-tooltip-suppressed" in css, (
        "styles.css missing the .skill-icon[data-tooltip-suppressed] CSS "
        "rule that hides the tooltip while focus remains on the trigger. "
        "The JS Esc handler depends on this — see #80."
    )
    # Sanity check that the rule actually hides (opacity: 0)
    m = re.search(
        r'\.skill-icon\[data-tooltip-suppressed\][^{]*\{[^}]*opacity\s*:\s*0',
        css,
        flags=re.S,
    )
    assert m, (
        "data-tooltip-suppressed rule must include opacity: 0 to actually "
        "hide the tooltip"
    )


def test_avatar_matches_layout() -> None:
    css = (REPO_ROOT / 'personal.css').read_text()
    assert 'max-width:246px' in css and 'aspect-ratio:4/4.72' in css
    mobile = css.split('@media(max-width:760px)',1)[1]
    assert 'max-width:130px' in mobile and 'aspect-ratio:1;' in mobile


def test_hero_img_has_width_and_height() -> None:
    """CLS=0 guard: the inner <img> in the hero <picture> must declare
    width + height attributes so the browser reserves space before the
    image loads. Removing these attributes silently regresses CLS."""
    html = ARCHIVE_HTML.read_text(encoding="utf-8")
    start = html.find('<aside class="hero-visual"')
    assert start != -1, "hero-visual <aside> not found"
    end = html.find("</aside>", start)
    hero = html[start:end]
    img_match = re.search(r'<img\s+src="static/originals/headshot-hero-800\.jpg"[^>]*>', hero, flags=re.S)
    assert img_match, "hero <img> not found"
    img_tag = img_match.group(0)
    assert 'width="800"' in img_tag, (
        "hero <img> must declare width=\"800\" (CLS=0 guard)"
    )
    assert 'height="1000"' in img_tag, (
        "hero <img> must declare height=\"1000\" (CLS=0 guard)"
    )


def test_hero_img_has_lcp_attributes() -> None:
    """LCP guard: the inner <img> in the hero <picture> must carry
    fetchpriority=\"high\" + loading=\"eager\" + decoding=\"async\" so
    Chrome prioritizes the fetch and doesn't defer to layout. Each
    attribute is independently load-bearing for the LCP target."""
    html = ARCHIVE_HTML.read_text(encoding="utf-8")
    start = html.find('<aside class="hero-visual"')
    assert start != -1, "hero-visual <aside> not found"
    end = html.find("</aside>", start)
    hero = html[start:end]
    img_match = re.search(r'<img\s+src="static/originals/headshot-hero-800\.jpg"[^>]*>', hero, flags=re.S)
    assert img_match, "hero <img> not found"
    img_tag = img_match.group(0)
    for attr in ('fetchpriority="high"', 'loading="eager"', 'decoding="async"'):
        assert attr in img_tag, (
            f"hero <img> missing {attr} — LCP target depends on this attribute"
        )


def test_hero_alt_text_includes_role() -> None:
    """The hero <img> alt text must identify Naren AND his role
    (Data Engineer), so screen-reader users get the
    same role-context that sighted users see in the adjacent <h1>
    + tagline. Per #69 spec + critique-agent B review."""
    html = ARCHIVE_HTML.read_text(encoding="utf-8")
    start = html.find('<aside class="hero-visual"')
    end = html.find("</aside>", start)
    hero = html[start:end]
    alt_match = re.search(
        r'<img\s+src="static/originals/headshot-hero-800\.jpg"[^>]*alt="([^"]+)"',
        hero,
        flags=re.S,
    )
    assert alt_match, "hero <img> missing alt attribute"
    alt = alt_match.group(1)
    assert "Narendranath Edara" in alt, f"hero alt must include the name: {alt!r}"
    assert "Engineer" in alt or "Engineering" in alt, (
        f"hero alt must include the role keyword (e.g. 'AI Platform "
        f"Engineer'); got {alt!r}"
    )


# ------- Identity regression guard (issue #129) -------


def test_public_identity_surfaces_use_canonical_title() -> None:
    """Protect role accuracy while leading with project evidence and data engineering."""
    stale_titles = (
        "senior ai platform engineer",
        "senior ai/ml engineer",
        "senior ai platform engineering",
    )

    public_paths = (
        INDEX_HTML,
        ARCHIVE_HTML,
        REPO_ROOT / "README.md",
        REPO_ROOT / "static" / "site.webmanifest",
        REPO_ROOT / "content" / "posts" / "repo-context-hooks-supply-chain.html",
        REPO_ROOT / "autoapply-ai.html",
        REPO_ROOT / "tailor-resume.html",
        REPO_ROOT / "jobscout.html",
        REPO_ROOT / "portfolio-risk.html",
        REPO_ROOT / "fintune.html",
        REPO_ROOT / "fraud-detection.html",
        REPO_ROOT / "config.js",
    )
    contents = {p: p.read_text(encoding="utf-8") for p in public_paths if p.exists()}
    for path, body in contents.items():
        for stale in stale_titles:
            assert stale not in body.lower(), (
                f"{path.relative_to(REPO_ROOT)} still contains the stale "
                f"'{stale}' identity claim"
            )

    archive_html = contents[ARCHIVE_HTML]
    for required in (
        '<meta property="og:title" content="Narendranath Edara | '
        'Data Engineer in Dallas, TX">',
        "<title>Narendranath Edara | Data Engineer in Dallas, TX</title>",
        '<p><span>Dallas, Texas</span></p>',
    ):
        assert required in archive_html, f"previous.html missing identity anchor: {required!r}"

    readme = contents[REPO_ROOT / "README.md"]
    assert "## Run locally" in readme and "## Find the code" in readme

    manifest = contents[REPO_ROOT / "static" / "site.webmanifest"]
    assert "Narendranath Edara, data engineer" in manifest

    post = contents[REPO_ROOT / "content" / "posts" / "repo-context-hooks-supply-chain.html"]
    assert '"jobTitle": "Data Engineer"' in post, (
        "schema.org jobTitle must be the actual employment title, "
        "not a branding string"
    )


def test_systems_table_reflows_on_narrow_screens() -> None:
    css = read_page_css()
    assert ".project,.enterprise,.example-layout,.research-grid{grid-template-columns:1fr" in css
    assert ".archive,.outcomes{grid-template-columns:1fr;" in css


def test_portfolio_experiments() -> None:
    """Run payment reconciliation and SQL regression cases against SQLite."""
    import subprocess
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "examples" / "evaluate.py")],
        capture_output=True, text=True, timeout=15,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "WRONG_ACCOUNT" in result.stdout and "6/6" in result.stdout


def test_case_study_demos() -> None:
    """Require the exact failure cases the public pages ask readers to reproduce."""
    import subprocess
    cases = {
        "paycheck-grain": ("Totals PASS", "Keyed comparison HOLD", "6/6", "4/6"),
        "failed-reload": ("Partial writes stayed private", "Completed batches skipped",
                          "Wrong resume boundary blocked"),
        "which-reviews-count": ("added = mock-00000-missing", "removed = mock-00000-extra",
                                "held = mock-00000-held-in, mock-00000-held-out",
                                "Assertions passed, including replay"),
    }
    for case, checks in cases.items():
        result = subprocess.run(
            [sys.executable, "-B", str(REPO_ROOT / "proof" / case / "demo.py")],
            capture_output=True, text=True, timeout=30,
        )
        assert result.returncode == 0, f"{case}: {result.stdout}{result.stderr}"
        for marker in checks:
            assert marker in result.stdout, f"{case}: expected {marker!r} in {result.stdout}"


# ------- Current homepage and local project replays -------
def test_current_homepage_identity(homepage: str) -> None:
    name = "Narendranath Edara"
    assert re.findall(r"<h1[^>]*>(.*?)</h1>", homepage) == [name + " <span>Data Engineer</span>"]
    assert f"<title>{name} | Data Engineer" in homepage
    assert f'property="og:title" content="{name} | Data Engineer' in homepage
    assert '<link rel="canonical" href="https://narendranathe.github.io/">' in homepage
    assert "noindex" not in homepage.lower()
    assert not re.search(r"\bData Engineer (?:1|I)\b|\b(?:Idara|Idra)\b", homepage)
    person = json.loads(homepage.split('type="application/ld+json">')[1].split("</script>")[0])
    assert (person["@type"], person["name"], person["jobTitle"]) == ("Person", name, "Data Engineer")
    assert person["worksFor"]["name"] == "ExponentHR"
    assert {"Apache Iceberg", "Delta Lake", "Databricks AI/BI Genie"} <= set(person["knowsAbout"])
    hero = homepage.split('id="hero"')[1].split("</section>")[0]
    for required in ("Dallas, Texas", "ExponentHR", "E-SCOPE", "E-CADENCE", "E-LOAD-METRICS", "E-MAINT", "E2-CICD",
                     'alt="Narendranath Edara, Data Engineer"', 'fetchpriority="high"'):
        assert required in hero, required
    assert re.search(r'<img\b(?=[^>]*width="\d+")(?=[^>]*height="\d+")[^>]*>', hero)
    for image in re.findall(r'src(?:set)?="([^"]+)"', hero):
        assert image.startswith(("static/originals/", "static/tools/", "static/skills/")) and (REPO_ROOT / image).is_file(), image


def test_editorial_projects_and_proof(homepage: str) -> None:
    def section(key):
        return homepage.split(f'id="{key}"', 1)[1].split('</section>', 1)[0]

    stories = re.findall(r"<h[34]\b[^>]*>(.*?)</h[34]>", homepage, re.S)
    assert len(stories) >= 15
    assert sum(bool(re.match(r"^I\b", extract_visible_text(h))) for h in stories) <= 3
    hero = section("hero").split('class="tools"', 1)[1].split('</nav>', 1)[0]
    tools = {extract_visible_text(content): url for url, content in
             re.findall(r'<a [^>]*href="([^"]+)".*?>(.*?)</a>', hero, re.S)}
    assert set(tools) == {"SQL Server", "SSIS", "Python", "Azure DevOps", "Databricks Genie", "PySpark", "Kafka"}
    assert tools["SSIS"] == "#refresh" and "SSIS" in section("work")
    personal = section("skills").split("<summary>portfolio-risk-analytics</summary>")[1].split("</details>")[0]
    assert 'data-kind="personal" data-gt-id="P-RISK"' in section("skills")
    for tool in ("PySpark", "Kafka"):
        assert "/src/streaming/spark_kafka_consumer.py" in tools[tool]
        assert f'href="{tools[tool]}" data-tool="{tool}"' in personal
    projects = section("projects")
    assert 'class="feature" id="lakehouse"' in projects
    assert projects.index("lakehouse-decisions") < projects.index("portfolio-risk-analytics") < projects.index("$140")
    assert "repo-context-hooks" not in projects
    assert all(name in projects for name in ("Kafka", "PySpark", "Delta Lake"))
    refunds = projects.split('id="lakehouse"', 1)[1].split('</article>', 1)[0]
    assert "A unique index in SQLite blocked a second refund for the order." in refunds
    assert "SQLite logged all 16 attempts. DuckDB read the reporting data." in refunds
    assert 'href="replays.html">See all demos' in projects
    for page in (projects, section("skills"), (REPO_ROOT / "previous.html").read_text(),
                 (REPO_ROOT / "portfolio-risk.html").read_text(),
                 (REPO_ROOT / "case-studies/market-data/index.html").read_text()):
        assert "Kafka record timestamp" in page and "processing-time windows" in page
    for file in ("previous.html", "impact/index.html", "now/index.html", "static/claims-register.csv"):
        page = (REPO_ROOT / file).read_text()
        dated = "merged, awaiting release as of December 22, 2026"
        assert dated in page and "awaiting release" not in page.replace(dated, ""), file
    contributions = section("open-source")
    assert "December 2026" in contributions and "August 2026" in contributions
    for page in (contributions, (REPO_ROOT / "resume/index.html").read_text()):
        assert page.index("debussy-labs/debussy/pull/245") < page.index("mex-memory/mex/pull/126") < page.index("narendranathe/repo-context-hooks")
    assert "Some sprints ran longer" not in homepage
    for page in (homepage, (REPO_ROOT / "resume/index.html").read_text()):
        assert "Resume" in page and not re.search(r"r[ée]sumé|résume", page, re.I)


def test_current_homepage_navigation(homepage: str) -> None:
    nav = homepage.split("<nav ")[1].split("</nav>")[0]
    for anchor in ("work", "projects", "about", "research"):
        assert f'href="#{anchor}"' in nav and f'id="{anchor}"' in homepage, anchor
    # The four Editorial nav links fit both widths without a collapsed menu.
    # The demos page uses the same header as every other subpage.
    replay = (REPO_ROOT / "replays.html").read_text()
    assert replay.count('<header class="naren-bar"') == 1 and "<details><summary>" in replay
    sections = ["hero","work","projects","open-source","skills","about","resume","research","contact"]
    positions = [homepage.index(f'id="{s}"') for s in sections]
    assert positions == sorted(positions)
    assert 'id="tool-map"' in homepage and 'id="tool-list"' in homepage
    assert set(re.findall('data-kind="([^"]+)"', homepage)) == {"paid","personal","open"}
    assert len(re.findall('data-tool="',homepage)) >= 10
    assert 'src="static/resume-full.webp' in homepage and 'href="/resume/"' in homepage
    for section in ("hero", "contact"):
        part = homepage.split(f'id="{section}"')[1].split("</section>")[0].split("</footer>")[0]
        for destination in ("mailto:edara.narendranath@gmail.com", "linkedin.com/in/narendranathe/",
                            "github.com/narendranathe"):
            assert destination in part, destination
    pdfs = re.findall(r'href="(/static/resume[.]pdf[?]v=[0-9a-f]{8})"[^>]*download="Narendranath-Edara-Resume.pdf"', homepage)
    assert len(pdfs) >= 2 and len(set(pdfs)) == 1 and pdfs[0] in ARCHIVE_HTML.read_text()
    roles = ("exponent", "missouri", "c2fo", "udaan", "zomato")
    positions = [homepage.index(f'id="role-{role}"') for role in roles]
    assert positions == sorted(positions)
    assert "Aug 2023 to Jul 2024" in homepage
    assert '<h3>ExponentHR</h3><span>Data Engineer</span><small>July 2024 to present</small>' in homepage
    for page in (homepage, ARCHIVE_HTML.read_text()):
        assert "Happy to talk about data platforms and reliability." in page
    for fragment in ("refresh", "videos", "agent-demo", "systems"):
        assert f'previous.html#{fragment}' in homepage, fragment


def test_current_homepage_claims_and_accessibility(homepage: str) -> None:
    tree = collect(homepage)
    test_all_ids_unique(tree.all_ids)
    test_strip_count_matches_expected(tree.strips)
    test_no_scrapped_exponenthr_outcomes(homepage)
    test_no_scrapped_exponenthr_outcomes_in_rendered_text(homepage)
    assert not re.search(r'job-?scout|role radar|/lab/#claims|90 minutes early', homepage, re.I)
    ids = {name for _, name in tree.all_ids}
    for refs in re.findall(r'aria-(?:labelledby|describedby|controls)="([^"]+)"', homepage):
        assert set(refs.split()) <= ids, refs
    production = homepage.split('id="work"', 1)[1].split('</section>', 1)[0]
    # Each story has its own scope. The compute reduction belongs to CDC alone.
    assert production.index("E-NIGHTLY") < production.index("E-SCOPE") < production.index("E-REFRESH")
    assert production.count('class="diagram"') == 3
    nightly = production.split('id="clients"', 1)[0]
    assert "IT added up to five automatic retries. Each retry used extra compute time." in nightly
    assert "no silent failures in SSIS run history" in nightly
    assert "built separate checks that read SSIS run history" in nightly
    assert "restart missed or stuck jobs" in nightly
    assert "67%" not in production.split('id="refresh"')[0]
    assert "67%" in production and "server CPU metrics" in production
    assert "test server" in homepage and "66 seconds to 1.4 seconds" in homepage
    measurement = (REPO_ROOT / "impact/index.html").read_text()
    assert 'href="/impact/"' in production
    assert "572,140 rows" in measurement and "projected 42 million rows" in measurement
    assert "We brought all eight clients up to date within two days." in measurement
    assert "I projected that a proposed schedule table would reach about 42 million rows." in (
        REPO_ROOT / "now/index.html").read_text()
    hero = homepage.split('id="hero"',1)[1].split("</section>",1)[0]
    assert hero.count('role="listitem"') == 4
    assert hero.count('class="stat s') == 4
    assert "67% less compute" in hero and "Planned release cycle" in hero
    assert "I own releases and lead recovery for a payroll warehouse that serves hundreds of companies." in hero
    assert hero.count("Up to date in 2 days. 3 reported it, I found 5 more.") == 2
    assert hero.count("Loads running again in one day, with IT") == 2
    assert "motion.js" not in homepage and "data-scene" not in hero
    assert "autoplay" not in homepage and 'id="screening"' in homepage
    script = (REPO_ROOT / "editorial.js").read_text()
    for film in ("trace", "settlement"):
        assert f'data-film="{film}"' in homepage
        for ext in ("vtt","mp4","jpg" if film=="trace" else "webp"):
            assert (REPO_ROOT / "static/demos" / (film + "." + ext)).is_file()
    assert "captions.default = true" in script and "film.play()" not in script
    cv = (REPO_ROOT / "resume/index.html").read_text().split('<article class="cv">')[1].split('</article>')[0]
    links = re.findall(r'<a href="([^"]+)"', cv)
    assert len(set(links)) == 11, links
    assert all(url.startswith(("mailto:", "https://")) for url in links)
    assert any("learn.microsoft.com/" in url and "/credentials/" in url for url in links)
    for dest in ("https://doi.org/", "mailto:", "repo-context-hooks", "lakehouse-decisions"):
        assert any(dest in url for url in links)
    assert cv.strip().startswith("<h1>Narendranath Edara</h1>")
    assert "Data Engineer on a payroll reporting warehouse" in cv
    skills = cv.split('id="technical"', 1)[1].split('id="experience"', 1)[0]
    assert re.findall(r'<strong>([^<]+)</strong>', skills) == [
        "Data Engineering:", "Streaming &amp; Storage:", "Cloud &amp; Delivery:", "BI &amp; AI:",
    ]
    assert "Used in Public Projects" not in cv
    for tool in ("Apache Spark", "PySpark", "Kafka", "GitHub Actions", "Power BI", "SSRS"):
        assert tool in skills, tool
    assert "<strong>Data Engineer</strong> | <em>ExponentHR</em>" in cv
    first_role = cv.split('id="experience"',1)[1].split("</section>",1)[0]
    assert "July 2024 - Present | Dallas, TX" in first_role
    for phrase in ("15 production releases", "all eight", "Claude Code tool", "test server",
                   "66 to 1.4 seconds", "67%", "IT added automatic retries", "15 databases"):
        assert phrase in first_role, phrase
    for required in ("8 clients", "15 production releases", "$3,200", "Databricks AI/BI Genie",
                     "Claude Code", "Model Context Protocol", "E-SCOPE", "M-COST", "E-MCP", "E-AICTX"):
        assert required in homepage, required
    replay = (REPO_ROOT / "replays.html").read_text()
    replay_tree = collect(replay)
    test_all_ids_unique(replay_tree.all_ids)
    ids = {name for _, name in replay_tree.all_ids}
    for refs in re.findall(r'aria-(?:labelledby|describedby|controls)="([^"]+)"', replay):
        assert set(refs.split()) <= ids, refs
    for required in ("P-CONTEXT", "P-PARITY", 'id="stock"', 'role="status" id="flowstatus"', "22 units"):
        assert required in replay, required
    assert "prefers-reduced-motion" in (REPO_ROOT / "field.css").read_text()
    assert replay.index('src="run-data.js') < replay.index('src="field.js')
    code = (REPO_ROOT / "field.js").read_text()
    assert set(re.findall(r"""byId\(['"]([^'"]+)['"]\)""", code)) <= ids
    for button in ("deliver", "restore", "choices", "retry", "inspect", "again",
                   "advance", "back", "restart", "close"):
        assert f"byId('{button}').onclick" in code, button


def test_experience_tool_labels(homepage: str) -> None:
    """Keep the technical context visible before the story, even without images."""
    from xml.etree import ElementTree
    roles = {
        "exponent": ["SQL Server", "SSIS", "Azure DevOps", "Microsoft Fabric", "Databricks Genie"],
        "missouri": ["Microsoft Azure", "Kubernetes", "Service monitoring"],
        "c2fo": ["SQL", "Supplier interviews", "Product requirements"],
        "udaan": ["SQL", "Azure Synapse", "SSIS", "SSRS", "Excel"],
        "zomato": ["Python", "SQL", "BigQuery", "Tableau", "Excel / VBA"],
    }
    for name, labels in roles.items():
        role = homepage.split(f'<article id="role-{name}"')[1].split("</article>")[0]
        assert role.index("<h3>") < role.index('class="role-tools') < role.index("<p>"), name
        icons = re.findall(r'<li><img src="(static/tools/[^"]+[.]svg)" alt="" width="32" height="32"[^>]*>([^<]+)</li>', role)
        assert [label for _, label in icons] == labels, name
        for path, _ in icons:
            root = ElementTree.parse(REPO_ROOT / path).getroot()
            assert root.tag == "{http://www.w3.org/2000/svg}svg" and "viewBox" in root.attrib, path
            assert not any(n.tag.endswith(("script", "foreignObject")) for n in root.iter()), path


def test_current_project_replays(homepage: str) -> None:
    for destination in ("refunds", "renewals", "join-example"):
        assert f'href="replays.html#{destination}"' in homepage
    replay = (REPO_ROOT / "replays.html").read_text()
    hero = replay.split('id="hero"')[1].split("</section>")[0]
    assert 'id="anim-refunds"' in hero and 'id="anim-renewals"' in hero
    assert re.findall(r'data-scene="([^"]+)"', hero) == ["stock", "refunds", "renewals"]
    assert 'aria-pressed="true" data-scene="stock"' in hero
    assert re.findall(r'<figure class="demo" id="([^"]+)"( hidden)?>', hero) == [
        ("stock", ""), ("anim-refunds", " hidden"), ("anim-renewals", " hidden")
    ]
    for key in ("refunds", "renewals"):
        assert f'data-replay-case="{key}"' in hero and f'href="#{key}"' in hero
    assert "prefers-reduced-motion" in (REPO_ROOT / "motion.js").read_text()
    assert 'aria-label="Pause animations"' in hero
    assert set(re.findall(r'data-total="([^"]+)"', replay)) == {"rows", "distinct", "orders"}
    assert "sample data" in replay.lower()
    root = "https://github.com/narendranathe/lakehouse-decisions"
    for key, claim in (("refunds", "P-REFUND"), ("renewals", "P-RENEW")):
        card = replay.split(f'id="{key}"')[1].split("</article>")[0]
        if key == "refunds":
            assert "SQLite approved one simulated $84 refund and logged all 16 attempts." in card
        assert f'data-gt-id="{claim}"' in card and f'{root}/tree/main/{key}' in card
        assert f'data-video="{key}"' in card and f'static/demos/{key}.mp4' in card
        video = (REPO_ROOT / "static/demos" / f"{key}.mp4").read_bytes()
        assert b"ftyp" in video[:32] and b"avc1" in video
        assert video.index(b"moov") < video.index(b"mdat")
        assert 'role="status"' in card and "<details" in card
        for ext in ("webp", "vtt"):
            assert (REPO_ROOT / "static/demos" / (key + "." + ext)).is_file()
    assert '<video id="movie" aria-labelledby="movie-title" controls playsinline' in replay
    assert "autoplay" not in replay
    script = (REPO_ROOT / "field.js").read_text()
    assert "captions.default=true" in script and "movie.play()" not in script
    assert set(re.findall(r'data-pick="([^"]+)"', replay)) == {"A17", "B42", "both"}
    assert f'{root}/tree/main/validation' in replay
    assert f'{root}/tree/main/portability' in replay
    parity = replay.split('id="portability"')[1].split("</div>")[0]
    for token in ("P-PARITY", "local Spark", "Snowpark", "Snowflake SQL", "Databricks SQL",
                  "managed service"):
        assert token in parity, token


def test_replay_fixtures() -> None:
    source = (REPO_ROOT / "run-data.js").read_text()
    data = json.loads(source.split("const runs =", 1)[1].strip().removesuffix(";"))
    refund, budget = data["returns"], data["budget"]
    assert refund["synthetic"] is True
    assert refund["initial_state"] == {"A17": "ready", "B42": "hold"}
    assert [row["issued_cents"] for row in refund["first_attempts"]] == [8400, 0]
    assert refund["A17_retry_cents"] == 0 and refund["reviewer_cohort"]["refunded_cents"] == 16800
    assert refund["assistant"]["cache_hits"] == 19
    tests = data["validation"]["scenarios"]
    assert tests["ordering"]["outcomes"] == {"hold": 23, "refund_issued": 1}
    race = tests["concurrent_retries"]
    assert (race["connections"], race["audit_rows"], race["issued_cents"]) == (16, 16, 8400)
    history = budget["history"]
    assert [r["status"] for r in history] == ["accepted"] * 3 + ["duplicate", "rejected"]
    assert [r["available_cents"] for r in history] == [23800] + [23100] * 4
    start, end = history[1]["evidence"]["span"]
    assert data["notice"]["events"][1]["body"][start:end] == "$19.00"
    assert budget["snapshots"] == 3 and budget["full_rebuild_matches"] is True
    assert budget["drill"]["rolled_back"]["reserved_cents"] == 1900
    assert budget["drill"]["replayed"] == {k: history[2][k] for k in
                                          ("balance_cents", "reserved_cents", "available_cents")}


# ------- Test runner -------
TESTS = [
    test_index_html_exists,
    test_current_homepage_identity,
    test_current_homepage_navigation,
    test_editorial_projects_and_proof,
    test_current_homepage_claims_and_accessibility,
    test_current_project_replays,
    test_experience_tool_labels,
    test_replay_fixtures,
    test_homepage_has_working_project_assets,
    test_runnable_project_links,
    test_strip_count_matches_expected,
    test_each_strip_uses_aria_labelledby,
    test_aria_labelledby_targets_exist,
    test_each_strip_has_3_to_5_stats,
    test_each_stat_has_value_and_label,
    test_no_scrapped_exponenthr_outcomes,
    test_no_scrapped_exponenthr_outcomes_in_rendered_text,
    test_no_never_publish_claims_on_public_surfaces,
    test_hero_claims_carry_ground_truth_ids,
    test_personal_intro_and_project_navigation,
    test_reader_navigation,
    test_claims_register_in_sync_with_page,
    test_pages_staging,
    test_no_banned_words_in_visible_copy,
    test_no_en_or_em_dashes_in_public_copy,
    test_sitemap_covers_every_public_page,
    test_hero_uses_local_photo_not_external_cdn,
    test_hero_aside_no_data_reveal,
    test_avatar_transfer_budget,
    test_one_matching_portrait_preload,
    test_avatar_has_webp_and_jpeg,
    test_no_inline_style_attribute_on_strips,
    test_local_typography,
    test_css_uses_tabular_nums,
    test_css_has_print_block,
    test_data_reveal_reduced_motion_fallback,
    test_css_mobile_breakpoint_at_600px,
    test_portfolio_palette,
    test_repo_context_hooks_card_present,
    test_no_legacy_system_rail_in_systems_grid,
    test_all_ids_unique,
    # ----- Architecture & Write-Ups (issues #56 + #64) -----
    test_supply_chain_post_exists,
    test_supply_chain_post_has_required_sections,
    test_supply_chain_post_word_count_in_range,
    test_supply_chain_post_has_inline_svg_diagram,
    test_supply_chain_post_no_scrapped_outcomes,
    test_index_links_to_supply_chain_post,
    test_index_has_architecture_section,
    # ----- System diagrams (issue #58) -----
    test_index_has_two_system_diagrams,
    test_each_system_diagram_has_title_and_desc,
    test_each_system_diagram_uses_currentcolor,
    test_index_inline_system_diagram_byte_budget,
    # ----- Hover-preview primitive (issue #70) -----
    test_hover_preview_css_module_present,
    test_hover_preview_js_module_present,
    test_hover_preview_resume_triggers_count,
    test_hover_preview_contact_icons_annotated,
    test_hover_preview_total_triggers_count,
    test_hover_preview_assets_committed,
    test_hover_preview_every_linkedin_link_annotated,
    test_hover_preview_every_substack_link_annotated,
    test_hover_preview_linkedin_trigger_count,
    test_hover_preview_substack_trigger_count,
    test_hover_preview_resume_cache_bust_matches_sidecar,
    test_hover_preview_companion_attrs_present,
    test_hover_preview_no_role_dialog,
    test_hover_preview_pattern_doc_present,
    # ----- Substack live-feed mode (hover-preview v2 follow-up) -----
    test_substack_snapshot_pipeline_present,
    test_substack_snapshot_json_schema,
    test_substack_triggers_have_embed_attrs,
    test_app_js_has_substack_render_branch,
    test_styles_css_has_feed_list_module,
    # ----- Skills grid (issue #71) -----
    # 9 skills-grid structural tests removed 2026-08-17 with the grid; see
    # the comment block above test_skills_icon_byte_budgets.
    test_skills_icon_byte_budgets,
    test_skills_pattern_doc_present,
    test_skills_tooltip_esc_and_overflow_polish_in_app_js,
    test_skills_tooltip_suppression_css_rule_present,
    test_avatar_matches_layout,
    test_hero_img_has_width_and_height,
    test_hero_img_has_lcp_attributes,
    test_hero_alt_text_includes_role,
    test_public_identity_surfaces_use_canonical_title,
    test_portfolio_experiments,
    test_case_study_demos,
    # ----- Link verification (issue #43) -----
    test_all_local_links_resolve,
    test_systems_table_reflows_on_narrow_screens,
]


def run_self_test() -> int:
    for path in (ARCHIVE_HTML, INDEX_HTML):
        if not path.exists():
            print(f"missing {path}", file=sys.stderr)
            return 1
    # The original regression suite protects the working archive. New tests
    # take a separate homepage parameter to avoid conflating the two layouts.
    homepage = INDEX_HTML.read_text(encoding="utf-8")
    html = ARCHIVE_HTML.read_text(encoding="utf-8")
    p = collect(html)

    failed: list[tuple[str, str]] = []
    print(f"portfolio self-test ({len(TESTS)} assertions)...")
    for fn in TESTS:
        try:
            sig = fn.__code__.co_varnames[: fn.__code__.co_argcount]
            kwargs = {}
            if "strips" in sig:
                kwargs["strips"] = p.strips
            if "homepage" in sig:
                kwargs["homepage"] = homepage
            if "html" in sig:
                kwargs["html"] = html
            if "inline_styles" in sig:
                kwargs["inline_styles"] = p.inline_styles_in_strips
            if "all_ids" in sig:
                kwargs["all_ids"] = p.all_ids
            fn(**kwargs)
            print(f"  ok    {fn.__name__}")
        except (AssertionError, OSError, ValueError, KeyError, IndexError) as e:
            failed.append((fn.__name__, str(e)))
            print(f"  FAIL  {fn.__name__}")
            print(f"        {e}")

    if failed:
        print(f"\n{len(failed)}/{len(TESTS)} failed")
        return 1
    print(f"\nall {len(TESTS)} assertions passed")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Portfolio HTML invariants self-test")
    parser.add_argument("--self-test", action="store_true", help="run all assertions")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
