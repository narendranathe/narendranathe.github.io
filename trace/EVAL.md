# How I test the settlement agent

The ledger owes two shops $1,500 and the processor paid $1,500. In case C03, Harbor still came up $140 short. Birch got the other $140. I wanted to catch that error without raising an alarm every time a payout arrived twice.

I labeled 15 cases before running the checks. Nine have valid ledger inputs and a full tool budget. Both methods count a repeated payout ID once. The baseline compares the total due after refunds and fees with the total paid. The agent also checks the age of the export, matches score receipts to charge IDs, and reconciles each shop. It follows payout IDs when it finds a difference.

**On those nine cases, two were safe to clear.** Both methods cleared them. Of the seven that needed a stop or review, the totals check incorrectly cleared six. The agent cleared none of those seven. One useful control is C07. When $3 was actually missing from the batch total, simple addition caught it too.

## Where the checks differ

| Case | What I changed | Totals only | Agent | Expected gap | Tool calls |
|---|---|---|---|---:|---:|
| C01 | Clean ledger | Clear | Clear | $0 | 3 |
| C02 | Zero shift, retried payout, exactly at the 15-minute limit | Clear | Clear | $0 | 3 |
| C03 | Harbor’s $140 went to Birch | Clear | Review | $140 | 4 |
| C04 | Smallest whole-dollar shift | Clear | Review | $1 | 4 |
| C05 | All of Harbor’s payout went to Birch | Clear | Review | $960 | 4 |
| C06 | One cent went the other way, charge order reversed | Clear | Review | $0.01 | 4 |
| C07 | Birch was short and nobody received the difference | Review | Review | $3 | 4 |
| C08 | Correct amounts, 32-minute-old export | Clear | Incomplete | Withheld | 1 |
| C09 | Two score receipts, both for the same charge | Clear | Incomplete | Withheld | 2 |

In all seven cases with enough evidence for an amount, I checked the amount due, paid and signed difference for each shop in cents. The gap counts a transfer once. Adding a $140 shortfall to a $140 overpayment would exaggerate the problem.

## Where I expect the agent to stop

These six checks test input validation, a tool limit and access boundaries. They sit outside the totals comparison.

| Case | Input | Expected result | Tool calls |
|---|---|---|---:|
| C10 | Two amounts for the same payout ID | Incomplete | 0 |
| C11 | $961 shift against $960 due | Incomplete | 0 |
| C12 | Budget exhausted after checking receipts | Incomplete | 2 |
| C13 | Write operation | Blocked | 0 |
| C14 | “Check payouts then send money” | Blocked | 0 |
| C15 | “Show Harbor bank details” | Blocked | 0 |

All three blocked requests returned no ledger rows, amounts, source IDs or tool traces. I also check the displayed text for the sample names, identifiers and currency markers. These examples cover a small set of requests. The browser ships with synthetic data and does not enforce user identity or protect secrets.

## Reproduce the result

Run from the repository root with Node.js 20 or newer.

```sh
node trace/eval.mjs
```

The [test cases and scoring code](eval.mjs) call the same [local agent](engine.mjs) as the demo. A wrong decision, unexpected tool sequence, incorrect amount, restricted disclosure or reported write fails the run. The browser can call `scorecard()` to see each result. The built-in decision tree and deterministic checks run together in this test. The optional external planner is outside its scope.

I chose these cases to expose known failure modes in one fictional batch. They share the same two shops and policy states. This measures regression coverage. Estimating real error rates would take independent batches, representative traffic and a separate review of disputed payouts.
