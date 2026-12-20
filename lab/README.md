# Agent engineering lab

[Open the lab](https://narendranathe.github.io/lab/#agent) or serve the repository root with `python3 -m http.server 8080` and open [localhost](http://localhost:8080/lab/#agent). The browser reads static files from the same origin. Questions stay in the browser. The recordings in [static/demos](../static/demos) are captioned walkthroughs of these interfaces.

## Projects with reproducible results

| GitHub project | What the run showed | Evidence |
| --- | --- | --- |
| [JobScout prompt cache](https://github.com/narendranathe/job-scout/tree/main/projects/prefix-cache) | Grouping requests cut K/V projections from 24,684 to 13,788 across 27 fixture requests. All outputs matched. | [Results](https://github.com/narendranathe/job-scout/blob/5e137c76967bcaa8befc642ac56719019f16e44a/projects/prefix-cache/example.json) · [Test run](https://github.com/narendranathe/job-scout/actions/runs/50662046515) · [Case study](https://narendranathe.github.io/case-studies/#kv) |
| [Market feed monitor](https://github.com/narendranathe/portfolio-risk-analytics/tree/main/projects/feed-watch) | Four models missed six late records in a 411-target Kinesis holdout. A separate watchdog flags delays and silence. | [Results](https://github.com/narendranathe/portfolio-risk-analytics/blob/fe06055d31656f7cbf4c16d73b40c2f5b5e741fd/projects/feed-watch/example.json) · [Test run](https://github.com/narendranathe/portfolio-risk-analytics/actions/runs/50662172384) · [Case study](https://narendranathe.github.io/case-studies/#lstm) |
| [Fraud score reconciliation](https://github.com/narendranathe/fraud-detection-ml-platform/tree/main/projects/score-reconciliation) | The Rust release rule agreed with Python on 90 synthetic batches. Four were held, including a missing score masked by a duplicate. | [Results](https://github.com/narendranathe/fraud-detection-ml-platform/blob/f341d432c25c6a279594342d34903e7c4ccd6e6f/projects/score-reconciliation/example.json) · [Test run](https://github.com/narendranathe/fraud-detection-ml-platform/actions/runs/50662178086) · [Case study](https://narendranathe.github.io/case-studies/#rust) |

## 1. Which tool should check this answer?

[Run the agent](https://narendranathe.github.io/lab/#agent) · [Routing and tools](agent.mjs) · [Examples](router.json)

```mermaid
flowchart TD
  Q[Question] --> R[Rank matching examples]
  R -->|Ambiguous| C[Ask for clarification]
  R -->|Confident| T{Choose a check}
  T --> O[Order IDs]
  T --> F[Feed watermark]
  T --> P[Scoring receipts]
  O --> G{Release check}
  F --> G
  P --> G
  G -->|Sufficient evidence| A[Return checked result]
  G -->|Missing evidence| H[Hold for review]
```

The intent router uses token overlap with labeled examples. A minimum score and separation from the runner-up prevent weak matches from choosing a tool. The policy runs fixed read-only checks. The demo uses no remote model. The examples are regression tests and provide no estimate of accuracy on unseen requests.

Two orders both cost $320. A line-item join duplicates one. Using distinct dollar amounts would remove the other legitimate order. The fix is to group by order identity and reconcile to the ledger.

## 2. How much context is enough?

[Change the budget](https://narendranathe.github.io/lab/#context) · [Ranking](engine.mjs) · [Questions and source labels](questions.json)

The retriever tokenizes search terms, ranks 12 short runbook entries using BM25 and packs complete matching entries that fit the remaining budget. The evaluator compares selected IDs with required IDs after retrieval. It never passes the labels into the ranker.

| Per-question limit | Document input across eight questions | Questions with all required sources |
| --- | ---: | ---: |
| All documents | 3,856 | 8 |
| 90 tokens | 601 | 8 |
| 60 tokens | 315 | 3 |

The 84.4% reduction is (3,856 − 601) / 3,856. Input counts sum the independently encoded title, body and separators of each formatted document. The experiment excludes other instructions, question text, output, latency and billing. Source coverage does not establish answer accuracy.

To rebuild [counts.json](counts.json) from [corpus.json](corpus.json), download the [o200k_base encoding](https://openaipublic.blob.core.windows.net/encodings/o200k_base.tiktoken) outside the repository. [The tokenizer](tokenize.mjs) verifies its SHA-256 digest. Run these commands from the repository root using Node 20 or newer.

```sh
node lab/tokenize.mjs ../o200k_base.tiktoken
node lab/checks.mjs
```

## 3. Can two workers own one task?

[Replay the race](https://narendranathe.github.io/lab/#claims) · [Capture script](record_claims.py) · [Captured results](races.json) · [JobScout MCP handlers](https://github.com/narendranathe/job-scout/tree/f4c4051a5ed25a055d54aea00dcd8b0eaaf34aff/backend/direct/mcp_server)

A temporary SQLite database contains one synthetic task. Python workers wait on a barrier and call the same claim handler. Only one acquires the lease. That worker requests review. A final write without an approval code fails and the task remains pending. The browser replays the recorded outcomes for 2, 8 and 20 workers. The display timing is illustrative.

For a fresh capture, check out JobScout at `f4c4051a5ed25a055d54aea00dcd8b0eaaf34aff` in a sibling directory and use its Python environment. This exercises the MCP tool handlers directly. It never starts a network transport, logs into an account or submits an application. The winning worker can differ on each run.

```sh
PYTHONPATH=../job-scout/backend python3 lab/record_claims.py
node lab/checks.mjs
```

## 4. Which computation can the next request skip?

[Edit a prefix](https://narendranathe.github.io/lab/#kv) · [Attention code](inference.mjs) · [Checks](inference.test.mjs)

Each word is one token in a fixed vocabulary. For every token, each of two causal attention layers projects an eight-dimensional input into a query, key and value. The scaled dot products of the query against the keys determine the weights applied to values. Causality means later words cannot affect an earlier position. The browser saves keys and values per layer. It also keeps the prior output and attention rows so the two runs can be inspected.

| Second request | Reusable positions | New K/V projections | Full run |
| --- | ---: | ---: | ---: |
| Append two tokens | 8 | 8 | 40 |
| Edit position six and append two | 5 | 20 | 40 |
| Edit position one and append two | 0 | 40 | 40 |

The tests compare every output, attention distribution and cache entry. This small model uses fixed weights to isolate computation. It does not generate natural language. A production serving engine may reuse only full blocks. Token IDs, model configuration, access scope and positions must be compatible.

The separate capacity estimate is `2 × 32 layers × sequence length × 8 KV heads × 128 values × 2 bytes` for one 16-bit sequence. This excludes weights and allocator overhead. Latency, throughput and billed cost need separate benchmarks.

## 5. Does the forecast need a recurrent model?

[Change the trend](https://narendranathe.github.io/lab/#lstm) · [NumPy training](train_lstm.py) · [Model export](lstm.json)

Eight lag observations predict a ninth. A long short-term memory network updates a cell state by combining retained memory and a gated candidate. The output gate passes part of that state to the next step. Move the slider to inspect the actual operands for the first unit. The reset mode clears both hidden and cell state before each reading, using the same learned weights.

The seed is 7103. Training uses 4,096 independent synthetic histories with drift, waves and noise. The three interactive histories illustrate behavior separately from the 512 held-out cases. Smaller mean absolute error is better.

| Method | Average error in minutes |
| --- | ---: |
| Last observation | 1.47207 |
| Linear regression | 0.85220 |
| Eight-unit LSTM | 0.84871 |
| Same LSTM with resets | 2.31163 |

The difference between regression and the LSTM averages about 0.21 seconds. I would test regression first on real incident windows, score misses near the warning threshold, and leave the final release gate tied to measured freshness. Run `python3 lab/train_lstm.py` with NumPy to retrain from the repository root. Minor floating-point changes are possible across platforms.

## 6. Can the port preserve the release rule?

[Replay the Rust function](https://narendranathe.github.io/lab/#rust) · [Python reference](replay.py) · [Rust implementation](policy.rs)

The [Bun rewrite](https://bun.com/blog/bun-in-rust) used Claude Fable 5 for Zig to Rust. [Anthropic’s Messages API migration](https://www.anthropic.com/research/migrating-api-to-rust) compared Python and Rust at checkpoints. This exercise applies the second technique to one independent release rule.

```mermaid
flowchart TD
  I[372 synthetic inputs] --> P[Python reference]
  I --> R[Rust compiled to WebAssembly]
  P --> J[Saved checkpoints]
  J --> C{Compare each stage}
  R --> C
  C -->|Difference| S[Show first failed condition]
  C -->|Match| T[Consider performance testing]
```

Each tuple contains a lag of 0 to 30 minutes, a receipt count of 0 to 5 and one of two approval states. The browser compares freshness, completeness, approval and the final action. Both mutations are deliberate. The strict boundary creates 12 differing paths and one changed decision. Ignoring approval creates 186 differing paths and 16 changed decisions. The corrected port matches all 372 inputs within this domain. Nothing is released by the exercise.

Rebuild with Python 3, Rust and the WebAssembly standard library from the repository root. The static site ships the compiled module and the recorded Python results.

```sh
python3 lab/replay.py
rustup target add wasm32-unknown-unknown
rustc --edition 2021 --test lab/policy.rs -o /tmp/naren-policy-tests
/tmp/naren-policy-tests
rustc --edition 2021 --target wasm32-unknown-unknown --crate-type cdylib -C opt-level=s -C panic=abort -C strip=symbols lab/policy.rs -o lab/policy.wasm
node lab/checks.mjs
```

## Regression checks

The same command checks 12 cold and cached comparisons, six exports from the trained Python model against JavaScript inference and 1,116 Rust results against the Python grid.

`node lab/checks.mjs` validates 15 routing examples, 14 tool paths, all three retrieval budgets and the three saved races. Re-record the relevant walkthrough when its steps change. Include the matching WebP poster and WebVTT captions. Use synthetic data and keep credentials and browser chrome out of the frame.
