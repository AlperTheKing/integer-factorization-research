# Real cancellation of a TIFA call on the frozen confirmation panel

The one-worker deadline implementation averaged **4.286 ms** per input. Calling general-policy TIFA directly took **2.327 ms**, and calling full default VO directly took **2.893 ms**. The process-based switch took 1.842 times as long as direct TIFA. All 540 calls returned the labelled factor pair, multiplied back to the input and passed both A4 checks. [Raw calls](live.tsv.gz) · [Aggregate results](live_summary.json)

| Smaller prime, bits | TIFA finishes within the live limit | Direct TIFA, ms | Direct VO, ms | TIFA with deadline and VO fallback, ms |
|---:|---:|---:|---:|---:|
| 18 | 30 / 30 | 0.113 | 3.081 | 1.714 |
| 28 | 19 / 30 | 0.301 | 2.925 | 3.080 |
| 38 | 3 / 30 | 1.864 | 2.910 | 5.029 |
| 48 | 0 / 30 | 4.116 | 2.757 | 5.244 |
| 58 | 0 / 30 | 3.981 | 2.942 | 5.412 |
| 65 | 0 / 30 | 3.590 | 2.741 | 5.237 |

The driver used the frozen 632,541 ns limit and the same 60 confirmation products. It retained both solver libraries and a warm VO context in one macOS process, warmed each arm on the separate fixture, and interleaved three passes over the panel. The clock begins before pipe creation and `fork()`. The child announces a monotonic timestamp in a pipe and starts the full TIFA call, including exact reconstruction and both A4 checks. The deadline is relative to that timestamp, so the small initial timestamp write consumes part of the allowance. If a complete result arrives, its child-side completion timestamp must also meet the limit. For timeouts, the parent sends `SIGKILL` to any outstanding worker and synchronously reaps it before starting VO. The supervisor performs no factorization while the child works. The full clock includes child creation, result transfer, cancellation and reaping, and any complete VO fallback. Direct calls use the same retained libraries and validation in the parent. OS scheduling and core affinity were uncontrolled.

Of 180 hybrid calls, 52 finished on TIFA, 103 reached the timeout without a result packet, and 25 supplied a late result that was discarded. Worker launch through the child start timestamp averaged **1.125 ms** per call. Across the 128 fallbacks the elapsed time from the nominal deadline through cleanup averaged **0.519 ms**. Forked workers inherit warmed state through copy-on-write and start a fresh private call on every input.

For the same interleaved direct measurements, replaying the cutoff with free launch, observation and cancellation gives **2.141 ms** and 75 on-time completions. That preserves only **0.186 ms per input** to spend against direct TIFA. The observed process switch cost exceeded that margin. These measurements characterize one fork-per-input implementation on this host. The cost of a cooperative interrupt inside the TIFA library remains unmeasured. [Frozen deadline protocol](protocol.md)

From this directory, run the fixed-panel driver with the matching compiled benchmark libraries. It verifies the fixture and library digests against the confirmation run.

```sh
python3 -B live.py --tifa "$BUILD/tifa.dylib" --vo "$BUILD/vo_full_default.dylib" --a4 "$A4_LIB" --out .
```
