#!/usr/bin/env python3
"""Render the portfolio's editable social card with the local photo and fonts."""
import argparse
import base64
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SVG = ROOT / "scripts/social-card.svg"
OUTPUT = ROOT / "static/og-image.jpg"


def chrome_binary():
    for name in (os.getenv("CHROME_BIN"), "google-chrome", "chromium",
                 "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"):
        if name and shutil.which(name):
            return name
    raise SystemExit("Set CHROME_BIN to your Chrome or Chromium executable.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-rewrite-html", action="store_true",
                        help="Print the new image URL without changing page metadata.")
    args = parser.parse_args()
    subprocess.run(["node", "lab/checks.mjs"], cwd=ROOT, check=True)
    markup = SVG.read_text(encoding="utf-8")
    # Embed the exact local files so the browser needs no network or filesystem
    # permissions beyond the generated document itself.
    for source, mime in (
        ("../static/type/DMSans_400Regular.woff", "font/woff"),
        ("../static/type/DMSans_700Bold.woff", "font/woff"),
        ("../static/originals/headshot-hero-800.jpg", "image/jpeg"),
    ):
        if source not in markup:
            raise ValueError(f"Missing asset reference in {SVG.name}: {source}")
        encoded = base64.b64encode((SVG.parent / source).read_bytes()).decode("ascii")
        markup = markup.replace(source, f"data:{mime};base64,{encoded}")
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        page, png = tmp / "card.html", tmp / "card.png"
        page.write_text(
            '<!doctype html><meta charset="utf-8">'
            '<style>body {margin:0} svg {display:block}</style>' + markup, encoding="utf-8")
        subprocess.run([
            chrome_binary(), "--headless", "--disable-background-networking",
            "--hide-scrollbars",
            "--force-device-scale-factor=1", "--force-color-profile=srgb",
            "--window-size=1200,630", "--virtual-time-budget=2000",
            f"--user-data-dir={tmp / 'profile'}", f"--screenshot={png}", page.as_uri(),
        ], check=True, timeout=45)
        with Image.open(png) as image:
            if image.size != (1200, 630):
                raise RuntimeError(f"Unexpected image size {image.size}")
            image.convert("RGB").save(OUTPUT, quality=94, subsampling=0, optimize=True)
    version = hashlib.sha256(OUTPUT.read_bytes()).hexdigest()[:8]
    if not args.no_rewrite_html:
        for directory in (ROOT, ROOT / "lab", ROOT / "content/posts", ROOT / "resume"):
            for path in directory.glob("*.html"):
                html = path.read_text(encoding="utf-8")
                updated = re.sub(r"og-image\.jpg\?v=[0-9a-f]{8}", "og-image.jpg?v=" + version, html)
                if updated != html:
                    path.write_text(updated, encoding="utf-8")
    print(f"static/og-image.jpg?v={version}")


if __name__ == "__main__":
    main()
