# Let a local model investigate a settlement

I wanted to separate two decisions. Which record should the agent read next? Is there enough evidence to clear the batch? The model gets the first decision. The [verifier](engine.mjs) gets the second.

The [portfolio](https://narendranathe.github.io/) uses a small decision tree so anyone can run the example in a browser. This optional Node.js client lets a local language model use the **same four tools**. It operates on a fictional USD batch. It has no customer connection, payment credentials or write capability.

## Run it

Use Node.js 22 or newer. Start Ollama locally with the `qwen2.5:7b` model already installed. Run these commands from the repository root.

```sh
node trace/planner.mjs mismatch 140
node trace/planner.mjs clean
node trace/planner.mjs missing
```

The client sends JSON to `http://127.0.0.1:11434/api/chat`. It refuses redirects. An unavailable model yields an incomplete report and a nonzero exit code. For a different locally installed model, import `runPlanner` and pass its `model` option.

## Follow one investigation

The first read reports a $1,500 batch. The totals agree. The planner can now check receipts or compare shops. The order matters because a missing score stops the investigation. If it compares shops first, it may spend time tracing payouts before finding out that a receipt is missing.

| Tool | What changes after the read |
| --- | --- |
| `read_batch` | An export older than 15 minutes stops the run. |
| `check_receipts` | A duplicate receipt cannot stand in for a missing charge ID. |
| `reconcile_shops` | The default fixture puts $820 of $960 due in Harbor’s account. Birch received the other $140. A mismatch makes the payout IDs available to trace. |
| `trace_payouts` | The report lists the affected payout IDs for a reviewer once the other checks pass. |

Each model request includes the previous observations and a JSON schema for the currently available tools. The response must contain one field, such as `{"action":"check_receipts"}`. The tool name is validated again in code. The model cannot supply arguments, SQL, an amount or a verdict. A `stop` action, invalid response, unavailable tool or unfinished investigation leaves the batch unresolved. The session caps reads at four and disallows repeats. Even a `clear` result only describes the data.

## Read the output

- `decision` and `reason` come from the verifier or a failed check. Inspect `evidence.rows` for the merchant-level math.
- `steps` records each action, observation, model round-trip time and tool time in milliseconds.
- `usage` sums the runtime's `prompt_eval_count` and `eval_count` across calls. Missing counts appear as `null`. A blocked request that never reached the model has zero calls and zero tokens.
- `wallMs` includes orchestration. Model loading, prompt caching and hardware can affect results. Token counts alone cannot establish a dollar saving.

## Test the boundary offline

```sh
node --test trace/planner.test.mjs
```

The [tests](planner.test.mjs) inject model replies and run the real tools. They exercise different valid orders and attempts to skip checks, repeat reads or authorize a payment. They verify the integration contract. They do not measure a trained language model’s accuracy, latency or token usage.

You can also pass a local completion adapter. It gets `model`, `messages`, `format` and `allowed`. Return a chat response or an object with a JSON string in `content`. Include token counts only if your runtime reports them. This example replays a scripted plan without a server.

```js
import {runPlanner} from './trace/planner.mjs';

const plan = ['read_batch', 'reconcile_shops', 'check_receipts', 'trace_payouts'];
const result = await runPlanner({
  scenario: 'mismatch',
  amount: 67,
  complete: async () => ({content: JSON.stringify({action: plan.shift()})}),
});
console.log(result.decision, result.evidence.discrepancy); // review 67
```
