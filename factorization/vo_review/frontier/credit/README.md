# Replacing the mean small-prime credit in the front sieve

Painting the missing first-power credits on eight labelled 130-bit inputs reduced the number of polynomials from **4,494 to 3,799**. The complete Rust/C implementation took **3.753 ms** per input against **2.727 ms** for the original scalar engine. On every input the extra work cost more than the shorter polynomial stream saved. [Frozen protocol](protocol.md) · [Per-call times](times.tsv) · [Work counts](work.tsv)

| Implementation | Mean complete time, ms | Ratio to stock | Polynomials | Candidates | Post-log survivors | Full / single-large-prime relations |
|---|---:|---:|---:|---:|---:|---:|
| Original scalar VO | 2.727 | 1.000 | 4,494 | 47,851 | 24,613 | 2,363 / 10,969 |
| Scalar VO, remove mean offset only | 2.655 | 0.973 | 5,085 | 30,470 | 20,851 | 2,611 / 9,676 |
| Centered scalar VO, actual first powers | 3.753 | 1.376 | 3,799 | 56,515 | 29,654 | 2,040 / 12,508 |
| Original default-optimization VO | 2.615 | 0.959 | 4,494 | 47,851 | 24,613 | 2,363 / 10,969 |
| Native serial msiqs | 3.400 | 1.247 | — | — | — | — |

The original first-family factor-base setup estimates the contributions below `sieve_start` from odd primes missing from the two small-prime tiles as $\sum_p 2\log_2(p)/(p-1)$. It adds 0.85 times this estimate to the parabolic initialization offset. Both experimental arms remove just this term, preserving the rounding and clipping of the resulting bins. The exact-credit arm then marks each non-tiled small odd prime $p\nmid A$ at the distinct roots of $Q(x)=2Ax^2+2Bx+C$ modulo $p$, with weight $\operatorname{round}(\log_2p)$. Updating the existing roots down to index two at each Gray transition tracks these positions throughout the family. When stripping the small factors of a selected $Q(x)$ later, subtract each new mark once, also for multiple powers. This preserves the intended downstream score for the large explicitly sieved primes. The original residual-log filter is still in use. The byte test, cap and relation policy remain active in all three scalar builds. [Rust painting routine](paint.rs) · [Pinned integration and independent checks](build.py)

An untimed audit selected zero-based polynomial ordinals 0, 1, 32 and 33 on each input and recomputed every small-prime credit from signed $Q(x)\bmod p$. The new sieve bytes agreed on all **327,680** positions. On 148,834 positions at least one missing prime contributed. For the 495 selected candidates the post-small-prime score was independently reconstructed by testing direct divisibility by every explicitly sieved prime, counting repeated roots per source policy. All matched, including the 359 candidates receiving a new credit. The production and audit builds produced identical work counters and correct factors on every input. Changes to the original C are made only in a temporary build directory. The core marking pass is scalar Rust with loop and SLP vectorization disabled.

Each of the five arms saw the same eight previously fixed products, ten times per product. The ten permutations balance arm positions and within-block predecessors. The clock includes solving, reconstruction and A4 on both factors. Every pair matched the previously proved labels. The table averages the eight medians. The paired input-bootstrap interval for the ratio of the centered method to scalar stock is **1.285–1.452**. The smaller difference for the shift-only comparator is specific to these eight inputs. Rust emits no new persistent per-position array for the timed painting implementation. The audit stores two scratch arrays outside the measurements. [Paired summaries](summary.tsv) · [Shared libraries, flags and A4 settings](../../measure/README.md)

Use the pinned VO source directory and the msiqs and A4 libraries described in the parent study. The first two commands build the variants and perform the correctness audit. The final command writes the timed rows and summary to the current study directory.

```sh
python3 run_credit.py build --source "$VO_SOURCE" --build /tmp/vo-credit
python3 run_credit.py audit --build /tmp/vo-credit --msiqs "$MSIQS_LIB"
python3 run_credit.py time --build /tmp/vo-credit --msiqs "$MSIQS_LIB" --a4 "$A4_LIB"
```
