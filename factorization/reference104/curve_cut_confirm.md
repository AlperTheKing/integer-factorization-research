# Testing the three-curve stop on 512 new 96-bit products

Stopping TIFA's elliptic-curve search after the third curve increased mean resident factorization time from **161.271 to 170.465 µs** on a fresh 512-input panel. The speed ratio was **0.9461×** (paired 95% interval 0.9245–0.9659). Both independent generator seeds favored the retained general solver. The earlier two 32-input groups had favored the shorter search. [Initial experiment](curve_cut.md) · [512 certified products](curve_cut_confirm-inputs.tsv) · [Every timed result](curve_cut_confirm-calls.tsv.gz)

| One-thread comparison | Reference, µs | Candidate, µs | Reference / candidate (paired 95% interval) | Candidate wins |
|---|---:|---:|---:|---:|
| Retained general vs three curves | 161.271 | 170.465 | **0.9461×** (0.9245–0.9659) | 190/512 |
| Patched four-curve vs three-curve build | 168.840 | 170.465 | 0.9905× (0.9676–1.0108) | 445/512 |
| Retained general vs patched four curves | 161.271 | 168.840 | 0.9552× (0.9527–0.9575) | 50/512 |
| Retained general vs a second label calling the identical function | 161.271 | 161.290 | 0.9999× (0.9974–1.0025) | 257/512 |

Both native implementations in the second row used the same modified scheduler object. Their Rust policies differed only in returning three or four curves at 96 bits. The third row measures a material timing difference between implementations of a four-curve policy in this resident process. This limits attribution of the first row to curve count alone. The second row isolates the cap change within the patched implementation more closely. [Estimates including both seeds and each hidden factor-size class](curve_cut_confirm-summary.tsv) · [Control build and harness](curve_cut_confirm.py)

## What the fourth curve did

A separate untimed probe replayed the release's initial p−1 and curve sequence on the same products. On 227 products a split occurred before the fourth curve. Of the remaining 285, the fourth curve found the first split on **18** (6.32% of those reaching it). Two had a 20-bit factor, 11 a 26-bit factor, and five a 32-bit factor. For these 18, the patched four-curve build averaged **58.720 µs**, and the three-curve build **293.555 µs**. For the other 267 that reached the fourth curve, the two times were 299.352 and 287.076 µs. Eighteen expensive misses outweighed the larger number of smaller savings. The original two 96-bit test groups had zero first hits at the fourth curve among their 64 products. [First-hit and verified divisor for every product](curve_cut_confirm-trace.tsv) · [Original 192-product trace](curve_cut-trace.tsv)

After three failures in a curve prefix (and an unsuccessful p−1 trial), suppose the fourth curve is an option. With subsequent costs fixed, the observed comparison for a common patched implementation favors attempting it when the conditional first-hit fraction exceeds the mean missed-curve cost divided by the sum of that cost and the saving on a hit. Here those costs were 12.276 and 234.835 µs, or a threshold of **4.97%**. The measured 6.32% exceeds that threshold. This threshold is a retrospective diagnostic using the measured costs on survivors. Expected costs for new workloads can differ.

## Independent batches

| Complete factoring of 512 inputs | One worker, inputs/s | Six workers, inputs/s | Six / one |
|---|---:|---:|---:|
| Retained general | **5,612.94** | **17,737.96** | 3.160× |
| Three-curve cap | 5,564.00 | 17,663.29 | 3.175× |

The short-cap throughput relative to retained general was **0.9913×** (0.9865–0.9945) with one fresh process and **0.9958×** (0.9680–1.0145) with six. Median single-worker peak resident memory was 5.24 MiB for retained general and 5.32 MiB for the short cap. Each batch started fresh processes; the resident comparison above kept all three tested libraries loaded. Every one of the 16,384 batch factor pairs matched the certified labels with zero fallback. [Paired batch estimates](curve_cut_confirm-batch-summary.tsv) · [Elapsed times](curve_cut_confirm-batch-times.tsv) · [Per-worker output digests and peak resident memory](curve_cut_confirm-batch-shards.tsv)

## Protocol and reproduction

This follow-up chose only the 96-bit three-curve hypothesis from the earlier width and cap comparisons. Each of two seeds supplied 64 products in each of four shapes (20-, 26-, 32-bit smaller prime or two 48-bit primes). PARI certified the 1,024 input-prime labels. None of the 512 products occurred in the earlier input manifests checked by the generator. Neither prime nor generating class was visible to either solver. The resident single-thread experiment measured all four modes on every product, in all four orders of a Williams design. The design balanced positions and first-order carryover, with a separate shuffled ordering each round. Every one of 8,192 timed products returned its exact prime factors. Both shape and seed were retained within 2,000 paired input resamples. Library initialization occurred before measurement; the full factoring call includes native factorization, exact FLINT primality checks of both factors, multiplication and sorting. Both primary arms received the same grid. [Frozen resident protocol](curve_cut_confirm-freeze.json)

The batch experiment ran eight rounds of a balanced four-condition design. Each process received only the hexadecimal integers in its shard. Each method used the same input permutation and round-robin partition for a given round and worker count. The timer includes building shards, starting processes, input and output handling, factoring, in-process factor verification, collecting output and waiting for process exit. The parent audited all pairs after the timer. The batch intervals resample paired rounds on this fixed workload. [Frozen batch protocol](curve_cut_confirm-batch-freeze.json) · [Batch runner and verification](curve_cut_confirm_batch.py)

Start with the native cutpoint and wide builds from the initial experiment. The confirmation generates a scalar four-curve control using the exact scheduler object from the three-curve build. Use a new output directory. The first freeze builds all three libraries, validates the input manifest, and records their hashes; the second freezes batch conditions. The diagnostic imports the same release objects as the measured build and receives only each product. [Build prerequisite](curve_cut.md)

~~~sh
python3 -B curve_cut_confirm.py freeze "$cut_build" "$wide_build" "$grid" "$libpari" "$out"
python3 -B curve_cut_confirm_batch.py freeze "$cut_build" "$grid" "$out"
python3 -B curve_cut_confirm.py measure "$cut_build" "$wide_build" "$grid" "$libpari" "$out"
python3 -B curve_cut_confirm_batch.py measure "$cut_build" "$grid" "$out"
python3 -B curve_cut_confirm.py summary "$cut_build" "$wide_build" "$grid" "$libpari" "$out"
python3 -B curve_cut_confirm_batch.py summary "$cut_build" "$grid" "$out"
python3 -B curve_cut_trace.py "$release" "$gmp" "$out/curve_cut_confirm-inputs.tsv" "$out/curve_cut_confirm-trace.tsv"
~~~
