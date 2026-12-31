# Portfolio assets

The browser tab uses a close crop of the portrait. The page header keeps the NE mark. The social preview pairs the same portrait with the name, role and three results.

## The tab icons use the square portrait

Run these commands from the repository root in a Python 3.12 environment. Install the dependencies once.

```sh
python3 -m pip install -r scripts/requirements.txt
python3 scripts/snap-favicon.py --tabs-only
```

The script crops [the square portrait](../static/originals/headshot-avatar.jpg) and writes 16, 32 and 48 pixel PNGs plus an ICO. It checks that all three ICO frames match their PNGs. Review the face at actual size on both light and dark tabs. Copy the printed URL versions into the icon links when the image changes.

To replace the photo, place the new headshot in the ignored `scripts/_in/` directory as `headshot-2026.webp`, `.jpg`, `.jpeg` or `.png`. With no local input, the scripts use the existing portrait under `static/originals/`. Regenerate the hero, square portrait, tab icons and phone icons together.

```sh
python3 scripts/snap-hero-variants.py
python3 scripts/snap-favicon.py
```

Check that all hero formats show the same photograph. If the script skips AVIF, regenerate those variants in an environment with AVIF support before using them. Review the generated assets and keep private originals out of Git.

## The link preview shows three production results

Edit [the social card](../scripts/social-card.svg). The script uses the local 800-pixel portrait, DM Sans web fonts and the system serif font. Use Georgia for the same appearance as the portfolio. The build needs Node.js and Chrome or Chromium. Set `CHROME_BIN` to the browser executable if necessary.

```sh
python3 scripts/snap-og-card.py
```

The script renders [the 1200 × 630 JPEG](../static/og-image.jpg) and refreshes its version in the HTML metadata. Use `--no-rewrite-html` to generate only the image. Review the name, face, role and all three results at 360 pixels wide. Keep the image description in sync with the card.

## Updating the Resume from the supplied PDF

Keep the source document outside the repository. Copy the approved PDF to the ignored `scripts/_in/resume.pdf` path. Run the asset script without the HTML printing option. This strips PDF metadata and refreshes both previews, the [metadata file](../.well-known/resume.json) and all versioned download links. Match [the web page](../resume/index.html) to the PDF text and links.

```sh
python3 scripts/snap-resume.py
python3 scripts/snap-resume.py --self-test
python3 scripts/build-claims-register.py
python3 scripts/test-portfolio.py --self-test
```

Check that the [PDF](../static/resume.pdf) still renders like the original, fits on one page and downloads as `Narendranath-Edara-Resume.pdf`.
