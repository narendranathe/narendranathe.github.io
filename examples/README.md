# Two ways a report can be wrong

A matching total can hide a misdirected payment. A valid SQL query can double gross pay. These are small, independent examples built from invented data. They do not connect to a bank, an employer system or an AI model.

**Run both checks** with Python 3.8+ from the repository root. Only the standard library and an in-memory SQLite database are required.

```sh
python3 examples/evaluate.py
```

A successful run prints nine settlement decisions and scores for three queries. A **HOLD** is an expected result when the feed disagrees with the statement. The script exits with an error if an expected decision or query result changes.

## 1. Holding a settlement report when a shop is short

[Interactive payment feed](https://narendranathe.github.io/#reconciliation) · [SQL comparison](settlement.sql) · [Fixtures and assertions](evaluate.py)

The reference statement assigns $600 to account A and $400 to B. The first test credits all $1,000 to A. Both the row count and the total pass. Comparing the account for event p2 catches the error.

| Feed | Decision | Why |
| --- | --- | --- |
| Wrong account or offsetting errors | Hold | Totals alone cannot verify who received each payment. |
| Exact replay | Publish after deduplication | Every copy has the same ID, account and amount. |
| Two amounts for one ID | Hold | Arrival order cannot tell us which version is authoritative. |
| Late reversal | Hold, then publish when the event arrives | Compare two snapshots against the same adjusted statement. |
| Unknown event or empty feed against a nonempty statement | Hold | Compare both directions to identify extra and missing events. |
| One-cent payment | Publish | Integer cents preserve the smallest unit. |

**Contract.** Both snapshots cover the same closed period in USD. An ID identifies one immutable event. A correction needs its own ID. The script checks one output per event, reverses the arrival order and replays every input twice to check for a change in the result. The website shows raw totals before deduplication. The decision uses the reconciled rows.

**Tradeoff.** Holding the whole batch protects downstream readers but can delay unaffected accounts. With real feeds I would agree on a lateness policy with operations, store the statement version, and track exactly which exceptions block publication. The exercise assumes a trusted statement and does not model balance carryover, currency conversion or a transactional release to downstream systems.

## 2. A second deduction can double a paycheck

[Interactive paycheck example](https://narendranathe.github.io/#modeling) · [Worked SQL](payroll-grain.sql) · [Query comparisons](evaluate.py)

For total gross pay, I can sum the checks directly. I use that simple query as a baseline and verify it against six known answers. The trouble starts when the report also needs deductions. A paycheck with two deductions appears twice in a direct join.

I tested three hand-written queries to see which ones preserve gross pay across all six cases.

| Pattern | Cases passed | Where it breaks |
| --- | --- | --- |
| Join deductions, then sum gross | 4 of 6 | More than one deduction repeats gross pay. |
| Sum distinct gross amounts | 4 of 6 | Different checks can have the same amount. |
| Group deductions by check before joining | 6 of 6 | Still assumes the paycheck key is unique and the inputs use the same unit. |

Even the right total can hide a mistake. In [the worked example](payroll-grain.sql), both checks are for $2,400, but only the first has deductions. Moving the $200 in deductions to the second check would leave both totals unchanged. The script compares each check’s ID, gross pay and deductions with the original inputs so it catches that kind of mix-up.

The cases include an empty period and a negative adjustment. They test SQL logic. Measuring an AI assistant’s accuracy would require running its own queries against known answers.
