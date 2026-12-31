#!/usr/bin/env python3
"""Checks for the public pages of the portfolio.

Every live page is held to the same rules: one heading, one address, a preview
image, working links, the shared header and wording that states facts. The home
page, the demos and the retired addresses have their own checks below.

Uses only the Python standard library, plus Node for the JavaScript checks.

    python3 scripts/test-portfolio.py --self-test
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
INDEX_HTML = REPO_ROOT / "index.html"
SITE = "https://narendranathe.github.io/"
EXPONENTHR_PAGES = ("index.html", "impact/index.html", "now/index.html", "resume/index.html",
                    "writing/when-to-retry-a-reload/index.html", "static/claims-register.csv")


def live_pages() -> list[Path]:
    """Every HTML page the site publishes, apart from the not-found page."""
    config = runpy.run_path(str(REPO_ROOT / "scripts/stage-site.py"))
    pages = [REPO_ROOT / name for name in config["PUBLIC_FILES"] if name.endswith(".html")]
    for tree in config["PUBLIC_TREES"]:
        pages += sorted((REPO_ROOT / tree).rglob("*.html"))
    return [page for page in pages if page.name != "404.html"]


def name(page: Path) -> str:
    return str(page.relative_to(REPO_ROOT))


def ids_in(text: str) -> list[str]:
    return re.findall(r'\sid="([^"]+)"', re.sub(r"<script\b.*?</script>", "", text, flags=re.S))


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


# Phrases that must not appear in the page source or the rendered text.
# All entries are lowercase, and both sides are compared in lowercase.
FORBIDDEN_SCRAPPED_CLAIMS: tuple[str, ...] = (
    "400 enterprise client",
    "400+ enterprise client",
)

# Two and three word phrases that stay off every public file, stored as hashes.
WITHHELD_HASHES = frozenset((
    "fd7496359deeb9aee53b",
    "709f9bbcb2681be9e1e6",
    "1e717cb3f8e84ceabac2",
    "88fe03c4c2b2cb4b82ed",
    "f0080f9bd71c2f40bbc7",
    "549b79b9c35bf80213f2",
    "c2671b5d99a71db19f24",
))

# Phrases that stay off every public file. All entries are lowercase.
NEVER_PUBLISH: tuple[str, ...] = (
    "containerized aag",
    "47.8 tps",
    "15k+ records",
    "sub-5s",
    "$4 million",
    "$4m annual",
)


# Text that a visitor can open without asking for anything.
def public_surfaces() -> list[Path]:
    extra = ("404.html", "README.md", "PROJECTS.md", "editorial.js", "field.js", "run-data.js",
             "static/site.webmanifest", "static/claims-register.csv")
    scripts = [p for tree in ("trace", "lab", "case-studies", "impact") for p in (REPO_ROOT / tree).rglob("*.mjs")]
    return live_pages() + [REPO_ROOT / x for x in extra] + scripts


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


# ------- Every live page -------
def test_every_page_is_complete() -> None:
    """One title, one h1, one address, a description and a current preview image."""
    og = hashlib.sha256((REPO_ROOT / "static/og-image.jpg").read_bytes()).hexdigest()[:8]
    titles: dict[str, str] = {}
    for page in live_pages():
        text, where = page.read_text(encoding="utf-8"), name(page)
        address = SITE + where.removesuffix("index.html")
        # The experiments page writes its heading in the browser.
        assert len(re.findall(r"<h1\b", text)) == (0 if where == "lab/index.html" else 1), where
        title = re.findall(r"<title>([^<]+)</title>", text)
        assert len(title) == 1 and "Narendranath Edara" in title[0] and "|" not in title[0], where
        assert title[0] not in titles, f"{where} and {titles.get(title[0])} share a title"
        titles[title[0]] = where
        assert f'<link rel="canonical" href="{address}">' in text, where
        assert f"og-image.jpg?v={og}" in text and 'property="og:image:alt"' in text, where
        for tag in ('<meta name="description" content="', 'property="og:title" content="', 'property="og:description" content="'):
            value = text.split(tag, 1)[1].split('"', 1)[0]
            assert 10 <= len(value) <= 220, f"{where}: {tag}{value}"
            assert "?" not in value, f"{where}: preview text asks a question: {value}"
        assert "noindex" not in text, where


def test_headings_state_facts() -> None:
    """CLAUDE.md: headings state a fact or result. No questions."""
    failures = []
    for page in live_pages():
        for heading in re.findall(r"<h[1-6]\b[^>]*>(.*?)</h[1-6]>", page.read_text(encoding="utf-8"), re.S):
            words = extract_visible_text(heading).strip()
            if "?" in words:
                failures.append(f"{name(page)}: {words}")
    for script in [p for tree in ("trace", "lab", "case-studies") for p in (REPO_ROOT / tree).rglob("*.mjs")]:
        for heading in re.findall(r"<h[1-6]>([^<`]*\?[^<`]*)</h[1-6]>", script.read_text(encoding="utf-8")):
            failures.append(f"{name(script)}: {heading}")
    assert not failures, "a heading asks a question:\n  " + "\n  ".join(failures)


def test_ids_and_labels() -> None:
    for page in live_pages():
        text = page.read_text(encoding="utf-8")
        ids = ids_in(text)
        assert len(ids) == len(set(ids)), f"{name(page)} repeats an id: {[i for i in ids if ids.count(i) > 1]}"
        for refs in re.findall(r'aria-(?:labelledby|describedby|controls)="([^"]+)"', text):
            assert set(refs.split()) <= set(ids), f"{name(page)}: {refs}"
        for image in re.findall(r"<img\b[^>]*>", text):
            assert re.search(r'\balt="', image), f"{name(page)}: {image}"


def test_shared_header() -> None:
    """Keep the menu, contact details and Resume one click away on every subpage."""
    metadata = json.loads((REPO_ROOT / ".well-known/resume.json").read_text())
    digest = hashlib.sha256((REPO_ROOT / "static/resume.pdf").read_bytes()).hexdigest()
    assert digest == metadata["sha256"] and digest[:8] == metadata["version_hash"]
    pdf = "/static/resume.pdf?v=" + digest[:8]
    for page in live_pages():
        text = page.read_text(encoding="utf-8")
        assert set(re.findall(r'/static/resume[.]pdf[?]v=[0-9a-z]+', text)) == {pdf}, name(page)
        if page == INDEX_HTML:
            continue
        assert text.count('<header class="naren-bar"') == 1, name(page)
        nav = text.split('<header class="naren-bar"', 1)[1].split("</header>", 1)[0]
        for token in (pdf, 'download="Narendranath-Edara-Resume.pdf"', "mailto:", "linkedin.com/in/narendranathe",
                      "github.com/narendranathe", "/#work", "/#projects", "/#about", "/writing/"):
            assert token in nav, f"{name(page)} header is missing {token}"
    assert "static/resume-full.webp?v=" + digest[:8] in INDEX_HTML.read_text()


def test_asset_versions_match() -> None:
    result = subprocess.run([sys.executable, str(REPO_ROOT / "scripts/version-assets.py"), "--check"],
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr


def test_nothing_points_outside_the_site_or_to_retired_pages() -> None:
    """The demos run here. No page sends a visitor to a retired page or an AI-hosted copy."""
    forwards = runpy.run_path(str(REPO_ROOT / "scripts/stage-site.py"))["FORWARDS"]
    for page in public_surfaces():
        text = page.read_text(encoding="utf-8")
        assert "chatgpt.site" not in text, name(page)
        for old in forwards:
            assert not re.search(r"""["'(/]""" + re.escape(old) + r"""["'#?)]""", text) or (
                page.name == "editorial.js" and old == "previous.html"), f"{name(page)} still links to {old}"


