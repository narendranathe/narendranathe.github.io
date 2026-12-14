# Rehearse a partial reload

*Proposed procedure. Use only the synthetic fixture here. Real restore authority and operating thresholds belong to the service owner.*

## Signals and first response

| Alert | Dashboard field to inspect | Action |
|---|---|---|
| Capacity warning or full log | Free space, growth during the last wave and remaining maintenance time | Stop scheduling. Ask database operations to assess capacity and log retention. |
| Incomplete batch | Manifest boundary, expected keys, staged keys and completion marker | Keep the candidate private. Investigate the difference at the same source boundary. |
| Stale changes after handoff | Last committed source position and first new record visible to a report reader | Escalate to the capture owner. Track read access and change propagation separately. |

## Decide whether to resume

1. Preserve the failure record and identify the workloads sharing the constrained resource. Record the last verified view, the retry set and the rollback reserve.
2. Ask IT to confirm sufficient capacity. If the source boundary expired, the last safe restore time passed or scope is uncertain, stop and escalate to the service owner. Never treat the historical storage intervention as routine remediation.
3. Compare each staged batch with the manifest. Skip completed matches. Reject a changed replay. Rebuild the incomplete batch in isolation and compare both keys and values.
4. Keep the old view available until the entire manifest passes. If abandoning a candidate, discard only that private candidate. After a real promotion, coordinate restoration and account for subsequent writes before any switch back.
5. Confirm read access, then verify that incremental capture resumes from the agreed position. Keep the recovery open until a new source change reaches the reader.

## Exercise

Run `python3 demo.py`. Expect three PASS lines. The west batch receives an interruption, a deliberately misallocated retry and a valid retry. The other batches execute once. Run `python3 demo.py --benchmark` to time the full rehearsal. No service connections or cleanup are required.
