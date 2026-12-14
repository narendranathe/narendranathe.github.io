# A deduction swap passed the totals check

**Scope** · Deliberately injected regression in an in-memory SQLite lab.

## Impact

Both synthetic paychecks were assigned the wrong deduction amount. The swap kept each check ID and gross value. It moved 200 whole dollars from check 101 to check 102. The keyed check held the mutated report.

## Timeline

| Lab sequence | Observed result |
|---|---|
| Establish control | The grouped query matched the independently specified rows. |
| Inject swap | A destination-to-source mapping exchanged the deduction totals. |
| Check totals | Row count 2, gross 4,800 and deductions 200 all matched. |
| Compare keyed rows | Missing and unexpected tuples exposed both wrong allocations. |
| Rerun control | The grouped report matched the same expectation during the timed control runs. |

## Detection gap and root cause

I replayed the same amounts under different paycheck IDs. Aggregate sums discard the association between a check and its deductions. Check count and key coverage also stayed the same. The existing public evaluator already had a per-paycheck comparison. I added a direct regression that exercises the gap with totals that pass and keyed rows that fail.

## Corrective actions

Owners are roles for the lab and a proposed integration.

| Action | Owner | State |
|---|---|---|
| Aggregate deductions by their original paycheck key before joining. | Example maintainer | Exercised in the grouped control. |
| Reconcile full keyed tuples against independently specified rows. | Test maintainer | Exercised in the original grader and lab. |
| Keep the swap as a required rejection case. | Test maintainer | Verified in the standalone demo. |
| Confirm identity scope and expected allocation with a business reviewer before connecting a report. | Report owner | Proposed. |
| Add a publish gate and record which snapshot was held or accepted. | Release owner | Proposed. |

[Script](demo.py) · [Observed output](results.txt)
