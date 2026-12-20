# Data engineering for AI agents

December 20, 2026

Lead with an engineering question and a working example. A visitor should be able to change the inputs, see what fails and find the code that explains the result.

| Engineering question | First example | What to inspect |
| --- | --- | --- |
| What work can an inference service reuse? | [KV cache](/lab/#kv) | Edit a prefix and verify output equality alongside the memory cost |
| Does memory improve a forecast? | [Feed lag](/lab/#lstm) | Compare the recurrent model to a linear baseline and a state reset |
| Would a rewrite change behavior? | [Rust port](/lab/#rust) | Release decisions and intermediate checks on identical inputs |
| Can an assistant use a business metric correctly? | [Data quality agent](/lab/#agent) | Which tool runs, what one row means and when the answer is withheld |
| How much context does a request need? | [Token budget](/lab/#context) | Required sources at 90 and 60 tokens, alongside the amount of text retrieved |
| Can multiple agents safely share work? | [MCP workers](/lab/#claims) | One owner, rejected duplicates and a separate approval requirement |
| Can the data platform recover? | [Production results](/impact/) | Incremental refreshes, validation, release ownership and the maintenance recovery timeline |
| How did we evaluate language models? | [Published research](https://doi.org/10.1080/10495142.2025.2525123) | Model scores compared with visitor ratings |

## How to choose the next example

Start with actual responsibilities in current data and AI engineering openings. For each one, identify the user, decision, input and failure mode. Favor an experiment that another engineer can rerun and challenge. The next useful extension is a held-out evaluation comparing the cost and latency of correct responses with the rate of unsafe answers and unnecessary refusals. Publish results after that test has run.

## Scope of the work

Employer work covers MCP integration, schema context for developers, data reliability, Microsoft Fabric and release ownership. Databricks AI/BI Genie semantic modeling is ongoing. The [independent lab](../lab/README.md) uses synthetic examples. Keep the row-level SQL exercises available where a specific domain example clarifies the problem.

Carry the same scope through the headline, GitHub profile, résumé and recordings. Preserve actual titles. Report the denominator, baseline, intervention and observed result with each number. Keep assumptions, API bills and estimates of staff time separate from measured outcomes.
