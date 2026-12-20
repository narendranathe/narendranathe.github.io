"""Build the precise social preview chart from its editable SVG, then refresh the share URL."""
from pathlib import Path
import hashlib
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    subprocess.run(["node", "lab/checks.mjs"], cwd=ROOT, check=True)
    svg = ROOT / "scripts/social-card.svg"
    jpg = ROOT / "static/og-image.jpg"
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp) / "card.png"
        subprocess.run(["inkscape", str(svg), "--export-filename=" + str(png)], check=True)
        subprocess.run(["magick", str(png), "-strip", "-sampling-factor", "4:4:4",
                        "-quality", "93", str(jpg)], check=True)
    ver = hashlib.sha256(jpg.read_bytes()).hexdigest()[:8]
    for path in (ROOT / "index.html", ROOT / "lab/index.html"):
        path.write_text(re.sub(r"og-image\.jpg\?v=[0-9a-f]{8}", "og-image.jpg?v=" + ver, path.read_text()))
    print(f"{jpg.name} v={ver}")


if __name__ == "__main__":
    main()
