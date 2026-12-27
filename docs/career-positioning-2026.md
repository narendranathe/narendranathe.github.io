# Naren’s portfolio

December 22, 2026

## What the first screen must answer

Who is Naren? What do his colleagues bring him into the room to help decide? Can a visitor see his part from architecture discussions and prioritization through release planning, scheduling and follow-up? Use his actual responsibilities and explain a consequence for a colleague or customer. Make his interests and the path from Hyderabad to Texas visible.

Keep production examples and independent software separate. AI work belongs alongside the people who use it. Show how the schema tool helps a developer check a join. Keep the detailed [settlement experiment](../trace/), its [tests](../trace/EVAL.md), the original prompts and token counts accessible from the project. Use the model name only where it explains an implementation choice.

Before publishing, read just the introduction. Can someone introduce Naren accurately without describing a project? Then start from the GitHub profile. Can a developer find a named repository and its test file in one click? Automated checks can verify navigation and code, while the author decides whether the voice feels like him.

### Reading paths
- Open with Naren’s name, location, warehouse ownership and contact details. Lead with 15 production releases including hotfixes, the eight-client recovery and his AI tools. The work history gives his title at ExponentHR. Keep SQL timings in the test-server case study and cloud savings with Missouri S&T.
- An engineering manager can follow the metric to [incremental loads](https://narendranathe.github.io/#refresh), inspect [release planning](https://narendranathe.github.io/#rollout) or see [which other clients were affected](https://narendranathe.github.io/#priorities). The two experiments below those results show the failure cases and link to runnable code.
- Test at phone and laptop widths and count how many viewports it takes to reach the end. Keep diagrams, the full timeline and individual model runs accessible via their own links.

### Design references

- [JPMorganChase, agentic data quality](https://jpmc.fa.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1002/job/210780856/) described agents on data platforms, MCP and release controls. Show tools and an actual permission boundary.
- [JPMorganChase, Python and AI](https://jpmc.fa.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1001/job/210817215) called for retrieval, cost and latency observation, regression sets and safe failures. Show failed runs as well as the final outcome.
- [Cohere, agentic analytics](https://jobs.ashbyhq.com/cohere/39cab400-c976-41d9-9002-880ac6985b64) emphasized provenance and the option to decline. Show the stale-data case and the IDs that support a result.

These are references for project design. Openings may change.

Start each article with the issue a reader would have faced. Describe how it showed up, what Naren checked, what he changed with others and what he still doesn’t know. Use plain language before a technical term. Keep the source of each result clear, especially where the data is simulated. Never turn a test result into a customer story. Keep the résumé download, contact details and profiles available on a phone as well as a desktop.

| Engineering question | First example | What to inspect |
| --- | --- | --- |
| Which facts were available at the cutoff? | [Filing Lens](/case-studies/#filings) | Concept, unit, filing date, citation and abstention |
| Who was paid incorrectly? | [Settlement Control](/case-studies/#settlement) | Matched totals, merchant exceptions, duplicate IDs and escalation |
| What work can an inference service reuse? | [KV cache](/lab/#kv) | Edit a prefix and verify output equality alongside the memory cost |
| Does memory improve a forecast? | [Feed lag](/lab/#lstm) | Compare the recurrent model to a linear baseline and a state reset |
| Would a rewrite change behavior? | [Rust port](/lab/#rust) | Release decisions and intermediate checks on identical inputs |
| Can an assistant use a business metric correctly? | [Data quality agent](/lab/#agent) | Which tool runs, what one row means and when the answer is withheld |
| How much context does a request need? | [Token budget](/lab/#context) | Required sources at 90 and 60 tokens, alongside the amount of text retrieved |
| Can the data platform recover? | [Production results](/impact/) | Incremental refreshes, validation, release ownership and the maintenance recovery timeline |
| How did we evaluate language models? | [Published research](https://doi.org/10.1080/10495142.2025.2525123) | Model scores compared with visitor ratings |

## How to choose the next example

Start with actual responsibilities in current data and AI engineering openings. For each one, identify the user, decision, input and failure mode. Favor an experiment that another engineer can rerun and challenge. The next useful extension is a held-out evaluation comparing the cost and latency of correct responses with the rate of unsafe answers and unnecessary refusals. Publish results after that test has run.

## Scope of the work

Use Data Engineer at ExponentHR, August 2024 to present. Release owner describes the responsibility. State that the SQL comparison was measured on a test server and preserve the identical-result check. Separate the eight-client recovery from the 15-database reload. Use observed results instead of dollar or labor estimates. The proposed schedule table size was a projection. The view was approved and merged for release as of December 22.

Employer work covers MCP integration, schema context for developers, data reliability, Microsoft Fabric and release ownership. Databricks AI/BI Genie semantic modeling is ongoing. The [independent lab](../lab/README.md) uses synthetic examples. Keep the row-level SQL exercises available where a specific domain example clarifies the problem.

Carry the same scope through the headline, GitHub profile, résumé and recordings. Preserve actual titles. Report the denominator, baseline, intervention and observed result with each number. Keep assumptions, API bills and estimates of staff time separate from measured outcomes.

## Employer problems that informed the design

- [BlackRock Aladdin](https://careers.blackrock.com/job/new-york/data-product-solutions-lead-aladdin-data-aso/45831/103530090704) connects semantic definitions to governed AI workflows. Show the actual metric ontology and the agent tool boundary.
- [Jane Street](https://www.janestreet.com/join-jane-street/position/6558007002/) emphasizes reliable research inputs. Demonstrate historical filing visibility and late-feed detection.
- [Stripe](https://stripe.com/careers/listing/integration-reliability-engineer-technical-operations/8282171) describes payment reconciliation and issue diagnosis. Show an exception, the source event and the owner of the next step.

These examples inform independent projects. They imply no employer relationship or endorsement.
