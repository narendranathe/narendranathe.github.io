# What should an assistant check before quoting revenue?

[Interactive case study](https://narendranathe.github.io/case-studies/agent/) · [Adjust the cost assumptions](https://narendranathe.github.io/case-studies/agent/#estimate) · [Test run](https://github.com/narendranathe/narendranathe.github.io/actions/runs/51130625067)

The dashboard says $1,280. The order ledger says $960. I’d want the assistant to find the repeated order before it wrote a convincing explanation for the wrong number.

At ExponentHR I built a Claude Code tool to help check table joins. I recreated a common trap with fictional orders. Both 81 and 82 are worth $320. Only 81 appears twice after the join. Which field should an assistant trust? [How I work with data and AI tools](https://narendranathe.github.io/#skills)

## Who would use this?

An analytics team could use this as a release check when it changes runbooks, routing examples or the token budget for a support assistant.

## Give each tool one job

I split the experiment into two tests so I can tell a calculation error from a retrieval error. One returns a checked decision. The other checks which reference documents a model would see.

```mermaid
flowchart TD
  A["Business question"] --> B{"Clear intent?"}
  B -->|No| C["Ask for clarification"]
  B -->|Yes| D["Run one of three allowed checks"]
  D --> E{"Evidence sufficient?"}
  E -->|Yes| F["Return a result and trace"]
  E -->|No| G["Hold for review"]
  H["Separate runbook questions"] --> I["BM25 ranker"]
  J["Token counts"] --> K["Pack whole documents"]
  I --> K
  L["Required source IDs"] --> M["Check source coverage"]
  K --> M
```

The lab exposes each trace separately. In a deployed assistant I’d require a checked result and its source IDs before a model could write a summary.

[Router](agent.mjs) · [Retriever](engine.mjs) · [Labels](questions.json) · [Regression checks](checks.mjs)

## Engineering decisions

### Reconcile by order ID

Counting each amount once would drop a real $320 order. The check groups by identity and compares the result with the ledger. When the values differ, the trace shows which calculation to inspect.

### Limit what a question can trigger

JavaScript scores the words against labeled examples. Weak matches and close ties ask for clarification. Three fixed read-only checks are easy to inspect in the browser. The user’s question never becomes executable SQL.

### Test coverage before paying for generation

I started with BM25 because the runbooks are short and share vocabulary with the questions. Node.js runs the same ranking code in regression tests. If paraphrases cause misses, I’d compare hybrid retrieval on held-out questions and include its serving cost.

### Measure cache reuse separately

Retrieval changes which text enters the prompt. A key-value cache reuses attention calculations for an unchanged prefix. In a separate two-layer attention demo I compare cached results with a fresh calculation. I haven’t included any cache discount in the estimate.

## What I measured

The order check flags $320 of repeated revenue in a synthetic report. The separate retrieval test kept every required source across eight questions at 90 tokens per question. At 60 tokens, five questions lost evidence.

The tests count 3,856 document tokens with the entire corpus and 601 after ranking. Each formatted document is encoded separately. No model is called. The test checks source coverage and makes no claim about generated answer quality.

[Change the budget](https://narendranathe.github.io/lab/#context) · [Tool code](https://github.com/narendranathe/narendranathe.github.io/blob/main/lab/agent.mjs) · [Ranking code](https://github.com/narendranathe/narendranathe.github.io/blob/main/lab/engine.mjs) · [Required sources](https://github.com/narendranathe/narendranathe.github.io/blob/main/lab/questions.json) · [KV cache demo](https://narendranathe.github.io/lab/#kv) · [Historical names](https://narendranathe.github.io/impact/#rename)

## What would the shorter input be worth?

For 100,000 similar questions, (3,856 − 601) ÷ 8 × 100,000 gives 40,687,500 fewer document tokens. At an assumed $1 per million, the modeled difference is $40.69 per month.

The difference is 3,255 document tokens across eight questions. I scaled that average by question volume and a hypothetical input price. The estimate excludes questions, instructions, output, cache reuse and retrieval infrastructure. It assumes the same mix of questions. These are example costs. I did not measure financial savings.

At the default volume and price, a paid retrieval service costing more than $40.69 a month would erase the input cost advantage. I’d keep the local ranker unless a more expensive one recovered evidence that mattered.

## Reproduce the result

Use Node.js 22 and Python 3.11. The retrieval, routing and attention tests need no keys. The optional SQL check illustrates how to keep historical names intact.

```sh
git clone https://github.com/narendranathe/narendranathe.github.io.git
cd narendranathe.github.io
node lab/checks.mjs
# Optional reporting example
python3 -B scripts/test_history_sql.py -v
```

Look for 15 routing examples, 14 tool cases, three context budgets and 12 cache comparisons. In the browser, try two line items on the first order.

## What I would test before deployment

Eight hand-labeled questions can catch regressions but say little about other teams. I’d add unseen paraphrases, missing permissions, conflicting policies and an explicit abstention test before connecting real data.

## Public reference points

Anthropic describes a tradeoff in tool design. A short response can omit the identifier needed for the next call. I tested a related question here. When I trim the documents, do the sources needed to check an answer still make it through?

[Anthropic on writing tools for agents](https://www.anthropic.com/research/writing-tools-for-agents)
