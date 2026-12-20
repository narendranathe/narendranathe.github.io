# Agent engineering lab

[Open the lab](https://narendranathe.github.io/lab/#agent) or serve the repository root with `python3 -m http.server 8080` and open [localhost](http://localhost:8080/lab/#agent). The browser reads static files from the same origin. Questions stay in the browser. The recordings in [static/demos](../static/demos) are captioned walkthroughs of these interfaces.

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

## Regression checks

`node lab/checks.mjs` validates 15 routing examples, 14 tool paths, all three retrieval budgets and the three saved races. Re-record the relevant walkthrough when its steps change. Include the matching WebP poster and WebVTT captions. Use synthetic data and keep credentials and browser chrome out of the frame.
