# Maintaining Narendranath Edara’s portfolio

## What visitors should see

Start the website with Naren. Give a visitor his role, the problems teammates trust him with and his part in architecture, prioritization, delivery and production support. Anchor this in his own words and examples. A model, industry or incident belongs on its project page. An existing personal interest can make the person easier to remember. Keep the résumé and contact links easy to reach.

The profile README should help a developer navigate independent repositories. Identify the author, describe what each repository contains and point directly to source and tests. The website README is a setup and maintenance guide. The portfolio and these two READMEs have different readers. The profile must never imply Naren trained a model that he actually integrated.

Use Narendranath Edara for the full name and Naren in conversation. Write as the engineer who made the decision. Give one concrete reason for the tradeoff. Show real work on semantic models, MCP, code review, reliability and ownership. Keep payroll examples in deeper case studies. Use Data Engineer for ExponentHR, starting August 2024, in the timeline, structured data, résumé and PDF preview. Show the scope of release ownership through concrete decisions. Keep the camera-shop exercises optional, keep personal job-search automation off the showcase and preserve [career guidance](docs/career-positioning-2026.md).

For applied projects, provide a live action and the runnable GitHub directory. Link to a pinned output, a passing workflow and a short lab example. Show which measurements come from a larger replay and which come from the teaching example. Link back from each project README.

Keep workplace results, independent experiments and ongoing work distinct. For a new claim, record its source and measurement scope in the claims register. A document token count measures the retrieved text only. Test both the useful result and the failure case. Update the public PDF, HTML résumé, metadata and social preview together when the headline changes.

## Architecture

The home page uses personal.css and lifecycle.mjs. Keep the headline, warehouse scope and a measured result in the first viewport. The overview links to detail views via URL fragments. Preserve existing deep links and test the browser Back button. The settlement experiment lives in trace/ with trace/ui.mjs and trace/site.css loaded by index.html. Keep the saved model runs, the browser entry point and the recorded-screen component in sync. The gallery uses portfolio.css and portfolio.mjs. The interactive payment comparison lives in the Settlement Control project. Five experiments run in the browser. The two financial tools share a public read-only API. For each, show an input change, the mechanism, a failure mode and the engineering decision. Keep the training code, weights, Rust source, WebAssembly and replay fixtures reproducible. Link industry examples to original write-ups and distinguish them from this lab’s measurements. Static recordings and local fonts live under static/demos and static/type. Existing project articles and SQL exercises remain addressable.

## Checks and deployment

Serve the root with `python3 -m http.server 8080`. Check the mobile layout, keyboard input, modal close, captions and demo links. Run the following from the repository root.

```sh
node --test trace/*.test.mjs
node trace/eval.mjs
node lab/checks.mjs
python3 scripts/test-portfolio.py --self-test
python3 scripts/verify-links.py
python3 scripts/build-claims-register.py --check
python3 scripts/snap-resume.py --self-test
```

GitHub Pages deploys the repository root from main. The owner-only review site uses `python3 scripts/stage-site.py`. Keep its generated dist folder out of Git.

### Handling any future data imports - important

If ever given a raw export of internal work items, tickets, or similar from Azure DevOps or any other system, **never write the raw content, or anything close to it, into this repository or any other public location.** Such exports typically contain colleagues' private correspondence, third-party personal data, and internal infrastructure detail that has no place in a public document, regardless of phrasing. This repo is public (it's how the GitHub Pages site is served); there is no private corner of it. Extract only the sanitized, generic facts needed and discard the rest.

**Never name any colleague, client employee, or third party by name in this repository, under any circumstance, regardless of context.** Use generic terms only ("a teammate," "a colleague," "the product team").

**Never write Azure DevOps ticket numbers, client account/tenant numbers, or internal tool/table/schema/environment names into any public document in this repository.** State only the technical mechanism, the defect class, and quantified time/cost impact for clients, generically. Internal proper-noun tool names (e.g. an internal validation-tool name or an internal database-provisioning-tool name) should always be described by what they do, not by their internal name. Aggregate counts (e.g. "53 work items," "16 client tenants," "10 release cycles") are fine to state - only the individual identifiers are the problem.

A recurring pattern in this record: on several tickets, the owner diagnosed the defect and created the tracking ticket, while a teammate implemented and validated the fix. Attribution language should reflect this - "diagnosed and specified the fix" rather than "personally implemented" - unless a story in `docs/exponenthr-work-item-stories.md` is explicitly marked fully verified. Real tenure is confirmed from **Jul 2024**, not Jan 2025.

Do not infer incident root causes from a ticket title. Confirm the mechanism before publishing.
