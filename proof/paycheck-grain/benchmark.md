# Local paycheck-grain benchmark

I timed the grouped control and the deduction swap against a fixture of 2 paychecks and 2 deduction rows. Both cases execute SQL, fetch all rows, compare totals, compare keyed rows and verify the decision. The control accepted the expected allocation. The swap passed totals and triggered the keyed hold.

The recorded run used Python 3.13.14, SQLite 3.50.4, and Darwin arm64. SQLite reused an in-memory connection. I ran 500 warmups and measured 5,000 iterations per case in fixed order. Each timing came from `time.perf_counter_ns`. The percentiles use nearest rank after sorting the individual samples. Process CPU time for each batch includes timing-loop overhead and excludes warmups. The timed scope starts after fixture setup and ends before result serialization.

| Case | p50, µs | p95, µs | p99, µs | Batch process CPU, ms |
|---|---:|---:|---:|---:|
| Grouped control | 5.208 | 5.459 | 6.666 | 26.610 |
| Deduction swap | 6.584 | 6.875 | 7.875 | 33.532 |

```sh
python3 -B demo.py
python3 -B demo.py --benchmark --runs 5000 --warmups 500
```

This warm, fixed-order run characterizes an in-process correctness gate on a tiny fixture. The mutated query has extra joins. The timing difference reflects the combined SQL and comparison path. Production throughput, warehouse pricing, network and storage time, and SQL Server performance remain unmeasured. The [timing record](benchmark-results.json) contains the observed summaries.
