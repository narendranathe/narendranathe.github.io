# Two ways a report can be wrong

A matching total can hide a misdirected payment. A valid SQL query can double gross pay. These are small, independent examples built from invented data. They do not connect to a bank, an employer system or an AI model.

**Run both checks** with Python 3.8+ from the repository root. Only the standard library and an in-memory SQLite database are required.

```sh
python3 examples/evaluate.py
```

A successful run prints nine settlement decisions and scores for three queries. A **HOLD** is an expected result when the feed disagrees with the statement. The script exits with an error if an expected decision or query result changes.

## 1. Should we publish a settlement report?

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

## 2. Can we trust a generated SQL answer?

[Interactive paycheck example](https://narendranathe.github.io/#modeling) · [Worked SQL](payroll-grain.sql) · [Query comparisons](evaluate.py)

The question is “What is gross pay, including checks without deductions?” Test three hand-written query patterns against six independently specified answers. This is a regression test for SQL logic. It measures no model’s accuracy.

| Pattern | Cases passed | Where it breaks |
| --- | --- | --- |
| Join deductions, then sum gross | 4 of 6 | More than one deduction repeats gross pay. |
| Sum distinct gross amounts | 4 of 6 | Different checks can have the same amount. |
| Group deductions by check before joining | 6 of 6 | Still assumes the paycheck key is unique and the inputs use the same unit. |

For gross pay alone I would sum the checks directly. The join matters when the report also needs deductions. [The worked query](payroll-grain.sql) checks both totals and row counts. The six fixtures also cover an empty period and a negative adjustment. A production evaluation would need access checks, ambiguous questions, real query plans and many more examples.
