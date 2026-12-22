# Maintaining Narendranath Edara’s portfolio

## What visitors should see

Use Narendranath Edara for the full name and Naren alone for the greeting. Open with his current data engineering work. Keep the timeline in reverse chronological order from ExponentHR through Missouri S&T, C2FO and Udaan to Zomato. Follow with production responsibilities, technical skills linked to implementations, independent projects, research and writing. Make contact details, social profiles and a résumé download easy to reach throughout. Keep personal job-search automation out of featured work. Offer a working example, a short captioned MP4 and a source link for each featured project. Start a project with the problem the reader can recognize. Explain how Naren investigated it and what changed. See [positioning](docs/career-positioning-2026.md) and [lab methods](lab/README.md).

For applied projects, provide a live action and the runnable GitHub directory. Link to a pinned output, a passing workflow and a short lab example. Show which measurements come from a larger replay and which come from the teaching example. Link back from each project README.

Keep workplace results, independent experiments and ongoing work distinct. For a new claim, record its source and measurement scope in the claims register. A document token count measures the retrieved text only. Test both the useful result and the failure case. Update the public PDF, HTML résumé, metadata and social preview together when the headline changes.

## Architecture

The homepage is index.html with portfolio.css and portfolio.mjs. The introduction is personal. The interactive payment comparison lives in the Settlement Control project. Five experiments run in the browser. The two financial tools share a public read-only API. For each, show an input change, the mechanism, a failure mode and the engineering decision. Keep the training code, weights, Rust source, WebAssembly and replay fixtures reproducible. Link industry examples to original write-ups and distinguish them from this lab’s measurements. Static recordings and local fonts live under static/demos and static/type. Existing project articles and SQL exercises remain addressable.

## Checks and deployment

Serve the root with `python3 -m http.server 8080`. Check the mobile layout, keyboard input, modal close, captions and demo links. Run the following from the repository root.

```sh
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
