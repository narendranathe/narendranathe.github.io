# Review membership runbook

**Scope** · Proposed workflow for the synthetic reconciliation design.

## Alerts and dashboards

Use a reconciliation dashboard grouped by run, report scope, source snapshot and policy version. Show missing IDs, extra IDs, duplicate IDs and held IDs in separate series. Track source-to-publish freshness and the last published snapshot. Page the reporting operations role on a failed publish or confirmed mismatches on an active report. Route held IDs to the product decision owner and report their age.

## Triage

1. Pause the affected publish and record its scope, previous published snapshot, source snapshot and policy version.
2. Check input completeness, duplicate keys and the policy version. Stop reconciliation if the snapshot is incomplete or the version is unrecognized.
3. Inspect the add and remove sets separately. Sample each set against frozen inputs and the applicable rules. Check that held IDs keep their baseline membership.
4. Escalate ambiguous criteria to product with representative cases and the affected scope. Ask data engineering to investigate mismatches against an approved rule.

## Rollback and replay

When the published snapshot contains an incorrect confirmed change, restore the prior validated snapshot for the affected scope using a guarded pointer swap. Confirm it is the intended baseline and skip the swap if a newer validated publish has taken its place. If downstream consumers already read the affected snapshot, route recovery through reporting operations and trace the consumer scope.

For replay, pin the input and baseline, rebuild the staged diff and verify additions, removals and held IDs. Have a peer approve the diff. Publish under a guard that checks the expected baseline is still current. Reconcile against the new published baseline and expect an empty diff for unchanged inputs.