def test_retired_addresses_forward() -> None:
    """Every old page and every old home page bookmark lands on a page and a part that exist."""
    config = runpy.run_path(str(REPO_ROOT / "scripts/stage-site.py"))
    links = config["old_home_links"]()
    for target in [*config["FORWARDS"].values(), *links.values()]:
        path, _, fragment = target.partition("#")
        page = REPO_ROOT / (path.lstrip("/") + ("index.html" if path.endswith("/") else ""))
        assert page.is_file() and page in live_pages(), target
        assert not fragment or fragment in ids_in(page.read_text(encoding="utf-8")), target
    for old in ("refresh", "design", "agent-demo", "data-platforms", "videos", "systems", "settlement", "filings",
                "lstm", "rust", "reconciliation", "try", "audit", "releases", "rollout"):
        assert old in links, old
    for old in ("jobscout.html", "autoapply-ai.html", "tailor-resume.html", "previous.html", "principles/", "decisions/",
                "postmortems/", "case-studies/decisions/retry-scope/", "case-studies/postmortems/failed-reload/"):
        assert old in config["FORWARDS"], old
    page = config["forward_page"]("/", links)
    assert "location.replace(moved[location.hash.slice(1)]" in page and "noindex" in page and "<noscript>" in page
    # The home page can hand over any unknown bookmark because the forward always ends on a real part.
    assert "location.replace('/previous.html#' + key)" in (REPO_ROOT / "editorial.js").read_text()
    # Parts of live pages that earlier links use.
    for where, anchors in {"index.html": ("work", "projects", "about", "contact", "resume", "refresh", "releases", "definitions"),
                           "case-studies/index.html": ("lstm", "rust", "settlement", "filings"),
                           "case-studies/payments/index.html": ("estimate", "architecture", "choices", "repeat"),
                           "case-studies/filing-lens/index.html": ("estimate",),
                           "lab/index.html": ("agent", "context", "kv", "lstm", "rust", "scores"),
                           "impact/index.html": ("rename", "releases", "measurements"),
                           "replays.html": ("refunds", "renewals", "join-example", "stock", "portability")}.items():
        assert set(anchors) <= set(ids_in((REPO_ROOT / where).read_text())), where


