# Cost of exploiting an unmatched relation

On eight synthetic balanced 96-bit integers the positive-multiplier search needed to classify 56,257 quotient magnitudes through its first useful square-root splits. We supplied exactly those values, already computed, to two one-worker Rust implementations. Every verdict agreed. The original positive-multiplier TIFA service took **2.179 ms in total** to factor the same eight integers and check both prime factors with A4. [Measurement protocol](screen_protocol.md) · [Source and input hashes](screen_cost_pins.json)

| Work over eight integers | Time, sum of per-input medians |
|---|---:|
| Original complete native factorizations, including A4 | 2.179 ms |
| Smoothness masks only, precomputed word reciprocals | 4.594 ms |
| Smoothness masks only, GMP product/remainder tree | 8.937 ms |

Even the faster of these two classifiers spent **2.11 times the full reference time** on the auxiliary values alone. It received its batches and reciprocal constants before timing and did no sieve collection or linear algebra. The comparison concerns these two implementations on this stream. The measured burden rules out a speed claim for simply adding either one to that solver. Each block repeats the underlying work eight times, and six order-balanced blocks supply the medians. [Complete raw timings](screen_cost_times.tsv) · [Scalar methods](screen_cost.rs)

A separate recurrence cut point-generation time by a factor of 2.15. A norm-size cutoff removed 93% of smoothness checks across the signed archives, while also removing both earlier splits. The mathematical construction produces additional relations. The full comparison indicates that screening them at this frequency costs too much. [Quotient recurrence](lattice_walk.md) · [Cost of restricting the search](gate_results.md) · [Causal relation replay](norm.md)
