# Project directory · Narendranath Edara

[Portfolio](https://narendranathe.github.io/#projects) · [Projects](https://narendranathe.github.io/case-studies/) · [Demos](https://narendranathe.github.io/replays.html) · [Experiments](https://narendranathe.github.io/lab/)

Each project keeps its code, data and tests together. The tables link to the implementation, the change and the test run.

## Lakehouse decisions

[Try both demos](https://narendranathe.github.io/replays.html) or [run the Python projects locally](https://github.com/narendranathe/lakehouse-decisions). The examples involve simulated orders and subscription charges.

- [Return eligibility](https://github.com/narendranathe/lakehouse-decisions/tree/main/refunds) checks events in order and tests concurrent refund attempts. It uses SQLite, Delta Lake and DuckDB.
- [Renewal budget](https://github.com/narendranathe/lakehouse-decisions/tree/main/renewals) reconciles a renewal notice and duplicate bank events, then rolls back an Apache Iceberg snapshot and replays the debit.
- [Independent tests](https://github.com/narendranathe/lakehouse-decisions/tree/main/validation) cover 24 event orders, 16 simultaneous connections and a 25-bill restart. [Local parity tests](https://github.com/narendranathe/lakehouse-decisions/tree/main/portability) compare five metrics across three snapshots.

## Repositories

| Repository | Implementation | Run or inspect |
| --- | --- | --- |
| [repo-context-hooks](https://github.com/narendranathe/repo-context-hooks) | Session handoff tools for coding assistants | [Python tests](https://github.com/narendranathe/repo-context-hooks/tree/main/tests) |
| [portfolio-risk-analytics](https://github.com/narendranathe/portfolio-risk-analytics) | Streaming market data and SEC filing retrieval | [MCP tools](https://github.com/narendranathe/portfolio-risk-analytics/blob/main/projects/filing-lens/ops/tools_server.py) |
| [fraud-detection-ml-platform](https://github.com/narendranathe/fraud-detection-ml-platform) | Coverage checks for scored transactions and simulated payments | [SQL and integration tests](https://github.com/narendranathe/fraud-detection-ml-platform/tree/main/projects/score-coverage) |
| [This site](README.md) | Runnable demonstrations with synthetic input | [Tool selection and verification](trace/) · [Agent tests](trace/EVAL.md) · [Browser test](scripts/record-settlement.cjs) |

## Three small experiments at the same shop

[Fix a join that counts an order twice](https://narendranathe.github.io/replays.html#join-example), [resend a batch](https://narendranathe.github.io/replays.html#stock) or [shorten a prompt](https://narendranathe.github.io/lab/#context). The [order ledger](lab/release.mjs) supplies the original orders for the join check and the replay exercise. The [retrieval test](lab/engine.mjs) uses separate labeled questions. [Run the tests](lab/release.test.mjs) with `node --test lab/release.test.mjs`.

## Four projects in detail

Each page covers the problem, the decision, the result and its limits, with a cost estimate you can edit.

| Project | Implementation and decisions | Try changing |
| --- | --- | --- |
| [A $140 payout error hidden by matching totals](https://narendranathe.github.io/case-studies/payments/) | [Join receipt coverage, scoring and settlement](https://github.com/narendranathe/fraud-detection-ml-platform/tree/main/projects/batch-review) | [Batch volume and CPU price](https://narendranathe.github.io/case-studies/payments/#estimate) |
| [Picking the filing that was public on a given date](https://narendranathe.github.io/case-studies/filing-lens/) | [Trace a fact through the ontology and cutoff](https://github.com/narendranathe/portfolio-risk-analytics/blob/main/projects/filing-lens/design.md) | [Requests and CPU time](https://narendranathe.github.io/case-studies/filing-lens/#estimate) |
| [Spotting a price feed that has stopped](https://narendranathe.github.io/case-studies/market-data/) | [Compare time windows and feed monitoring](https://github.com/narendranathe/portfolio-risk-analytics/blob/main/projects/feed-watch/design.md) | [Daily ticks and retention](https://narendranathe.github.io/case-studies/market-data/#estimate) |
| [A reporting assistant that has to show its sources](https://narendranathe.github.io/case-studies/agent/) | [Inspect the router and the independent retrieval test](lab/design.md) | [Questions and token price](https://narendranathe.github.io/case-studies/agent/#estimate) |

The cost models use explicit assumptions. [Read the formulas](case-studies/guide.mjs) or [run the checks](scripts/check-guides.mjs).

## Financial research and market data

In [portfolio-risk-analytics](https://github.com/narendranathe/portfolio-risk-analytics), two times matter: when a company made a number public, and when a price update arrived.

| Project | Implementation | Verify the result | Code change |
| --- | --- | --- | --- |
| [Filing Lens](https://narendranathe.github.io/case-studies/filing-lens/#lookup) | [Filter SEC facts by date](https://github.com/narendranathe/portfolio-risk-analytics/blob/main/projects/filing-lens/engine.mjs) · [MCP tools](https://github.com/narendranathe/portfolio-risk-analytics/blob/main/projects/filing-lens/ops/tools_server.py) | [Retrieval tests](https://github.com/narendranathe/portfolio-risk-analytics/blob/main/projects/filing-lens/tests.mjs) · [Run](https://github.com/narendranathe/portfolio-risk-analytics/actions/runs/51125649071) | [Retrieval and tools](https://github.com/narendranathe/portfolio-risk-analytics/commit/61b505caee1477c28db2898ac3753c030705ba3f) |
| [Portfolio Risk Analytics](https://github.com/narendranathe/portfolio-risk-analytics/tree/main/src/streaming) | [PySpark window](https://github.com/narendranathe/portfolio-risk-analytics/blob/main/src/streaming/spark_kafka_consumer.py) · [Delta writer](https://github.com/narendranathe/portfolio-risk-analytics/blob/main/src/streaming/delta_lake_writer.py) | [Five simulated ticks](https://github.com/narendranathe/portfolio-risk-analytics/blob/main/tests/test_market_windows.py) · [Run](https://github.com/narendranathe/portfolio-risk-analytics/actions/runs/51130200939) | [Window replay](https://github.com/narendranathe/portfolio-risk-analytics/commit/7ca6b219c4a52c86a95a6cdf0c079f1d97059d81) |
| [Feed Watch](https://github.com/narendranathe/portfolio-risk-analytics/tree/main/projects/feed-watch) | [Forecast late prices and detect a silent feed](https://github.com/narendranathe/portfolio-risk-analytics/blob/main/projects/feed-watch/feed_watch.py) | [Backtest](https://github.com/narendranathe/portfolio-risk-analytics/blob/main/projects/feed-watch/test_feed_watch.py) · [Run](https://github.com/narendranathe/portfolio-risk-analytics/actions/runs/50922301008) | [Forecasts and alerts](https://github.com/narendranathe/portfolio-risk-analytics/commit/fe06055d31656f7cbf4c16d73b40c2f5b5e741fd) |

Filing Lens uses public SEC data. The market examples use simulated ticks. The Spark replay exercises the consumer’s window function with a temporary file stream. It runs without Kafka or Delta Lake.

## Payments and fraud scoring

A payment processor can send out exactly the right total and still underpay a shop. The projects in [fraud-detection-ml-platform](https://github.com/narendranathe/fraud-detection-ml-platform) use simulated records to check who got paid and which transactions were scored.

| Project | Implementation | Verify the result | Code change |
| --- | --- | --- | --- |
| [Combined payment review](https://narendranathe.github.io/case-studies/payments/) | [Connect three checks](https://github.com/narendranathe/fraud-detection-ml-platform/blob/07090ef3ea52d1ca1f4f8ec2da576efd0ed02d5b/projects/batch-review/review.py) | [Tests](https://github.com/narendranathe/fraud-detection-ml-platform/blob/07090ef3ea52d1ca1f4f8ec2da576efd0ed02d5b/projects/batch-review/test_review.py) · [Five results](https://github.com/narendranathe/fraud-detection-ml-platform/blob/07090ef3ea52d1ca1f4f8ec2da576efd0ed02d5b/projects/batch-review/example.json) · [Test run](https://github.com/narendranathe/fraud-detection-ml-platform/actions/runs/51135419545) | [Integration commit](https://github.com/narendranathe/fraud-detection-ml-platform/commit/07090ef3ea52d1ca1f4f8ec2da576efd0ed02d5b) |
| [Fraud Score Coverage](https://github.com/narendranathe/fraud-detection-ml-platform/tree/main/projects/score-coverage) | [Match IDs and model versions](https://github.com/narendranathe/fraud-detection-ml-platform/blob/main/projects/score-coverage/coverage.sql) · [Redis lookup](https://github.com/narendranathe/fraud-detection-ml-platform/blob/main/projects/score-coverage/coverage_store.py) | [PostgreSQL and Redis test](https://github.com/narendranathe/fraud-detection-ml-platform/blob/main/projects/score-coverage/integration.py) · [Run](https://github.com/narendranathe/fraud-detection-ml-platform/actions/runs/50949722247) | [Versioned summaries](https://github.com/narendranathe/fraud-detection-ml-platform/commit/8e0964843fb57228931d8b28558f49095e9f86f0) |
| [Settlement Control](https://narendranathe.github.io/case-studies/payments/#audit) | [Reconcile payments by merchant and currency](https://github.com/narendranathe/fraud-detection-ml-platform/blob/main/projects/settlement-control/audit.sql) | [Five replays](https://github.com/narendranathe/fraud-detection-ml-platform/blob/main/projects/settlement-control/parity.mjs) · [Run](https://github.com/narendranathe/fraud-detection-ml-platform/actions/runs/50922297304) | [Merchant audit](https://github.com/narendranathe/fraud-detection-ml-platform/commit/99d15b9f03a9912d763d4fd855710e0e0e4ea1f3) |
| [Fraud Score Reconciliation](https://github.com/narendranathe/fraud-detection-ml-platform/tree/main/projects/score-reconciliation) | [Python reconciliation](https://github.com/narendranathe/fraud-detection-ml-platform/blob/main/projects/score-reconciliation/reconcile.py) · [Rust policy](https://github.com/narendranathe/fraud-detection-ml-platform/blob/main/projects/score-reconciliation/policy.rs) | [Replay decisions](https://github.com/narendranathe/fraud-detection-ml-platform/blob/main/projects/score-reconciliation/test_reconcile.py) · [Run](https://github.com/narendranathe/fraud-detection-ml-platform/actions/runs/50922297187) | [Python and Rust checks](https://github.com/narendranathe/fraud-detection-ml-platform/commit/f341d432c25c6a279594342d34903e7c4ccd6e6f) |

## How the demos work

The [portfolio repository](https://github.com/narendranathe/narendranathe.github.io) contains the code that runs in the browser, [recordings](static/demos/) and [automated checks](https://github.com/narendranathe/narendranathe.github.io/actions/workflows/project-examples.yml). The work examples are independent reproductions with fictional records. Employer code and client records stay private.

| Try it | Read the code | Check the result |
| --- | --- | --- |
| [A join that turns $300 into $600](https://narendranathe.github.io/impact/#rename) | [SQL](impact/history.sql) · [Browser logic](impact/history.mjs) | [Match each payment against SQLite](scripts/test_history_sql.py) · [Demo commit](https://github.com/narendranathe/narendranathe.github.io/commit/f3cac4579844d96a5bfeec36970d85c5370ef78e) |
| [Checking a sales total for a repeated order](https://narendranathe.github.io/lab/#agent) | [Route a question and select a tool](lab/agent.mjs) | [Routing and tool tests](lab/checks.mjs) · [Commit](https://github.com/narendranathe/narendranathe.github.io/commit/cdee5a9ec036ca205014ff29d6016a5f16b44447) |
| [How short a prompt can get before it loses a source](https://narendranathe.github.io/lab/#context) | [Context budget](lab/engine.mjs) · [Token counts](lab/tokenize.mjs) | [Test three budgets](lab/checks.mjs) |
| [Reusing work between two prompts](https://narendranathe.github.io/lab/#kv) | [KV cache](lab/inference.mjs) | [Compare cached and full results](lab/inference.test.mjs) · [Commit](https://github.com/narendranathe/narendranathe.github.io/commit/d11aee2f962b8ec95d6c38406bb792a694d776c7) |
| [Forecasting how late the next update will be](https://narendranathe.github.io/lab/#lstm) | [Train a small LSTM](lab/train_lstm.py) | [Compare Python and JavaScript](lab/inference.test.mjs) |
| [Checking a Rust port against the Python version](https://narendranathe.github.io/lab/#rust) | [Python reference](lab/replay.py) · [Rust](lab/policy.rs) | [Compare 372 inputs per policy](lab/inference.test.mjs) |
| [Retrying a reload that stops halfway](https://narendranathe.github.io/writing/when-to-retry-a-reload/) | [Stage and retry a batch](proof/failed-reload/demo.py) | [Recovery cases](proof/failed-reload/) · [Commit](https://github.com/narendranathe/narendranathe.github.io/commit/d2f4f2d83757afc59381f127b466c78ec6d88626) |

[Open the test run](https://github.com/narendranathe/narendranathe.github.io/actions/runs/51130625067) · [See the SQL and regression tests added together](https://github.com/narendranathe/narendranathe.github.io/commit/6e42a8a0810cad6ef1eb356a674bbc08b14fee35)

## Run the examples locally

From the root of this repository, use Python 3.11+ and Node.js 22+. These commands need no account or API key.

```sh
python3 -B scripts/test_history_sql.py -v
node lab/checks.mjs
python3 -B examples/evaluate.py
```

The first command compares both joins with the exact JavaScript used on the website. A second test adds a payment for a year with no matching label. The amount is zero, so the total still balances. The check has to identify the missing payment by ID.

## Check the published numbers

The [verification script](scripts/verify-evidence.mjs) compares the saved views in the portfolio with the payment report, market capture, SEC facts and a fresh retrieval evaluation. [GitHub Actions](https://github.com/narendranathe/narendranathe.github.io/actions/workflows/project-examples.yml) checks the two public repositories at the exact revisions cited in the walkthroughs. It reads data files from those checkouts without executing their code.

From a clean clone of this website, with Node.js 22 and Git installed, use a temporary directory for the reference data.

```sh
data=$(mktemp -d)
git clone -q https://github.com/narendranathe/fraud-detection-ml-platform.git "$data/payments"
git -C "$data/payments" checkout -q --detach 07090ef3ea52d1ca1f4f8ec2da576efd0ed02d5b
git clone -q https://github.com/narendranathe/portfolio-risk-analytics.git "$data/markets"
git -C "$data/markets" checkout -q --detach 7ca6b219c4a52c86a95a6cdf0c079f1d97059d81
node scripts/verify-evidence.mjs "$data/payments" "$data/markets"
node --test scripts/check-guides.mjs
node --test scripts/check-tools.mjs
```

These checks catch reporting drift. The project-level instructions above show how to rerun the underlying programs. A new benchmark can take a different amount of time.