def test_sitemap_lists_every_live_page() -> None:
    body = (REPO_ROOT / "sitemap.xml").read_text(encoding="utf-8")
    listed = {loc + "index.html" if loc == "" or loc.endswith("/") else loc
              for loc in re.findall(r"<loc>https://narendranathe\.github\.io/([^<]*)</loc>", body)}
    assert listed == {name(page) for page in live_pages()}
    assert "Sitemap: https://narendranathe.github.io/sitemap.xml" in (REPO_ROOT / "robots.txt").read_text()
    missing = (REPO_ROOT / "404.html").read_text()
    for link in ('href="/impact/"', 'href="/case-studies/"', 'href="/resume/"', "noindex"):
        assert link in missing, link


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
        for name in config["FORWARDS"]:
            page = public / name / "index.html" if name.endswith("/") else public / name
            assert "This page has moved" in page.read_text(), name


# ------- Wording and facts -------
def test_no_banned_words_in_visible_copy() -> None:
    """No banned word or empty adverb in the text a visitor reads."""
    failures: list[str] = []
    for page in public_surfaces():
        body = page.read_text(encoding="utf-8")
        text = extract_visible_text(body) if page.suffix == ".html" else body
        for word in BANNED_WORDS:
            for m in re.finditer(rf"\b{re.escape(word)}", text.lower()):
                if page.suffix == ".mjs" and word == "dynamic":
                    continue
                failures.append(f"{name(page)}: {word!r} in ...{text[max(0, m.start() - 45):m.end() + 45].strip()}...")
    assert not failures, "banned word or empty adverb:\n  " + "\n  ".join(failures)


def test_no_en_or_em_dashes_in_public_copy() -> None:
    """CLAUDE.md: hyphens only. Check the characters and the entities that draw them."""
    failures: list[str] = []
    dash = r"[\u2013\u2014]|&mdash;|&ndash;|&#8211;|&#8212;|&#x201[34];"
    for page in public_surfaces():
        body = page.read_text(encoding="utf-8")
        for m in re.finditer(dash, body):
            context = body[max(0, m.start() - 45):m.end() + 45].replace("\n", " ").strip()
            failures.append(f"{name(page)}: ...{context}...")
    assert not failures, "en or em dash in public copy:\n  " + "\n  ".join(failures[:20])


def has_withheld_phrase(text: str) -> bool:
    words = re.findall(r"[a-z0-9][a-z0-9-]*", text.lower())
    return any(hashlib.sha256(" ".join(words[i:i + n]).encode()).hexdigest()[:20] in WITHHELD_HASHES
               for n in (2, 3) for i in range(len(words) - n + 1))


def test_withheld_claims_stay_off_every_page() -> None:
    failures: list[str] = []
    for page in public_surfaces():
        body = page.read_text(encoding="utf-8")
        texts = (body.lower(), extract_visible_text(body).lower() if page.suffix == ".html" else "")
        for phrase in NEVER_PUBLISH + FORBIDDEN_SCRAPPED_CLAIMS:
            if any(phrase in text for text in texts):
                failures.append(f"{name(page)}: {phrase!r}")
        failures += [f"{name(page)}: a withheld phrase" for text in texts if text and has_withheld_phrase(text)]
    assert not failures, "withheld claim on a public page:\n  " + "\n  ".join(failures)


