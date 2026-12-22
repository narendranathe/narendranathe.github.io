# Narendranath Edara · AI agents and data platforms

I build agents for financial data. I gave Qwen a synthetic batch that balanced to the cent and still left a shop $140 short. It stopped before checking the shop. I changed the task and tool descriptions, kept the verdict in a separate verifier, and tested what I could leave out of the prompt.

**[Run the settlement agent](https://narendranathe.github.io/#investigate)** · [24-second demo](https://narendranathe.github.io/static/demos/trace.mp4) · [Model replay](https://narendranathe.github.io/static/demos/planner.mp4) · [Architecture and reproduction](trace/)

[![Interactive settlement agent showing the $140 exception](static/demos/trace.jpg)](https://narendranathe.github.io/#trace)

- [Qwen2.5 7B](trace/qwen.json) made four constrained tool choices. Compact history used 456 input tokens instead of 595 on this batch. I also [reversed the choices](trace/reverse.json).
- [15 labeled cases](trace/EVAL.md) check the browser agent. Totals alone missed six of seven unsafe cases. The read-only workflow cleared none.
- [Filing Lens](https://github.com/narendranathe/portfolio-risk-analytics/tree/main/projects/filing-lens) gives an agent SEC facts as of a chosen date through MCP. [Try the live application](https://financial-data-lab.narendranath9.chatgpt.site/).
- I wrote [repo-context-hooks](https://github.com/narendranathe/repo-context-hooks) for coding assistants and [used five Claude reviewers](https://narendranathe.github.io/content/posts/repo-context-hooks-supply-chain.html) to inspect a release.

At work I build the data behind reporting and AI assistants and coordinate releases across seven repositories. [Production work](https://narendranathe.github.io/#systems) · [Project directory](PROJECTS.md) · [Research](https://narendranathe.github.io/#research)

## More experiments

**[Try the three challenges](https://narendranathe.github.io/#try)** · [Watch the sales check · 23 seconds](https://narendranathe.github.io/static/demos/agent.mp4) · [Browse the projects](PROJECTS.md)

The camera shop is fictional. Each challenge runs in the browser with the same JavaScript I test in CI. The assistant uses a local classifier and fixed read-only tools. No API key, hosted model or client data is involved.

| Try it | Follow the decision | Inspect the implementation |
| --- | --- | --- |
| [Check a sales report](https://narendranathe.github.io/#audit) | Four orders, five items. Count order IDs to catch the extra $320. | [Tool routing](lab/agent.mjs) |
| [Replay a correction](https://narendranathe.github.io/#retry) | One order changes. Identical retries write nothing to the ledger. A conflicting amount blocks the entire batch. | [Versioned merge](lab/release.mjs) · [Failure tests](lab/release.test.mjs) |
| [Trim the prompt](https://narendranathe.github.io/#budget) | Find the smallest document budget that keeps all required passages across eight questions. | [BM25 retrieval](lab/engine.mjs) · [Labeled queries](lab/questions.json) |

[Architecture and limits](lab/design.md) · [Four design walkthroughs](https://narendranathe.github.io/case-studies/) · [Cost assumptions](case-studies/guide.mjs) · [Regression tests](scripts/check-guides.mjs)

[About me](https://narendranathe.github.io/) · [Résumé (PDF)](https://narendranathe.github.io/static/resume.pdf) · [Four case studies (PDF)](https://narendranathe.github.io/static/cases.pdf) · [Email](mailto:edara.narendranath@gmail.com) · [LinkedIn](https://www.linkedin.com/in/narendranathe/) · [GitHub](https://github.com/narendranathe) · [Substack](https://narendranathe.substack.com/)

[My timeline](https://narendranathe.github.io/#about) starts at ExponentHR and goes back through Missouri S&T, C2FO and Udaan to Zomato, where a weekly pricing report first got me interested in whether numbers reached people in time to act.

## Data platforms and applied AI

I’m a Data Engineer I and the reporting release owner at ExponentHR. A tester once found a client that had missed a fix. I checked the maintenance batches and found 15 affected databases. IT and I brought them back on schedule in a day. [Read the recovery timeline](https://narendranathe.github.io/case-studies/postmortems/failed-reload/).

[Try the reporting example](https://narendranathe.github.io/impact/#rename). Two payments add up to $300. A join that ignores the year doubles the total. The example uses fictional records. I explain how I checked the real model on a test server and brought query time from 66 seconds to 1.4 seconds without changing any result. [Read the SQL](impact/history.sql), [see the browser code](impact/history.mjs) or compare their results with `python3 scripts/test_history_sql.py -v`.

My work with AI assistants covers an MCP integration for onboarding, schema context for Claude Code and ongoing semantic modeling in Databricks AI/BI Genie. [Try the independent agent demo](https://narendranathe.github.io/lab/#agent) to see how counting rows at the wrong level changes a sales figure.

## Independent finance projects

[Fraud Score Coverage](https://narendranathe.github.io/#data-platforms) catches a missing score in 50 simulated receipts. Try the late score and Redis outage, then inspect the [PostgreSQL schema and Snowflake SQL view](https://github.com/narendranathe/fraud-detection-ml-platform/tree/main/projects/score-coverage). [The integration run](https://github.com/narendranathe/fraud-detection-ml-platform/actions/runs/50949722247) used PostgreSQL 16 and Redis 7 and checked the view in DuckDB.

The examples below use public filings and simulated events. I’ve included the original inputs and checks so you can follow each result back to the code.

| GitHub project | What the run showed | Evidence |
| --- | --- | --- |
| [Filing Lens](https://github.com/narendranathe/portfolio-risk-analytics/tree/main/projects/filing-lens) | A stock split explains why two filings give different earnings for the same year. | [Live](https://financial-data-lab.narendranath9.chatgpt.site/) · [CI](https://github.com/narendranathe/portfolio-risk-analytics/actions/runs/51125649071) |
| [Settlement Control](https://github.com/narendranathe/fraud-detection-ml-platform/tree/main/projects/settlement-control) | Detected a simulated $140 shortfall in a batch that balances. | [Live](https://financial-data-lab.narendranath9.chatgpt.site/?view=settlement) · [CI](https://github.com/narendranathe/fraud-detection-ml-platform/actions/runs/50834905598) |
| [Market feed monitor](https://github.com/narendranathe/portfolio-risk-analytics/tree/main/projects/feed-watch) | All four forecasts missed the six late updates in the test set. A separate watchdog flags delays and silence. | [Results](https://github.com/narendranathe/portfolio-risk-analytics/blob/fe06055d31656f7cbf4c16d73b40c2f5b5e741fd/projects/feed-watch/example.json) · [Test run](https://github.com/narendranathe/portfolio-risk-analytics/actions/runs/50662172384) · [Case study](https://narendranathe.github.io/case-studies/#lstm) |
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

The site uses static HTML, CSS and JavaScript. The homepage opens with the settlement agent in trace/ui.mjs. The optional camera shop challenges run in workshop.mjs. Separate project pages explain design decisions and link to source files. No build is required to serve the repository root.

```sh
node --test trace/*.test.mjs
node trace/eval.mjs
node lab/checks.mjs
node --test scripts/check-guides.mjs
python3 scripts/test-portfolio.py --self-test
python3 scripts/build-claims-register.py --check
python3 -m http.server 8080
```

The test suite checks links, accessibility markup, image and preview assets, resume metadata and the evidence register. Changes to tracked claims go in `scripts/build-claims-register.py`. Run that script without `--check` to regenerate the CSV.

## Maintaining the site

I keep the writing, examples and test cases in this repository so changes can be reviewed together.

- [Publishing a new portrait or share card](docs/site-assets.md)
- [Résumé downloads and versioning](docs/site-assets.md#updating-the-résumé)
- [Project design notes](docs/career-positioning-2026.md)

GitHub Pages serves the root of `main`. To build the private review copy, run `python3 scripts/stage-site.py`. Only the selected web assets go into `dist`.

[Email me](mailto:edara.narendranath@gmail.com) · [LinkedIn](https://www.linkedin.com/in/narendranathe/) · [Substack](https://narendranathe.substack.com/)
