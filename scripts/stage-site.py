#!/usr/bin/env python3
"""Build the public directory for GitHub Pages and local previews."""
from html import escape
from pathlib import Path
import json
import shutil

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "dist"

# Only these entry points and public trees may enter the Pages artifact.
# Keep individual exceptions narrow, especially under .well-known.
PUBLIC_FILES = (
    "index.html", "404.html", "replays.html", "fintune.html",
    "portfolio-risk.html", "fraud-detection.html", "robots.txt", "sitemap.xml",
    ".well-known/resume.json",
    "editorial.css", "editorial.js", "field.css", "field.js", "motion.css", "motion.js",
    "reader-nav.css", "reader-nav.js", "reading.css", "run-data.js", "stories.css",
)
PUBLIC_TREES = (
    "trace", "lab", "static", "content", "case-studies",
    "impact", "writing", "now", "resume", "proof", "examples",
)

# The home page before December 2026. Each line sends its old bookmarks to one place.
# A target that ends in "#" keeps the bookmark's own name.
OLD_HOME = {
    "/replays.html#stock": "refresh refresh-title retry-actions deliver restore batch-result retry send clash replay-answer "
                           "try try-title challenges progress next-demo finish-demo reset-demo stock units changed flowstatus",
    "/replays.html#join-example": "audit order-lines total-label order-sum audit-answer modeling inflated explain join-example",
    "/replays.html#renewals": "ledger commit-state balances writes duplicates balance budget cap minus limit plus budget-answer "
                              "renewals anim-renewals",
    "/replays.html#refunds": "refunds anim-refunds",
    "/replays.html#": "portability",
    "/impact/#copies": "design systems pipeline provisioning diagram-az-title diagram-az-desc",
    "/impact/": "decisions work-title incidents production-title",
    "/impact/#releases": "releases rollout",
    "/impact/#recovery": "maintenance-recovery",
    "/impact/#loads": "incremental",
    "/lab/#scores": "data-platforms score-grid score-count score-note score-source",
    "/lab/#": "context kv lstm rust agent",
    "/lab/#context": "evidence coverage-count evidence-list token-use",
    "/trace/": "agent-lab agent-demo agent-work",
    "/trace/#": "replay-qwen investigate agent-screen case-form scenario amount-field shift mode trace trace-mode counter flow "
                "observation model prompts prompt-list evaluation eval-chart eval-status cases case-results rerun",
    "/case-studies/": "gallery videos streaming player movie movie-title close-video open-lab open-mp4",
    "/case-studies/filing-lens/": "filings",
    "/case-studies/payments/": "settlement settlement-demo payouts allocation harbor birch delta allocation-decision reconciliation "
                               "scenario-label feed-case ref-a raw-a ref-b raw-b ref-sum raw-sum decision why",
    "/fraud-detection.html": "fraud",
    "/#open-source": "hooks",
    "/#clients": "priorities",
    "/#about": "experience engineering career-title",
    "/#skills": "skills-title",
    "/#": "work projects about contact skills definitions research open-source resume "
          "role-exponent role-missouri role-c2fo role-udaan role-zomato",
    "/": "site-header menu home overview hero projects-title footer-year",
}
RELOAD = "/writing/when-to-retry-a-reload/"
PAYCHECKS = "/writing/why-distinct-loses-paychecks/"
# Retired pages. Each path keeps working and forwards to the page that now tells the story.
FORWARDS = {
    "previous.html": "/",
    "principles/": "/impact/",
    "decisions/": "/impact/",
    "postmortems/": RELOAD,
    "case-studies/decisions/": "/impact/",
    "case-studies/decisions/release-approval/": "/impact/#releases",
    "case-studies/decisions/retry-scope/": RELOAD,
    "case-studies/decisions/paycheck-grain/": PAYCHECKS,
    "case-studies/postmortems/": RELOAD,
    "case-studies/postmortems/failed-reload/": RELOAD,
    "case-studies/paycheck-grain/": PAYCHECKS,
    "case-studies/which-reviews-count/": "/impact/",
    "autoapply-ai.html": "/case-studies/",
    "jobscout.html": "/case-studies/",
    "tailor-resume.html": "/case-studies/",
}


def old_home_links():
    """Return every old home page bookmark and the address that replaces it."""
    links = {}
    for target, names in OLD_HOME.items():
        for name in names.split():
            if name in links:
                raise ValueError(f"Two targets for #{name}")
            links[name] = target + name if target.endswith("#") else target
    return links


def forward_page(target, links=None):
    script = f"location.replace({json.dumps(target)})"
    if links:
        script = (f"const moved={json.dumps(links, separators=(',', ':'))};"
                  f"location.replace(moved[location.hash.slice(1)]||{json.dumps(target)})")
    href = escape(target, quote=True)
    return (f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>This page has moved · Narendranath Edara</title><meta name="robots" content="noindex">'
            f'<link rel="canonical" href="https://narendranathe.github.io{href.partition("#")[0]}">'
            f'<script>{script}</script>'
            f'<noscript><meta http-equiv="refresh" content="0; url={href}"></noscript></head>'
            f'<body><p>This page has moved. <a href="{href}">Go to the new page</a></p></body></html>\n')


def exclude_local_files(directory, names):
    # copytree and the Pages archive action both follow symlinks by default.
    return [name for name in names if name.startswith(".") or name == "__pycache__"
            or (Path(directory) / name).is_symlink()]


def stage():
    if DEST.exists():
        shutil.rmtree(DEST)
    DEST.mkdir()
    for name in PUBLIC_FILES + PUBLIC_TREES:
        source = ROOT / name
        if source.resolve() != source:
            raise ValueError(f"Refusing to stage a symlink: {name}")
        target = DEST / name
        if name in PUBLIC_TREES:
            shutil.copytree(source, target, ignore=exclude_local_files)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
    for name, target in FORWARDS.items():
        page = DEST / name / "index.html" if name.endswith("/") else DEST / name
        if page.exists():
            raise ValueError(f"A live page and a forward share {name}")
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(forward_page(target, old_home_links() if name == "previous.html" else None), encoding="utf-8")
    print(f"Staged {sum(p.is_file() for p in DEST.rglob('*'))} public assets in {DEST}")


if __name__ == "__main__":
    stage()
