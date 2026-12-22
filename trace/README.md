# Settlement agent

[Run the browser version](https://narendranathe.github.io/#investigate) · [Watch the payout check](https://narendranathe.github.io/static/demos/trace.mp4) · [Watch Qwen choose tools](https://narendranathe.github.io/static/demos/planner.mp4) · [Check the prompts](qwen.json)

I used to start reconciliation with the batch total. That check passes here. The processor sent $1,500 and the ledger expected $1,500. But Harbor received $820 of the $960 it earned. I built a small investigator to find where the other $140 went and give a reviewer the two payout IDs.

This is an independent experiment on a synthetic ledger. I used the [payment pipeline](https://github.com/narendranathe/fraud-detection-ml-platform/tree/main/projects/batch-review) as the starting point. The public app has no connection to a payment system.

## What can the model decide?

The model can ask for a read or stop. I kept amounts, eligibility and the final verdict in ordinary code. That way a model stopping early cannot certify that a payment was right.

```mermaid
flowchart TD
  S[Batch request] --> G{Read allowed?}
  G -->|No| B[Block before reading]
  G -->|Yes| P[Planner]
  P -->|Selected read| V{Allowed and in budget?}
  V -->|Yes| T[Read one snapshot]
  V -->|No| H[Withhold verdict]
  T --> O[Record evidence and tool result]
  O -->|More evidence needed| P
  O -->|Done| C[Verify in cents]
  P -->|Stop| C
  C -->|Incomplete| H
  C -->|Discrepancy| R[Review payout IDs]
  C -->|All checks pass| M[Report a match]
```

| Tool | What it sees | Decision |
| --- | --- | --- |
| read_batch | Freshness and USD totals | Stop on data older than 15 minutes. |
| check_receipts | The two expected charge IDs and score receipts | Ignore repeats. A missing ID blocks the conclusion. |
| reconcile_shops | Payments against gross less fees and refunds | Compare each shop, then count the misplaced amount once. |
| trace_payouts | Charges and affected payout IDs | Give a human both sides of the exception. |

[engine.mjs](engine.mjs) exposes the allowed reads through a session. Each read is usable once. A single snapshot prevents changes between reads. The browser uses a small ID3 decision tree trained on eight labeled states. A keyed check rejects conflicting payout IDs before planning. The optional text filter is only for a closed demonstration. It is not user authentication. There is no payment tool.

## Where Qwen went wrong

I ran Qwen2.5 7B Instruct locally. In the [first attempt](first.json), it stopped after the batch and receipt checks. I revised the task and spelled out what each tool could find. The model then requested the shop comparison and payout IDs. Switching the order of the options was a useful control because the first four actions happened to be option A.

| CPU replay | Input tokens | Output tokens | Result |
| --- | ---: | ---: | --- |
| Original task, JSON summaries | 377 | 3 | Early stop, withheld |
| Original task, compact history | 308 | 3 | Early stop, withheld |
| Revised task, JSON summaries | 595 | 4 | Review $140 |
| Revised task, compact history | 456 | 4 | Review $140 |
| Reversed menu, JSON summaries | 595 | 4 | Review $140 |
| Reversed menu, compact history | 456 | 4 | Review $140 |

[Revised prompts and timings](qwen.json) · [Reversed choices](reverse.json) · [Local Ollama option](PLANNER.md)

Each forward pass scores just the permitted one-token letters. The model has the option to stop. Code maps the winning letter to an action and calls the corresponding tool. No free-form generation or hidden instructions are counted. Input counts include the chat wrapper and all repeated prompt text. Compact history passes only tool names and status values to Qwen. The verifier still has the complete evidence.

On this one batch the change saved 139 of 595 input tokens (23.4%). Compact planner time was 53.2 seconds on the CPU. The unoptimized reference implementation dequantizes weights on every call. These measurements do not establish production latency, accuracy on new batches or a reduction in an API bill. A fixed sequence can solve this particular case too. I would keep the simpler policy unless a broader evaluation shows that changing the order helps.

## Watch the browser test

In this [continuous 37-second screen recording](https://narendranathe.github.io/static/demos/browser.mp4), I replay the saved model run and inspect the numbers behind a tool call. Then I change the error to $275, switch to a stale export and try to send money. The browser policy gets one read for the stale export and none for the payment request.

The [test script](../scripts/record-settlement.cjs) captures the real page in Chrome on a GitHub-hosted runner. It adds a cursor ring and writes [timed captions](https://narendranathe.github.io/static/demos/browser.vtt). The [workflow](../.github/workflows/record-settlement.yml) serves the staged build on loopback and blocks external requests from the page. It checks the decisions before encoding the recording. The video needs review before publishing.

## Run the checks

From the repository root with Node 22 or newer, run the following commands. No keys, model download or network are required for the checks.

```sh
node --test trace/*.test.mjs
node trace/eval.mjs
```

The [15 labeled cases](EVAL.md) exercise the browser policy. On seven unsafe ledgers, totals alone cleared six and the agent cleared zero. [Saved run tests](replay.test.mjs) replay each recorded choice against the actual tool interface without calling the model again.

For independent CPU inference use Python 3, NumPy and Hugging Face tokenizers. Supply a local Qwen2.5 7B Instruct Q4_K_M file. From a clean checkout, the commands below overwrite the corresponding JSON outputs with local timings.

```sh
python3 -m pip install numpy tokenizers
node trace/benchmark.mjs /path/to/model.gguf --initial
node trace/benchmark.mjs /path/to/model.gguf
node trace/benchmark.mjs /path/to/model.gguf --reverse
```

The two captioned films are eight three-second views each. [capture.mjs](capture.mjs) renders the actual browser component for each state. [model-film.mjs](model-film.mjs) reads saved Qwen results. The videos compress the viewing time. The [payment architecture](https://narendranathe.github.io/case-studies/payments/) covers replay, independent pipeline benchmarks and assumptions for a larger deployment.

## What would change in production?

Replace the in-memory fixture with a versioned read replica, enforce tenant membership before retrieval, and keep a durable audit of the snapshot, model version and decisions. Use idempotency keys on a separate human-approved workflow if a correction is allowed. A retry of the investigator must never issue a payout. Track false clears, unnecessary holds, stale inputs, token counts per completed case and p95 latency on a held-out set before increasing traffic.
