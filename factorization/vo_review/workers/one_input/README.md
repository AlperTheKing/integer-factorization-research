# Two collaborating workers on one labelled factorization

The native two-worker VO208 implementation finished all 18 scored products sooner than both two-worker comparators. Its mean per-product latency was 176.40 ms, against 213.29 ms for the Rust root cache and 233.60 ms for the matched msiqs implementation. The respective paired speed ratios were 1.209× (95% interval 1.187–1.232) and 1.324× (1.298–1.353). A scalar build with compiler loop and SLP vectorization disabled averaged 188.94 ms with two workers, giving 1.236× (1.212–1.263) against matched msiqs. These products also informed the choice of eight primes per family. The intervals summarize variation across the measured inputs. [Paired comparisons by width](ratios.tsv)

| Implementation | Worker count | Elapsed per product, ms | Process CPU per product, ms | Peak RSS, MiB |
|---|---:|---:|---:|---:|
| Original native VO208 | 1 | 327.32 | 327.06 | 24.42 |
| Original scalar VO208 | 1 | 351.54 | 351.25 | 24.39 |
| Cooperating native VO208 | 1 | 329.63 | 329.36 | 24.47 |
| Cooperating native VO208 | 2 | 176.40 | 342.27 | 31.70 |
| Cooperating scalar VO208 | 1 | 355.25 | 354.96 | 24.45 |
| Cooperating scalar VO208 | 2 | 188.94 | 367.58 | 31.70 |
| Rust root cache | 1 | 381.98 | 381.61 | 20.48 |
| Rust root cache | 2 | 213.29 | 395.26 | 23.53 |
| Matched msiqs | 1 | 419.59 | 419.24 | 15.27 |
| Matched msiqs | 2 | 233.60 | 430.37 | 13.80 |

The native helper gave 1.869× (1.863–1.875) against the same adapter with one worker and 1.856× (1.849–1.862) against the original native VO208. The latter comparison includes the measured serial adapter overhead. For scalar VO208, the corresponding ratios were 1.880× and 1.861×. All 540 scored calls and 180 warm-ups returned both labelled factors and passed both A4 checks. No provider reported a fallback. The host-wide CPU busy reading was available for 176 of 180 blocks with a median of 8.05% and a range of 6.47–25.43%. [Per-input medians](medians.tsv) · [Diagnostics and block resource use](blocks.tsv)

The prospective panel clocks the complete processing of the 18 balanced products at 198, 200 and 206 bits from the earlier transfer study. All implementations use the same resident Rust/GMP driver, exact product check and two A4 v2 decisions at the prime-expected 2⁻¹²⁸ target. Each generated prime label was independently proved with FLINT. Scheduler-side checks inspect the returned pairs after the per-request clock. Each seed/width/provider/worker/rotation block warms a fresh resident process on one disjoint product and then processes its three formal products in an independently shuffled order. The entire block, including initialization, warm-up, three scored requests and termination, is also timed. [Frozen protocol](../protocol.md) · [Fixtures and independent label verification](../../family_order/transfer/README.md)

The pristine VO208 eight-prime reference comes from the prior transfer study. The new family adapter is measured with one worker and with its collaborating helper, using the same one-exterior bound in both cases. The two measured compiler modes share inputs, compiler front end and arithmetic settings. The scalar mode additionally disables loop and SLP vectorization. The pinned earlier Rust root cache and the prior matched batch msiqs reference also run at one and two workers on a single product. The msiqs comparator was added to the scheduler before any single-input timings. The within-adapter contrasts compare the extra worker after controlling for changes to the source. The separate comparisons to the pristine one-worker builds charge any fixed adapter overhead. A failed parameter trial pays for a stock retry within the clock. All service diagnostics are preserved per block, and labelled endpoints, exit codes and both A4 decisions are checked. [Build and provider digests](timing_pins.json) · [Raw block receipts](receipts.jsonl.gz) · [Every valid call](calls.tsv.gz)

For each implementation, summarize the per-input median of three formal elapsed times, then average those medians over the 18 products or over the six products at one width. The CPU measure includes work on both threads. Peak resident memory is the maximum high-water mark across the relevant full process blocks. Paired ratio intervals are 2.5% and 97.5% percentiles from 5,000 samples of whole inputs stratified by width and generation seed (three with replacement per stratum). A reference/candidate ratio above one favors the candidate. This measures single-input latency on an Apple Silicon machine. [Paired ratios](ratios.tsv) · [CPU and memory](summary.tsv) · [Per-input medians](medians.tsv) · [Block receipts](blocks.tsv)

Recompute the published summary with `python3 -B interpret.py` from this directory. To rerun timings, build the current fixture-only providers using [build.py](build.py), restore the [prior transfer providers](../../family_order/transfer/README.md), then run `python3 -B measure.py`. Provider roots are configurable with `FAMILY_BUILDS`, `FAMILY_TRANSFER_BUILD` and `FAMILY_WORKERS_BUILD`.

Host utilization was available for 176 of 180 blocks. Four empty final fields in the block table preserve the missing host samples. All 180 blocks reported elapsed time, child peak memory, status and four verified factorizations. [Original process records](blocks.tsv)
