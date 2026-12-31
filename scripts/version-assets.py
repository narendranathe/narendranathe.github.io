#!/usr/bin/env python3
"""Set the ?v= on every local asset link to that file's own hash.

Browsers keep a file until its address changes, so a stale ?v= can pair a new
page with an old script. Run this after editing any CSS, JavaScript or image.

    python3 scripts/version-assets.py            # rewrite the links
    python3 scripts/version-assets.py --check    # fail if any link is stale
"""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ("*.html", "*.js", "trace/*", "lab/*", "impact/*", "case-studies/**/*", "writing/**/*.html",
         "now/*.html", "resume/*.html", "content/**/*.html")
KINDS = {".html", ".js", ".mjs", ".css"}
LINK = re.compile(r"""(?P<path>[\w./@-]+[.](?:css|m?js|jpg|png|webp|pdf|json|wasm))[?]v=(?P<v>[0-9a-z-]+)""")
# These two carry the resume PDF's hash instead of their own. snap-resume.py sets them.
RESUME_IMAGES = {"resume-full.webp", "resume-page1-preview.png"}


def resolve(page: Path, link: str) -> Path:
    link = link.removeprefix("https://narendranathe.github.io").removeprefix("//narendranathe.github.io")
    return ROOT / link.lstrip("/") if link.startswith("/") else (page.parent / link).resolve()


def digest(path: Path) -> str:
    size = 9 if path.suffix in {".css", ".js", ".mjs", ".json", ".wasm"} else 8
    return hashlib.sha256(path.read_bytes()).hexdigest()[:size]


def update(page: Path) -> tuple[str, str]:
    before = page.read_text(encoding="utf-8")

    def swap(match: re.Match) -> str:
        path = match["path"]
        asset = resolve(page, path)
        if asset.name in RESUME_IMAGES:
            return match[0]
        if not asset.is_file():
            raise SystemExit(f"{page.relative_to(ROOT)} links to a missing file: {path}")
        return f"{path}?v={digest(asset)}"

    return before, LINK.sub(swap, before)


def main() -> int:
    check = "--check" in sys.argv[1:]
    pages = sorted({p for glob in PAGES for p in ROOT.glob(glob) if p.is_file() and p.suffix in KINDS})
    # A script can import another versioned script, so repeat until nothing changes.
    for _ in range(6):
        stale = []
        for page in pages:
            before, after = update(page)
            if before != after:
                stale.append(str(page.relative_to(ROOT)))
                if not check:
                    page.write_text(after, encoding="utf-8")
        if check or not stale:
            break
    if check and stale:
        print("Stale asset versions. Run python3 scripts/version-assets.py\n  " + "\n  ".join(stale), file=sys.stderr)
        return 1
    print(f"Asset versions match in {len(pages)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
