# Maintaining Narendranath Edara’s portfolio

## The portfolio shows who owned the work

Use Narendranath Edara in the homepage heading, web app label and social preview. Give a visitor his role, the problems teammates trust him with and his part in architecture, prioritization, delivery and production support. Anchor this in his own words and examples. A model, industry or incident belongs on its project page. An existing personal interest can make the person easier to remember. Keep the Resume and contact links easy to reach.

The profile README should help a developer find independent projects. Identify the author, describe what each repository contains and point directly to source and tests. The website README is a setup and maintenance guide. The portfolio and these two READMEs have different readers. The profile must never imply Naren trained a model that he actually integrated.

Write in the first person, the way Naren talks. Start from his own words and edit lightly. Mix sentence lengths and join related facts with “and”, “but” or “because”. Use plain words. A heading can be a plain label such as “Paid leave rates” or state a result. Cut a last line that only sums up, staged contrasts and rows of three short sentences. Never invent a feeling, detail or number to sound natural. Avoid questions, slogans and sales language. Show the decision, the tradeoff and the outcome. Explain technical details through examples that a colleague outside the team could follow.

Use Data Engineer at ExponentHR in Dallas from July 2024 to present across the site, Resume and PDF preview. Show responsibility through concrete decisions. Keep the nightly compute incident separate from the recovery for eight clients. Naren identified the compute problem and built the checks. IT configured the retries. Keep ongoing work and projections clearly labeled.

For applied projects, provide a live action and the runnable GitHub directory. Link to a pinned output, a passing workflow and a short lab example. Show which measurements come from a larger replay and which come from the teaching example. Link back from each project README.

Distinguish paid work, personal projects and open source. Label invented inputs “sample data” and open pull requests “in review”. Include a tool on the Resume only when used at work or in a working public project. Record approved facts and measurement scope in `scripts/build-claims-register.py` and regenerate the public register. Test both the useful result and the failure case. Update the public PDF, HTML Resume, metadata and social preview together when the headline changes.

## Architecture

Every story has one page. Link to it from anywhere else and don’t tell it twice. Checks protect numbers, credit and meaning, so wording can change without editing them.

| Page | What it holds | Files |
| --- | --- | --- |
| `/` | Who Naren is, four results, four production stories, projects, experience | `editorial.css`, `editorial.js` |
| `/impact/` | All ExponentHR work, with credit for each part and a table of where each number comes from | `stories.css`, `impact/history.mjs` |
| `/case-studies/` | Four projects. The payment audit and Filing Lens run on their own pages | `stories.css`, `case-studies/guide.css`, `case-studies/guide.mjs` |
| `/replays.html` | Batch rerun, refunds, budget ledger and a SQL join | `field.css`, `field.js`, `motion.css`, `motion.js`, `run-data.js` |
| `/trace/` | The read-only payment agent | `trace/` |
| `/lab/` | Six experiments, including the missing score check | `lab/` |
| `/writing/`, `/now/`, `/resume/` | Notes, current work and the Resume as text | `reading.css` |

Subpages share the header in `reader-nav.css` and the home page colors. Keep the home page opening static, with four results linked to evidence, a local portrait and direct contact links. Keep the headline, warehouse scope and a measured result in the first viewport.

`scripts/stage-site.py` lists every public file. Its `FORWARDS` table sends each retired address to the page that replaced it, and `OLD_HOME` does the same for bookmarks to earlier home pages. Add a line there when a page or anchor moves. Test the browser Back button.

The engines and data in `case-studies/payments` and `case-studies/filing-lens` are copies from the project repositories. `scripts/check-tools.mjs` tests their answers and `scripts/verify-evidence.mjs` compares them with the pinned source. Keep the saved model runs, the browser entry point and the recorded-screen component in `trace/` in sync. Keep the training code, weights, Rust source, WebAssembly and saved results reproducible. For each experiment, show an input change, the mechanism, a failure and the engineering decision. Link industry examples to original write-ups and keep them apart from this site’s measurements.

Use the supplied one-page Resume PDF as the source. Copy it into the ignored `scripts/_in/resume.pdf` and run `python3 scripts/snap-resume.py` to strip metadata and update the previews. Keep the TeX source outside the repository. Match `resume/index.html` to the PDF.

After editing CSS, JavaScript or an image, run `python3 scripts/version-assets.py`. Recordings live in `static/demos` and fonts in `static/type`. Existing project articles and SQL exercises remain addressable.

## Checks and deployment

Run the following from the repository root. Preview the staged site with `python3 -m http.server 8080 --bind 127.0.0.1 --directory dist`. Check the mobile layout, keyboard input, modal close, captions and demo links.

```sh
node --test trace/*.test.mjs
node trace/eval.mjs
node lab/checks.mjs
node --test scripts/check-guides.mjs scripts/check-tools.mjs
python3 scripts/version-assets.py --check
python3 scripts/test-portfolio.py --self-test
python3 scripts/verify-links.py
python3 scripts/build-claims-register.py --check
python3 scripts/snap-resume.py --self-test
python3 scripts/stage-site.py
python3 scripts/verify-links.py --staged
```

GitHub Pages uploads only `dist/` after the staged links pass. Keep that directory out of Git. Each listed public directory is copied recursively. Review additions before committing. Work on a new branch and wait for owner approval before publishing, merging or changing public issues or history.

### Handling any future data imports - important

If ever given a raw export of internal work items, tickets, or similar from Azure DevOps or any other system, **never write the raw content, or anything close to it, into this repository or any other public location.** Such exports typically contain colleagues' private correspondence, third-party personal data, and internal infrastructure detail that has no place in a public document, regardless of phrasing. This repo is public (it's how the GitHub Pages site is served); there is no private corner of it. Extract only the sanitized, generic facts needed and discard the rest.

**Never name any colleague, client employee, or third party by name in this repository, under any circumstance, regardless of context.** Use generic terms only ("a teammate," "a colleague," "the product team").

**Never write Azure DevOps ticket numbers, client account/tenant numbers, or internal tool/table/schema/environment names into any public document in this repository.** State only the technical mechanism, the defect class, and quantified time/cost impact for clients, generically. Internal proper-noun tool names (e.g. an internal validation-tool name or an internal database-provisioning-tool name) should always be described by what they do, not by their internal name. Aggregate counts (e.g. "53 work items," "16 client tenants," "10 release cycles") are fine to state - only the individual identifiers are the problem.

Keep private notes, drafts and research outside the repository. Never describe an unresolved employer defect or include employer code or data in public examples. Give each contributor credit for their part. When the owner diagnosed a problem and a teammate made the repair, state that division of work. Claim personal implementation only when verified.

Do not infer incident root causes from a ticket title. Confirm the mechanism before publishing.
