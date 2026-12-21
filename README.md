# Narendranath Edara | Data platforms and applied AI

[Portfolio](https://narendranathe.github.io/) · [Resume (PDF)](https://narendranathe.github.io/static/resume.pdf) · [GitHub profile](https://github.com/narendranathe) · [LinkedIn](https://www.linkedin.com/in/narendranathe/)

I own data pipelines from source ingestion through semantic modeling, deployment and incident recovery. The live examples show how I investigate a number before a research analyst, payments operator or AI agent acts on it.

## Projects with reproducible results

| GitHub project | What the run showed | Evidence |
| --- | --- | --- |
| [Filing Lens](https://github.com/narendranathe/portfolio-risk-analytics/tree/main/projects/filing-lens) | 117 SEC observations. A filing cutoff distinguishes two reported values for the same period. | [Live](https://financial-data-lab.narendranath9.chatgpt.site/) · [CI](https://github.com/narendranathe/portfolio-risk-analytics/actions/runs/50835258877) |
| [Settlement Control](https://github.com/narendranathe/fraud-detection-ml-platform/tree/main/projects/settlement-control) | Detected a simulated $140 shortfall in a batch that balances. | [Live](https://financial-data-lab.narendranath9.chatgpt.site/?view=settlement) · [CI](https://github.com/narendranathe/fraud-detection-ml-platform/actions/runs/50834905598) |
| [Market feed monitor](https://github.com/narendranathe/portfolio-risk-analytics/tree/main/projects/feed-watch) | Four models missed six late records in a 411-target Kinesis holdout. A separate watchdog flags delays and silence. | [Results](https://github.com/narendranathe/portfolio-risk-analytics/blob/fe06055d31656f7cbf4c16d73b40c2f5b5e741fd/projects/feed-watch/example.json) · [Test run](https://github.com/narendranathe/portfolio-risk-analytics/actions/runs/50662172384) · [Case study](https://narendranathe.github.io/case-studies/#lstm) |
| [Fraud score reconciliation](https://github.com/narendranathe/fraud-detection-ml-platform/tree/main/projects/score-reconciliation) | The Rust release rule agreed with Python on 90 synthetic batches. Four were held, including a missing score masked by a duplicate. | [Results](https://github.com/narendranathe/fraud-detection-ml-platform/blob/f341d432c25c6a279594342d34903e7c4ccd6e6f/projects/score-reconciliation/example.json) · [Test run](https://github.com/narendranathe/fraud-detection-ml-platform/actions/runs/50662178086) · [Case study](https://narendranathe.github.io/case-studies/#rust) |

## Run the demos

| Open the interactive example | What to change | Watch the recording |
| --- | --- | --- |
| [Filing Lens](https://financial-data-lab.narendranath9.chatgpt.site/) | Change the date to compare reported values. | [MP4 · 22 s](https://narendranathe.github.io/static/demos/filings.mp4) |
| [Settlement Control](https://financial-data-lab.narendranath9.chatgpt.site/?view=settlement) | Compare offsetting errors, retries and conflicts. | [MP4 · 22 s](https://narendranathe.github.io/static/demos/settlement.mp4) |
| [KV cache](https://narendranathe.github.io/lab/#kv) | Edit the prompt. | [MP4 · 33 s](https://narendranathe.github.io/static/demos/kv.mp4) |
| [LSTM forecasting](https://narendranathe.github.io/lab/#lstm) | Compare the trends. | [MP4 · 33 s](https://narendranathe.github.io/static/demos/lstm.mp4) |
| [Python to Rust](https://narendranathe.github.io/lab/#rust) | Test the port. | [MP4 · 30 s](https://narendranathe.github.io/static/demos/rust.mp4) |
| [Data quality agent](https://narendranathe.github.io/lab/#agent) | Add a line item and inspect the duplicate revenue check. | [MP4 · 23 s](https://narendranathe.github.io/static/demos/agent.mp4) |
| [Context budget](https://narendranathe.github.io/lab/#context) | Switch from 90 to 60 tokens and find five questions that lost evidence. | [MP4 · 20 s](https://narendranathe.github.io/static/demos/context.mp4) |

Filing Lens uses public SEC data. The merchant cases use simulated transactions. [Lab methods](lab/README.md) cover the local experiments.

## Production work

- [Pipeline design](https://narendranathe.github.io/#pipeline). I replaced full reloads with change data capture and idempotent merges. A 30-minute refresh now finishes in under eight minutes with 67% lower compute cost.
- [Release leadership](https://narendranathe.github.io/#releases). After supporting eight releases, I took ownership of CI/CD. Automating deployments and coordinating sign-off cut the release cycle from three months to 14 days.
- [Maintenance recovery](https://narendranathe.github.io/#maintenance-recovery). I found roughly 15 databases that had missed scheduled work and led a phased rebuild with IT. We restored reporting 90 minutes before the window closed.

These are production results from my work at ExponentHR. [See how I planned the recovery](https://narendranathe.github.io/case-studies/postmortems/failed-reload/), [coordinated approvals](https://narendranathe.github.io/case-studies/decisions/release-approval/) and [fixed database refreshes for QA and IT](https://narendranathe.github.io/#provisioning).

## Two examples you can run

| Question | Check the result | Inspect the code |
| --- | --- | --- |
| Can two $1,000 reports disagree? | [Move a credit to the wrong account](https://narendranathe.github.io/#reconciliation) | [SQL comparison](examples/settlement.sql) · [Replay and reversal cases](examples/evaluate.py) |
| Can a valid query count one paycheck twice? | [Change the number of deductions](https://narendranathe.github.io/#modeling) | [Worked example](examples/payroll-grain.sql) · [Compare three SQL answers](examples/evaluate.py) |

Run [both experiments](examples/) with Python 3.8+ and no additional packages. The inputs are invented. Nine payment scenarios cover missing, conflicting and repeated events. Six payroll examples test each SQL query against an expected answer.

```sh
python3 examples/evaluate.py
```

## Try three more failure cases

Run these standard-library examples from the repository root. All inputs are synthetic. Each script checks its expected outcome.

~~~sh
python3 -B proof/paycheck-grain/demo.py
python3 -B proof/which-reviews-count/demo.py
python3 -B proof/failed-reload/demo.py
~~~

The deduction swap preserves totals but fails the per-check comparison. The membership fixture repairs one omission and one extra record without resolving the disputed IDs. A staged reload keeps the previous view after an interrupted write. [Read the cases](https://narendranathe.github.io/case-studies/).

## Working on this site

The site uses static HTML, CSS and JavaScript. The homepage contains the career narrative and the modeling example. Separate project pages explain design decisions and link to source files. No build is required to serve the repository root.

```sh
python3 scripts/test-portfolio.py --self-test
python3 scripts/build-claims-register.py --check
python3 -m http.server 8080
```

The test suite checks links, accessibility markup, image and preview assets, resume metadata and the evidence register. Changes to tracked claims go in `scripts/build-claims-register.py`. Run that script without `--check` to regenerate the CSV.

## Regenerating Favicons + Social Card

Two scripts, because the two jobs are not the same job.

**Favicons / home-screen icons** - [`scripts/snap-favicon.py`](scripts/snap-favicon.py).
A deliberate split: monogram "N" white-on-green for the browser tab (16/32/48 px),
where a photo is unreadable, and the headshot for the iOS home screen
(`apple-touch-icon.png`) and Android adaptive icon (`favicon-512-maskable.png`).
The green is `--accent` (`#176447`), the color the stylesheets actually resolve
to; it was `#E8743C` long after anything else on the page stopped being orange,
and white on that orange measured 3.0:1, versus 7.1:1 on the green.

The photo icons are matted off the studio backdrop (shared with the share
card, see `scripts/portrait_matte.py`) and composited onto the brand ground, so
they read as icons rather than as a photo tile. The crop frames the head off
the crown the matte measured, not off the Haar box, which bounds the face brow
to chin and leaves the hair cut flat. Tab marks are rasterised at their target
size rather than supersampled and reduced, which at 16px is the difference
between a letterform and a grey smudge.

```bash
pip install -r scripts/requirements.txt
# optional: drop a newer photo at scripts/_in/headshot-2026.<ext>
python scripts/snap-favicon.py
```

**Share card**. The editable [SVG](scripts/social-card.svg) shows document tokens used by the retrieval benchmark. With Space Grotesk, DM Sans, DM Mono, Node, Inkscape and ImageMagick 7 installed, run `python scripts/snap-og-card.py`. Check the chart and labels against `node lab/checks.mjs` when the benchmark changes. The script regenerates the JPEG and refreshes the versioned URLs.

**Hero portrait** - [`scripts/snap-hero-variants.py`](scripts/snap-hero-variants.py).
Writes `headshot-hero.{jpg,webp,avif}` at the master's native width and
`headshot-hero-800.*` for phones. The `<picture>` offers AVIF, then WebP, then
JPEG; the mobile JPEG is tuned lower than the desktop one because it is only
the fallback for a browser that supports neither of the first two. Never
upscales - the hero renders at 368 CSS px at its largest, so the master's own
width already covers a 3x display.

### The headshot

One master, `static/originals/headshot-2026.<ext>`, committed in whatever
format it arrived in and byte-identical to the source unless it exceeds the
long-edge budget. The avatar and portrait scripts prefer `scripts/_in/` and fall back to
that committed copy, so a clean checkout regenerates every asset with nothing
fetched from anywhere. `scripts/_in/` and `scripts/_fonts/` are gitignored.

**Frame crops in an asset, not in CSS.** The hero, the icons and the circular
contact avatar all need the photo framed differently. Each gets its own
pre-framed file. The alternative - one asset reused everywhere with
`transform: scale()` and a `transform-origin` in face coordinates - was what
the site did, and those coordinates were measured off one particular photo.
When the photo changed they framed the wrong part of a different picture, and
the hero and the avatar both cut the subject's head off.

The matte separates subject from backdrop **on hue, not brightness**: the
current master is a warm jacket against a cool blue-grey wall, which the two
opponent-colour axes pull apart cleanly. A backdrop that differs only in
brightness will not work - a white wall behind a white shirt is the case that
defeated three separate attempts before the photo was replaced.

After either script: the `?v=` cache-bust query strings in `index.html` and
`content/posts/` are the files' own content hashes, so regenerating an asset
means recomputing them. LinkedIn and Slack cache the card by URL and will
otherwise keep serving the old one.

## Stable Resume URL - drop-in for any portfolio

> **Status: v0.1.0-experimental.** The well-known path `/.well-known/resume.json` is not yet IANA-registered ([RFC 8615 §3.1](https://datatracker.ietf.org/doc/html/rfc8615#section-3.1)); for hardened use, vendor-prefix it.

Every developer with a portfolio hits the same pain: recruiter clicks a 6-month-old resume URL → 404 (file renamed); LinkedIn / cold-outreach links rot every update; CDNs cache aggressively so content changes don't propagate. This repo ships a small protocol that fixes all three.

**The contract:**

| Path | Purpose |
|------|---------|
| `/static/resume.pdf` | Canonical PDF. Filename never changes; inbound links never break. PDF metadata (`/Producer`, `/CreationDate`, `/ID`) is sanitized at publish time to avoid toolchain fingerprinting. |
| `/.well-known/resume.json` | Discovery sidecar ([RFC 8615](https://datatracker.ietf.org/doc/html/rfc8615)). Tools probe `<host>/.well-known/resume.json` and read version + page count + last-updated date without parsing PDF bytes. |
| `/static/resume.schema.json` | JSON Schema (draft 2020-12) so adopters can validate their sidecars. |
| `<a href="/static/resume.pdf?v=<hash>">` | Cache-bust uses content-derived `version_hash`. Stable URL, immediate invalidation on content change. |

**Regenerate:**

```bash
# 1. Drop your latest resume at scripts/_in/resume.pdf (gitignored)
# 2. Run - script auto-strips PDF metadata, writes sidecar+schema, and
#    rewrites every /static/resume.pdf?v=<hash> in index.html in place.
python scripts/snap-resume.py
# 3. Commit and push.
```

Run the resume metadata checks with the Python standard library.

```bash
python scripts/snap-resume.py --self-test
```

A GitHub Action ([`.github/workflows/resume-self-test.yml`](.github/workflows/resume-self-test.yml)) runs the self-test, validates the sidecar against the schema, and warns if the cache-bust hash in `index.html` drifts from the sidecar.

**CDN cache-bust compatibility:**

| Host | Query-string `?v=` cache-bust works out of the box? |
|------|------|
| GitHub Pages, Vercel | Yes |
| Cloudflare Pages, Netlify | No - query strings stripped from cache key by default; configure cache-level standard or hash the path instead |
| S3 + CloudFront | No - distribution must forward query strings |

For CDNs that strip query strings, hash-suffix the filename (`/static/resume.<hash>.pdf`) and 302 from the canonical URL.

**Privacy notes:**

- The sidecar's `last_updated` field is intentionally **date-only** (not full ISO 8601 timestamp). Full timestamps broadcast job-search activity to anyone (including a current employer) probing `/.well-known/resume.json`.
- Source PDFs in `scripts/_in/` are gitignored by default; only the sanitized canonical copy ships.

## Deployment

This site is deployed through GitHub Pages from the `main` branch.

## Contact

- Email: `edara.narendranath@gmail.com`
- LinkedIn: `https://www.linkedin.com/in/narendranathe/`
- GitHub: `https://github.com/narendranathe`


## Private review deployment

The public GitHub Pages source remains the repository root. To stage web assets for the owner-private Sites review, run `python3 scripts/stage-site.py`. The `.openai/hosting.json` manifest points to `dist/`; generated output is excluded from Git. This staging step does not publish a GitHub Pages change.
