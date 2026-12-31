#!/usr/bin/env python3
"""Build the public directory for GitHub Pages and local previews."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "dist"

# Only these entry points and public trees may enter the Pages artifact.
# Keep individual exceptions narrow, especially under .well-known.
PUBLIC_FILES = (
    "index.html", "previous.html", "replays.html", "compare.html", "fintune.html",
    "portfolio-risk.html", "fraud-detection.html", "autoapply-ai.html",
    "jobscout.html", "tailor-resume.html", "robots.txt", "sitemap.xml",
    ".well-known/resume.json",
    "editorial.css", "editorial.js", "app.js", "field.js", "lifecycle.mjs", "motion.js", "portfolio.mjs",
    "reader-nav.js", "run-data.js", "workshop.mjs",
    "field.css", "motion.css", "personal.css", "portfolio.css", "reader-nav.css",
    "reading.css", "recruiter.css", "styles.css", "styles-2.css", "styles-3.css",
    "styles-4.css", "workshop.css",
)
PUBLIC_TREES = (
    "trace", "lab", "static", "content", "case-studies", "decisions", "postmortems",
    "impact", "writing", "now", "principles", "resume", "proof", "examples",
)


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
    print(f"Staged {sum(p.is_file() for p in DEST.rglob('*'))} public assets in {DEST}")


if __name__ == "__main__":
    stage()
