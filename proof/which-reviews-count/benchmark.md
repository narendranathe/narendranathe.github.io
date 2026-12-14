# Synthetic membership benchmark

## Reproduce the run

Recorded with Python 3.13.14. Run the commands from this directory. The script uses the standard library.

```sh
PYTHONHASHSEED=0 python3 demo.py
PYTHONHASHSEED=0 python3 demo.py --groups 10000
```

Each group has five invented reviews, with two confirmed inclusions, one confirmed exclusion and two held IDs. The fixture covers a missing review, an extra review, a confirmed review already present and one held review on each side of the original membership boundary. The script checks exact sets, duplicate and unknown-status rejection, and idempotent replay.

## Method and results

A local Darwin arm64 process running Python 3.13.14 built each input before timing. Each run used 20 warmups and 200 timed calls. The timer covers in-memory reconciliation and construction of its return value. It excludes input generation, assertions and printing. p50 is the median, and p95 and p99 are nearest-rank percentiles.

| Invented reviews | p50 (ms) | p95 (ms) | p99 (ms) |
|---:|---:|---:|---:|
| 10,000 | 1.242 | 1.319 | 1.373 |
| 50,000 | 7.265 | 7.425 | 7.572 |

The default run produced this output.

```text
before = mock-00000-extra, mock-00000-held-in, mock-00000-kept
added = mock-00000-missing
removed = mock-00000-extra
held = mock-00000-held-in, mock-00000-held-out
after = mock-00000-held-in, mock-00000-kept, mock-00000-missing
Assertions passed, including replay, duplicate rejection, and unknown-status rejection.
rows=10000 repeats=200 distribution={'exclude': 2000, 'include': 4000, 'hold': 4000}
p50_ms=1.242 p95_ms=1.319 p99_ms=1.373
```

The benchmark covers one local process with a regular synthetic input distribution. It leaves storage, warehouse execution, network transfer, concurrency, and report publication outside the measured interval.
