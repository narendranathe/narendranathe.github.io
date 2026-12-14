# Paycheck grain lab runbook

Run from this directory with Python and its bundled SQLite. The demo opens a disposable, in-memory database.

```sh
python3 -B demo.py
```

## Alerts and triage

| Signal | Check | Action |
|---|---|---|
| Totals disagree | Compare gross against the checks table and summed deductions against eligible deduction inputs on the same snapshot. | Inspect join cardinality, excluded checks and orphan deductions. |
| Totals pass and keyed rows disagree | Inspect missing, unexpected and changed tuples in the two row sets. | Trace original paycheck IDs through the deduction aggregation and join. Hold the candidate until the affected rows reconcile. |
| Duplicate check IDs or a changed key set | Check source key scope and follow how the join handles empty or duplicate inputs. | Stop promotion and verify the expected key set with the report owner. |
| Harness exits with an assertion | Read the failed stage and review the candidate, source data and expected rows together. | Send unexpected fixture behavior to the example maintainer. Route questions about business definitions to the report owner in any proposed integration. |

In this lab, [results.txt](results.txt) is the inspection surface. The swap reports a deliberate hold. A successful demo process confirms the gate held that swapped report and the clean control passed. A release integration would chart source snapshot age, missing and duplicate keys, changed rows, and last accepted report. A live deployment would also need an escalation contact and dashboard.

## Safe rollback and replay

Keep original SQL, expected rows and source snapshot identifiers with the failed run. In an integration I would stop publication, point readers at the last accepted revision subject to freshness policy, and review any already-published rows with the report owner. A sandbox replay can use the same fixture repeatedly because each invocation creates a fresh database.

Replay the candidate and prior revision against the same snapshot and independent expected rows. Compare check key coverage, duplicates, gross and deductions before accepting a replacement. In the lab, verify the original scores and confirm the swap still holds before sharing the change.
