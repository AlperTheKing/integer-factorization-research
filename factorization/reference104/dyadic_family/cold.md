# One request per process on the signed SIQS panels

All 480 fresh single-worker processes returned the stored PARI-certified factor pair. The common Rust runner verified their exact product and called A4 v2 on both factors inside the first request. Across the 32 sign-stratified inputs the original balanced provider took 4.998 ms from launch to exit, the adaptive signed provider 4.950 ms, and the fused selector 4.991 ms. For the timed request inside the same processes the corresponding values were 1.372, 1.333 and 1.371 ms. Fresh-process timings include dynamic loading, process initialization, request execution and teardown. The host filesystem and kernel caches were shared normally. [Complete timings](cold-numerics.tsv.gz) · [Aggregation](cold.tsv) · [Method and sample selection](cold.py)

The sample includes 16 distinct products from each of the two existing independent panels. At each of 80, 96, 120 and 128 bits, we took the two lowest-ID positive-score cases from the unconditional group and the two lowest-ID cases from the additional negative-score group. The combined mean gives positive and negative scores equal weight. For each of five passes we shuffled the complete set using a fixed seed and rotated the three arms within each case. Their total appearances in each position ranged from 53 to 54. The summary takes the median of five observations within each input and arm, then the arithmetic mean across the indicated inputs. [Original sample](signed_inputs.tsv) · [Replication sample](replication/signed_inputs.tsv)

| Score stratum | Provider | Launch to exit (ms) | First request (ms) | Peak RSS (MiB) |
|---|---|---:|---:|---:|
| Positive, 16 inputs | Original | 4.914 | 1.282 | 3.999 |
| Positive | Signed | 4.916 | 1.297 | 4.001 |
| Positive | Fused signed | 4.949 | 1.335 | 4.025 |
| Negative, 16 inputs | Original | 5.083 | 1.463 | 4.021 |
| Negative | Signed | 4.984 | 1.369 | 4.011 |
| Negative | Fused signed | 5.033 | 1.407 | 4.042 |

The sign-selected negative class varied across seeds. The original panel's signed first-request time was 0.994 times its matched control, compared with 0.883 on the replication panel. Its whole-process ratios were 0.998 and 0.963. The fused implementation's first-request ratios were 1.018 and 0.911, and its whole-process ratios were 1.005 and 0.976. Each panel supplied eight negative-class products.

The parent records monotonic wall time from immediately before `posix_spawn` through `wait4`. The child records its first request after initial setup and before printing the result. `wait4` also supplies each child's own peak resident bytes on macOS. The numerical records include both clocks, both CPU measures, output factors, order and peak memory. Launch order and elapsed timers include no artificial cold-cache operation. All three always-balanced providers receive only the same modulus and the same one-worker setting, and share the same A4 verifier. [Runner](../cofactor_strategy/engine.rs) · [A4 configuration](../pairproof/a4-build.json)

| Measured object | SHA-256 |
|---|---|
| A4 verifier | `53c214946f2b1b3b854f872bc5123cdeed857634281f3324b25f77da604f76ae` |
| Rust runner | `c9cf7cac0f28a643ec821526a026270f51ca36c29d38070dd88ba46164dce9af` |
| Original balanced | `972f2f21776d3d0a40c4b0c312778ff65c77425d7937e1eea376468cc5cf271e` |
| Signed balanced | `b1f935a7678b9a22c9652c7c06dba85b19845a50779cd8b38ff1fae87b2606b6` |
| Fused signed balanced | `74026bd4c96c612cbeb1a09e226ec53ebabae33dcef31f0139dee328c555a644` |
| Raw compressed calls | `2540d074b215593ac37dec135a5d8b42bce114fc216ca0ab6d9c40d1922e7227` |

~~~sh
python3 -B cold.py --list
python3 -B cold.py --regular /tmp/signed-balanced --fused /tmp/fused/balanced --output .
~~~
