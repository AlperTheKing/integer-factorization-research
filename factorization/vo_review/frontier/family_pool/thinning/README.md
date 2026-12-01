# Withholding a fraction of exterior primes from the common pool

With four workers and all eligible rows, sharing half the exterior labels gave a productive dependency in **256 of 256** fixture/mask combinations. The median delay was **16.5 polynomial ticks**, the maximum 36. None reached the first fully pooled tick. Using the smaller set of originally stored rows, the same half-sharing rule yielded **zero of 256** productive results before the archive ended. Full sharing gave productive results for all eight inputs in each row policy.

| Row policy | Workers | Local-only successes | Half shared, successes / median extra ticks | Three quarters shared | Seven eighths shared |
|---|---:|---:|---:|---:|---:|
| Stored | 2 | 0/8 | 0/256 / — | 0/256 / — | 5/256 / 0 |
| Stored | 4 | 0/8 | 0/256 / — | 0/256 / — | 2/256 / 0 |
| All eligible | 2 | 8/8 | 256/256 / 17 | 256/256 / 8 | 256/256 / 5 |
| All eligible | 4 | 0/8 | 256/256 / 16.5 | 256/256 / 7 | 256/256 / 3 |

The original traces stop when the stock solver finds its first factor. Under the stored-row policy the fully pooled tick is usually at or near the end, leaving little or no opportunity to recover from a missed early dependence. Under the all-eligible policy the first pooled tick generally comes earlier in the same trace, leaving later rows available for recovery. A separate implementation retaining explicit worker/prime columns in the original matrix agreed on all 199 checked interior-mask cases, including all seven stored-row successes.

This replay examines the eight archived 130-bit products. A worker keeps all of its archived relations. For each exterior prime, workers either pool all partial relations carrying that label or pair them only within their own worker. Both kinds of matched rows, and all full rows, enter the common factor-base parity system. One tick releases one complete polynomial from each worker with any polynomials remaining. Round-robin assignment of complete families and their local order agree with the [fully pooled calculation](../cuts.tsv).

A partial relation here has exactly one exterior prime with exponent one. For each permitted matching bucket, keep its first row as an anchor and XOR every subsequent row with it. These differences form a basis of the even-cardinality row selections from that bucket. This proves that the projected parity system detects every productive dependency compatible with the mask. The CRT signature comes from the independently known factor labels. It serves as an offline test for the existence of a productive dependency at each tick.

For each seed from 0 through 31 and exterior prime `p`, take the top three bits of SHA-256 of the ASCII string `vo-archive-thinning-v1/{seed}/{p}`, substituting decimal integers. Bins below 4, 6 and 7 give nested nominal retention fractions of 1/2, 3/4 and 7/8. A prime always has the same bin across workers, inputs and row policies for a given seed. Full sharing and local-only matching each use one deterministic mask per input. Increasing the sharing fraction can only enlarge the space of available dependencies. The program checks this monotonicity for every seed and matches both endpoints to their previously recorded ticks.

A blank productive tick means the archived trace ended before the replay found a split. Excess ticks are reported only for successes, relative to that input's first fully pooled tick. The mask repetitions reuse fixed inputs and shared label hashes. Completion counts describe these specific fixtures and hash masks. The experiment measures polynomial release ticks and does not measure communication bytes, parallel latency or the cost of generating the rows. [Aggregated counts](summary.tsv) · [Per-input, per-mask observations](calls.tsv.gz)

Run `python3 -B replay.py` in this directory. The verifier reconstructs the original integer relation identities before replaying the schedules.
