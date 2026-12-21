# Portfolio assets

The browser tab uses a green monogram. The phone icon and homepage use the portrait. Keep the original photograph in the local input directory and commit only the generated assets.

## Generating the images

Run these commands from the repository root. The social card uses the headline and refresh times in [its editable SVG](../scripts/social-card.svg). Review the labels and numbers before regenerating it.

```sh
pip install -r scripts/requirements.txt
python3 scripts/snap-favicon.py
python3 scripts/snap-hero-variants.py
python3 scripts/snap-og-card.py
```

The favicon and portrait scripts use the current local source or their documented fallback. Check the portrait at phone and desktop widths. Keep the 860px breakpoint in the preload hints and picture sources aligned. The desktop portrait has a maximum display width of 380px.

## Updating the résumé

The [public PDF](https://narendranathe.github.io/static/resume.pdf) has a permanent address so links in old messages keep working. The site adds a version to download links so readers can get the latest file after an update.

Place the new source PDF at `scripts/_in/resume.pdf`. The input directory is ignored by Git. Check the text and links in the online résumé before publishing.

```sh
python3 scripts/snap-resume.py
python3 scripts/snap-resume.py --self-test
python3 scripts/test-portfolio.py --self-test
```

The script strips metadata, writes the PDF, generates a first-page image and refreshes the metadata file and PDF links. Check the page preview and update its image reference if the preview changes. Review the generated files and confirm the downloaded copy opens as `Naren.pdf`.

The [metadata file](../.well-known/resume.json) follows the [schema in this repository](../static/resume.schema.json). The detection path is an experimental convention. Use the PDF URL for anyone looking for a copy.