def test_role_is_accurate() -> None:
    assert json.loads((REPO_ROOT / ".well-known/resume.json").read_text())["page_count"] == 1, "the Resume must fit on one page"
    for page in public_surfaces():
        body = page.read_text(encoding="utf-8")
        assert not re.search(r"senior (?:ai|data|ml|analytics)[\w /]*engineer", body, re.I), name(page)
        assert not re.search(r"\bData Engineer (?:1|I)\b|\b(?:Idara|Idra)\b", body), name(page)
    manifest = json.loads((REPO_ROOT / "static/site.webmanifest").read_text())
    assert manifest["short_name"] == "Narendranath Edara" and "data engineer" in manifest["description"]
    assert "Narendranath Edara</text>" in (REPO_ROOT / "scripts/social-card.svg").read_text()


def plain(markup: str) -> str:
    """Markup as one line of readable text."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup)).replace("’", "'").split())


def story(page: str, key: str) -> str:
    """The text of one article or list, found by its id."""
    tag, rest = re.search(rf'<(\w+)\b[^>]*\bid="{key}"[^>]*>(.*)', page, re.S).groups()
    return plain(rest.split(f"</{tag}>", 1)[0])


def states(text: str, *facts: str) -> None:
    """Protect the facts and leave the wording free."""
    for fact in facts:
        assert re.search(fact, text, re.I), f"missing {fact!r} in: {text[:400]}"


def test_exponenthr_facts_agree() -> None:
    """The same number means the same thing on the home page, results page, Resume and fact list."""
    pages = {where: plain((REPO_ROOT / where).read_text()) for where in EXPONENTHR_PAGES}
    everywhere = " ".join(pages.values())
    assert not re.search(r"\b70 (?:times|pipeline runs|runs)\b", everywhere)
    for where in ("index.html", "impact/index.html", "resume/index.html", "static/claims-register.csv"):
        text = pages[where]
        assert "20 or more" in text and "control table" in text and "67%" in text, where
        assert re.search(r"66 (?:seconds )?to 1[.]4", text) and "test server" in text, where
        assert re.search(r"five more", text) and re.search(r"all eight", text), where
        # Naren found the cause and built checks. IT added the retries.
        assert re.search(r"\bIT (?:\w+ ){0,3}(?:added|enabled|configured|set up|turned on)[^.]* retries", text), where
    for where in ("resume/index.html", "impact/index.html"):
        states(pages[where], r"\bspring (?:of )?2026")
    # Each story names the people who did their part.
    impact = (REPO_ROOT / "impact/index.html").read_text()
    states(story(impact, "paid-leave"), r"\bteammate\b[^.]*\beligib|\beligib[^.]*\bteammate\b", r"\bteam\b", r"\bfour clients\b|\b4 clients\b")
    states(story(impact, "validation"), r"\binfrastructure team\b", r"\bcontrol table\b", r"\bproduction data\b")
    states(story(impact, "clients"), r"(?-i:\bIT\b)[^.]*\bfixed\b|\bfixed\b[^.]*(?-i:\bIT\b)", r"\b(?:separate|different) (?:problem|issue)\b",
           r"\b(?:all )?(?:eight|8)\b", r"\bfive more\b", r"\b(?:two|2) days\b")
    states(story(impact, "nightly"), r"(?-i:\bIT\b)[^.]*\bretries\b", r"\bcompute\b", r"\bspring (?:of )?2026")
    states(story(impact, "recovery"), r"(?-i:\bIT\b)[^.]*\b(?:freed|cleared|space)\b", r"\b15\b", r"\b13\b", r"\bthree\b")
    states(story(impact, "releases"), r"\b15\b", r"\bplanned\b", r"\b14[- ]day\b", r"\bend of 2025\b", r"\beight releases\b")
    contractors = next(p for p in re.findall(r"<li\b[^>]*>(.*?)</li>", impact, re.S) if "W-4" in p)
    states(plain(contractors), r"\bteammate\b")
    states(pages["impact/index.html"], r"572,140 rows", r"\b53 work items\b[^.]*\b16 client")
    for row in (plain(re.search(r'<tr data-gt-id="E-VIEW">(.*?)</tr>', impact, re.S)[1]), pages["static/claims-register.csv"]):
        states(row, r"\bmerged\b[^.]*\bawaiting release\b[^.]*December 22, 2026")


def test_work_tools_have_examples(homepage: str) -> None:
    """Show each tool Naren uses at work under ExponentHR. Sigstore belongs to his own package."""
    group = homepage.split("<summary>ExponentHR</summary>")[1].split("</details>")[0]
    tools = dict((tool, url) for url, tool in re.findall(r'<a href="([^"]+)" data-tool="([^"]+)">', group))
    assert set(tools) == {"SQL Server · SSIS", "Azure DevOps", "Python", "PySpark", "Delta Lake", "Microsoft Fabric",
                          "Databricks", "Power BI"}
    impact = (REPO_ROOT / "impact/index.html").read_text()
    notebooks = story(impact, "notebooks")
    states(notebooks, r"\bPySpark\b", r"\bPython\b", r"\bDelta\b", r"\bFabric\b", r"\bDatabricks\b", r"\bPower BI\b")
    first_role = (REPO_ROOT / "resume/index.html").read_text().split('id="experience"', 1)[1].split("</section>", 1)[0]
    states(plain(first_role), r"\bPySpark\b", r"\bPython\b", r"\bDelta\b", r"\bFabric\b", r"\bDatabricks\b", r"\bPower BI\b")
    for page in (group, impact, first_role):
        assert "Sigstore" not in page
    package = homepage.split("<summary>repo-context-hooks</summary>")[1].split("</details>")[0]
    assert 'data-tool="Sigstore"' in package


def test_claims_register_in_sync_with_page() -> None:
    """The claims register must be generated from the page, not kept by
    hand, and must not publish anything unresolved.

    build-claims-register.py --check enforces three things at once: the
    committed CSV matches what the page currently claims, every
    data-gt-id has an evidence row behind it, and no VERIFY or BLOCKED
    id has leaked into visible markup. A register that disagrees with
    the page is worse than no register, so this is a build failure
    rather than a note."""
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


# ------- Home page -------
def test_current_homepage_identity(homepage: str) -> None:
    name = "Narendranath Edara"
    assert re.findall(r"<h1[^>]*>(.*?)</h1>", homepage) == [name + " <span>Data Engineer</span>"]
    assert f"<title>{name} · Data Engineer" in homepage
    assert f'property="og:title" content="{name} · Data Engineer' in homepage
    assert '<link rel="canonical" href="https://narendranathe.github.io/">' in homepage
    assert "noindex" not in homepage.lower()
    assert not re.search(r"\bData Engineer (?:1|I)\b|\b(?:Idara|Idra)\b", homepage)
    person = json.loads(homepage.split('type="application/ld+json">')[1].split("</script>")[0])
    assert (person["@type"], person["name"], person["jobTitle"]) == ("Person", name, "Data Engineer")
    assert person["worksFor"]["name"] == "ExponentHR"
    assert {"Apache Iceberg", "Delta Lake", "Databricks AI/BI Genie", "Databricks", "PySpark", "Microsoft Fabric",
            "Power BI"} <= set(person["knowsAbout"])
    hero = homepage.split('id="hero"')[1].split("</section>")[0]
    for required in ("Dallas, Texas", "ExponentHR", "E-SCOPE", "E-CADENCE", "E-LOAD-METRICS", "E-MAINT", "E2-CICD",
                     'alt="Narendranath Edara, Data Engineer"', 'fetchpriority="high"'):
        assert required in hero, required
    assert re.search(r'<img\b(?=[^>]*width="\d+")(?=[^>]*height="\d+")[^>]*>', hero)
    for image in re.findall(r'src(?:set)?="([^"]+)"', hero):
        assert image.startswith(("static/originals/", "static/tools/")) and (REPO_ROOT / image).is_file(), image


def test_editorial_projects_and_proof(homepage: str) -> None:
    def section(key):
        return homepage.split(f'id="{key}"', 1)[1].split('</section>', 1)[0]

    stories = re.findall(r"<h[34]\b[^>]*>(.*?)</h[34]>", homepage, re.S)
    assert len(stories) >= 15
    assert sum(bool(re.match(r"^I\b", extract_visible_text(h))) for h in stories) <= 3
    hero = section("hero").split('class="tools"', 1)[1].split('</nav>', 1)[0]
    tools = {extract_visible_text(content): url for url, content in
             re.findall(r'<a [^>]*href="([^"]+)".*?>(.*?)</a>', hero, re.S)}
    # The top row holds tools from paid work. Each link opens the work behind it.
    assert set(tools) == {"SQL Server", "SSIS", "Python", "Azure DevOps", "PySpark", "Microsoft Fabric", "Databricks", "Power BI"}
    assert hero.count('title="Paid work') == len(tools)
    assert tools["SSIS"] == "#refresh" and "SSIS" in section("work")
    assert {tools[t] for t in ("Python", "PySpark", "Microsoft Fabric", "Power BI")} == {"/impact/#notebooks"}
    personal = section("skills").split("<summary>portfolio-risk-analytics</summary>")[1].split("</details>")[0]
    assert 'data-kind="personal" data-gt-id="P-RISK"' in section("skills")
    for tool in ("PySpark", "Kafka"):
        assert re.search(rf'/src/streaming/spark_kafka_consumer.py[^"]*" data-tool="{tool}"', personal), tool
    projects = section("projects")
    assert 'class="feature" id="lakehouse"' in projects
    assert projects.index("lakehouse-decisions") < projects.index("portfolio-risk-analytics") < projects.index("$140")
    assert "repo-context-hooks" not in projects
    assert all(name in projects for name in ("Kafka", "PySpark", "Delta Lake"))
    refunds = projects.split('id="lakehouse"', 1)[1].split('</article>', 1)[0]
    states(plain(refunds), r"\bSQLite\b", r"\b15\b[^.]*\balready refunded\b", r"\blog\b[^.]*\ball 16\b|\ball 16\b[^.]*\blog")
    assert 'href="replays.html"' in projects
    for page in (projects, section("skills"), (REPO_ROOT / "portfolio-risk.html").read_text(),
                 (REPO_ROOT / "case-studies/market-data/index.html").read_text()):
        assert "Kafka record timestamp" in page and "processing-time windows" in page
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
    assert len(pdfs) >= 2 and len(set(pdfs)) == 1
    roles = ("exponent", "missouri", "c2fo", "udaan", "zomato")
    positions = [homepage.index(f'id="role-{role}"') for role in roles]
    assert positions == sorted(positions)
    assert "Aug 2023 to Jul 2024" in homepage
    assert '<h3>ExponentHR</h3><span>Data Engineer</span><small>July 2024 to present</small>' in homepage
    assert plain(homepage.split('id="contact"')[1].split("<h2", 1)[1].split("</h2>")[0].split(">", 1)[1])
    for link in ("/impact/", "/impact/#loads", "/impact/#copies", "/impact/#paid-leave", "/impact/#recovery", "/case-studies/payments/#audit"):
        assert f'href="{link}"' in homepage, link
    assert "actions/workflows/project-examples.yml" in homepage


def test_current_homepage_claims_and_accessibility(homepage: str) -> None:
    production = homepage.split('id="work"', 1)[1].split('</section>', 1)[0]
    # Each story has its own scope. The compute reduction belongs to CDC alone.
    assert production.index("E-NIGHTLY") < production.index("E-SCOPE") < production.index("E-REFRESH") < production.index("E-VALID")
    assert production.count('class="diagram"') == 4
    nightly = plain(production.split('id="clients"', 1)[0])
    # Naren found the cause and built the checks. IT added the retries, which cost compute.
    states(nightly, r"(?-i:\bIT\b)[^.]*\bfive\b[^.]*\bretr", r"\b(?:extra|more) compute\b", r"\bno silent failures?\b",
           r"\bI (?:also )?(?:built|wrote|made)\b[^.]*\bchecks\b", r"\bSSIS run history\b|\bjob history\b",
           r"\brestart", r"\bmissed\b", r"\bstuck\b", r"\balert")
    assert "67%" not in production.split('id="refresh"')[0]
    assert "67%" in production and "server CPU metrics" in production
    states(plain(homepage), r"\btest server\b[^.]*\b66 seconds to 1[.]4\b|\b66 seconds to 1[.]4\b[^.]*\btest server\b")
    assert 'href="/impact/"' in production
    schedule = plain(re.search(r'<p data-gt-id="E-VIEW">(.*?)</p>', (REPO_ROOT / "now/index.html").read_text(), re.S)[1])
    states(schedule, r"\bproject(?:ed|ion)\b[^.]*\b42 million\b", r"\bawaiting release\b")
    hero = homepage.split('id="hero"',1)[1].split("</section>",1)[0]
    assert hero.count('role="listitem"') == 4
    assert hero.count('class="stat s') == 4
    lead = plain(re.search(r'<p class="lead"[^>]*>(.*?)</p>', hero, re.S)[1])
    states(lead, r"\bprimary developer\b", r"\bpayroll\b", r"\bhundreds of companies\b", r"\brelease", r"\brecover")
    # A screen reader and a sighted visitor get the same result.
    results = {gt: (plain(spoken), plain(seen)) for gt, spoken, seen in re.findall(
        r'<div class="stat s\d" data-gt-id="([^"]+)"[^>]*><span class="sr">(.*?)</span>(.*?)</div></div></div>', hero, re.S)}
    for gt, facts in {"E-LOAD-METRICS": (r"\b30\b", r"\b8\b", r"\b67%[^.]*compute\b"), "E-CADENCE": (r"\bplanned\b", r"\b14 days\b"),
                      "E-SCOPE": (r"\b8 clients\b", r"\b(?:2|two) days\b", r"\b(?:3|three)\b", r"\b(?:5|five)\b"),
                      "E-MAINT": (r"\b15 databases\b", r"\b(?:1|one) day\b", r"(?-i:\bIT\b)")}.items():
        for text in results[gt]:
            states(text, *facts)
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
    states(story(cv, "summary"), r"\bData Engineer\b", r"\bpayroll\b", r"\bwarehouse\b", r"\bhundreds of companies\b")
    skills = cv.split('id="technical"', 1)[1].split('id="experience"', 1)[0]
    assert re.findall(r'<strong>([^<]+)</strong>', skills) == [
        "Data Engineering:", "Streaming &amp; Storage:", "Cloud &amp; Delivery:", "BI &amp; AI:",
    ]
    assert "Used in Public Projects" not in cv
    for tool in ("Apache Spark", "PySpark", "Kafka", "GitHub Actions", "Power BI", "SSRS", "Python", "Delta Lake",
                 "Databricks", "Microsoft Fabric"):
        assert tool in skills, tool
    assert "<strong>Data Engineer</strong> | <em>ExponentHR</em>" in cv
    first_role = cv.split('id="experience"',1)[1].split("</section>",1)[0]
    assert "July 2024 - Present | Dallas, TX" in first_role
    states(plain(first_role), r"\b15 production releases\b", r"\ball eight\b", r"\bClaude Code\b", r"\btest server\b",
           r"\b66 (?:seconds )?to 1[.]4 seconds\b", r"\b67%", r"(?-i:\bIT\b)[^.]*\bretries\b", r"\b15 databases\b")
    for required in ("8 clients", "15 production releases", "$3,200", "Databricks AI/BI Genie",
                     "Claude Code", "Model Context Protocol", "E-SCOPE", "M-COST", "E-MCP", "E-AICTX"):
        assert required in homepage, required
    replay = (REPO_ROOT / "replays.html").read_text()
    ids = set(ids_in(replay))
    for required in ("P-PARITY", 'id="stock"', 'role="status" id="flowstatus"', "22 units"):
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
        "exponent": ["SQL Server", "SSIS", "Python", "PySpark", "Delta Lake", "Microsoft Fabric", "Databricks", "Power BI", "Azure DevOps"],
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


# ------- Demos and projects -------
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
            states(plain(card), r"\bSQLite\b", r"\bsimulated \$84\b", r"\ball 16\b")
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


def test_project_pages() -> None:
    """Each project offers something to run, its source, a pinned output and a passing run."""
    projects = (REPO_ROOT / "case-studies/index.html").read_text()
    for key, repo in {"settlement": "fraud-detection-ml-platform", "rust": "fraud-detection-ml-platform",
                      "filings": "portfolio-risk-analytics", "lstm": "portfolio-risk-analytics"}.items():
        part = projects.split(f'id="{key}"', 1)[1].split("</article>", 1)[0]
        root = f"https://github.com/narendranathe/{repo}"
        assert f"{root}/tree/main/projects/" in part, key
        assert re.search(re.escape(root) + r"/blob/[0-9a-f]{40}/projects/", part), key
        assert f"{root}/actions/runs/" in part, key
    payments = (REPO_ROOT / "case-studies/payments/index.html").read_text()
    filings = (REPO_ROOT / "case-studies/filing-lens/index.html").read_text()
    assert 'id="audit"' in payments and "audit.mjs" in payments and "Sample data" in payments
    assert 'id="lookup"' in filings and "lookup.mjs" in filings
    # The visitor must never read that Naren trained a model that he only used.
    agent = (REPO_ROOT / "trace/index.html").read_text()
    assert "an open model I didn’t train" in agent and "small decision tree" in agent
    for item in ("model", "evaluation", "flow", "prompts", "cases", "agent-screen", "replay-qwen"):
        assert f'id="{item}"' in agent, item


def test_recordings() -> None:
    """Linked recordings play before they finish loading and their captions end with the picture."""
    for film in ("trace", "settlement", "filings", "refunds", "renewals"):
        root = REPO_ROOT / "static/demos" / film
        video = root.with_suffix(".mp4").read_bytes()
        assert b"ftyp" in video[:32] and b"avc1" in video, film
        assert video.index(b"moov") < video.index(b"mdat"), film
        captions = root.with_suffix(".vtt").read_text()
        assert captions.startswith("WEBVTT"), film
        start = video.index(b"mvhd") + 4
        size = 8 if video[start] == 1 else 4
        pos = start + 4 + 2 * size
        scale = int.from_bytes(video[pos:pos + 4], "big")
        seconds = int.from_bytes(video[pos + 4:pos + 4 + size], "big") / scale
        hours, minutes, last = map(float, re.findall(r"--> (\d+):(\d+):(\d+\.\d+)", captions)[-1])
        assert abs(seconds - (hours * 3600 + minutes * 60 + last)) < 0.12, f"{film} captions out of sync"
        assert root.with_suffix(".jpg" if film == "trace" else ".webp").is_file(), film


def test_browser_code() -> None:
    if shutil.which("node"):
        for command in (["node", "lab/checks.mjs"], ["node", "--test", "scripts/check-guides.mjs", "scripts/check-tools.mjs"]):
            result = subprocess.run(command, cwd=REPO_ROOT, capture_output=True, text=True)
            assert result.returncode == 0, result.stdout + result.stderr


def test_package_post() -> None:
    post = (REPO_ROOT / "content/posts/repo-context-hooks-supply-chain.html").read_text(encoding="utf-8")
    for part in ("problem", "design", "release", "tradeoffs"):
        assert f'id="{part}"' in post, part
    words = len(extract_visible_text(post.split("<main", 1)[1].split("</main>", 1)[0]).split())
    assert 350 <= words <= 1200, f"{words} words. Keep this a five-minute read."
    assert '"jobTitle":"Data Engineer"' in post
    assert "content/posts/repo-context-hooks-supply-chain.html" in INDEX_HTML.read_text()


def test_portfolio_experiments() -> None:
    """Run payment reconciliation and SQL regression cases against SQLite."""
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "examples" / "evaluate.py")],
        capture_output=True, text=True, timeout=15,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "WRONG_ACCOUNT" in result.stdout and "6/6" in result.stdout


def test_case_study_demos() -> None:
    """Require the exact failure cases the public pages ask readers to reproduce."""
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


# ------- Test runner -------
# Every check in this file runs, in order.
TESTS = [check for title, check in list(globals().items()) if title.startswith("test_")]


def run_self_test() -> int:
    homepage = INDEX_HTML.read_text(encoding="utf-8")
    failed = 0
    print(f"portfolio self-test ({len(TESTS)} checks)...")
    for fn in TESTS:
        try:
            fn(homepage) if fn.__code__.co_argcount else fn()
            print(f"  ok    {fn.__name__}")
        except (AssertionError, OSError, ValueError, KeyError, IndexError, TypeError, AttributeError, StopIteration) as e:
            failed += 1
            print(f"  FAIL  {fn.__name__}\n        {e}")
    if failed:
        print(f"\n{failed}/{len(TESTS)} failed")
        return 1
    print(f"\nall {len(TESTS)} checks passed")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Checks for the public pages of the portfolio")
    parser.add_argument("--self-test", action="store_true", help="run every check")
    if parser.parse_args().self_test:
        return run_self_test()
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
