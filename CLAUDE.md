# Maintaining Narendranath Edara’s portfolio

## The portfolio shows who owned the work

Use Narendranath Edara in the homepage heading, web app label and social preview. Give a visitor his role, the problems teammates trust him with and his part in architecture, prioritization, delivery and production support. Anchor this in his own words and examples. A model, industry or incident belongs on its project page. An existing personal interest can make the person easier to remember. Keep the Resume and contact links easy to reach.

The profile README should help a developer find independent projects. Identify the author, describe what each repository contains and point directly to source and tests. The website README is a setup and maintenance guide. The portfolio and these two READMEs have different readers. The profile must never imply Naren trained a model that he actually integrated.

Write in the first person. Use short sentences, plain words and headings that state a fact or result. Avoid questions, slogans and sales language. Show the decision, the tradeoff and the outcome. Explain technical details through examples that a colleague outside the team could follow.

Use Data Engineer at ExponentHR in Dallas from July 2024 to present across the site, Resume and PDF preview. Show responsibility through concrete decisions. Keep the nightly compute incident separate from the recovery for eight clients. Naren identified the compute problem and built the checks. IT configured the retries. Keep ongoing work and projections clearly labeled.

For applied projects, provide a live action and the runnable GitHub directory. Link to a pinned output, a passing workflow and a short lab example. Show which measurements come from a larger replay and which come from the teaching example. Link back from each project README.

Distinguish paid work, personal projects and open source. Label invented inputs “sample data” and open pull requests “in review”. Include a tool on the Resume only when used at work or in a working public project. Record approved facts and measurement scope in `scripts/build-claims-register.py` and regenerate the public register. Test both the useful result and the failure case. Update the public PDF, HTML Resume, metadata and social preview together when the headline changes.

## Architecture

The Editorial home page uses editorial.css and editorial.js. Keep its opening static with four results linked to evidence, a local portrait and direct contact links. The sample exercises live in replays.html and use field.css, field.js and the motion files. Preserve old fragment links when moving a demonstration. Use the supplied one-page Resume PDF as the source. Copy it into the ignored scripts/_in/resume.pdf and run python3 scripts/snap-resume.py to strip metadata and update the site previews. Keep the TeX source outside the repository. Match resume/index.html to the PDF. Keep the headline, warehouse scope and a measured result in the first viewport. Preserve existing deep links and test the browser Back button. Every subpage shares the header and serif headings in reader-nav.css. Use the home page colors and state a fact in each heading. A bare visit to previous.html opens the home page. Its demos still open by fragment. The previous edition uses lifecycle.mjs and loads the settlement experiment from trace/. Keep the saved model runs, the browser entry point and the recorded-screen component in sync. The gallery uses portfolio.css and portfolio.mjs. The interactive payment comparison lives in the Settlement Control project. Five experiments run in the browser. The two financial tools share a public read-only API. For each, show an input change, the mechanism, a failure mode and the engineering decision. Keep the training code, weights, Rust source, WebAssembly and replay fixtures reproducible. Link industry examples to original write-ups and distinguish them from this lab’s measurements. Static recordings and local fonts live under static/demos and static/type. Existing project articles and SQL exercises remain addressable.

## Checks and deployment

Run the following from the repository root. Preview the staged site with `python3 -m http.server 8080 --bind 127.0.0.1 --directory dist`. Check the mobile layout, keyboard input, modal close, captions and demo links.

```sh
node --test trace/*.test.mjs
node trace/eval.mjs
node lab/checks.mjs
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
