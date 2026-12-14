# Timing the retry decision

*Local synthetic rehearsal*

From this directory run `python3 demo.py --benchmark`. The [saved observation](observation.txt) was collected on December 14, 2026 using Python 3.13.14 on Darwin arm64. No external service is contacted. A manifest assigns four synthetic check keys to three batches. One staged write is interrupted. An attempted repair swaps amounts, a valid replay follows, and another candidate is abandoned before release. A wrong resume position must stay blocked.

The timer uses a monotonic clock around each whole call to `rehearse()`, including fixture setup and verification. After 100 warmups it records 2,000 samples. For percentile p use the value at sorted rank ceil(p × sample count), counting from one.

| Unit | p50 | p95 | p99 |
|---|---:|---:|---:|
| Microseconds per complete rehearsal | 4.041 | 4.209 | 5.167 |

Assertions must pass before reading timing. A different machine or scheduler will give different results. The exercise measures Python collections and control flow. It cannot tell us how fast a database can restore, when a transaction log will fill, how much real downtime is safe, or what a retry costs in dollars. No billing records are used.
