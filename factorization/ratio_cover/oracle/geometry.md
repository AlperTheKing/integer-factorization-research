# Prospective known-width filter

At 32, 40, 48, 56 and 60 bits use both previously published panels only for a correctness replay, then two new independent 256-input prime panels obtained by the existing sampler with seeds 0x1432170358fa903b and 0x92a5c43d07f178bd. Reuse the existing fixed five 512-multiplier lists. Compare the first 128 and all 512 raw entries with the following public prefilter. Skip multipliers certified unable to hit for two equal-half-width prime factors and use the next available entry, up to the given budget and within the 512 entries. Record square-query count, number of entries inspected and input coverage, both with early exit and when auditing all entries. Do not learn any weights or modify threshold constants from the observations.

## Safe threshold

Let U=2^(w/2), the strict upper bound on q, and let p≤q with N=pq. The possible ratio q/p is in [1,U²/N). For k choose its factorization k=ab with a≤b and a as large as possible, subject to a,b having opposite parity if k is even. This is the admissible factorization whose center b/a is closest to 1. Let G be the largest cyclic gap between consecutive admissible integers at this k and N modulo 64.

If bN≥U(aU+G+2⌈√(aUG)⌉), this implies b/a>U²/N and (√(bN/U)−√(aU))²≥G. For any possible factor ratio, the lower of the sum heights of the two orientations is (√(bp)−√(aq))², minimized at the largest admissible ratio q/p on this side of b/a. At q=U it is (√(bN/U)−√(aU))². Replacing a with a smaller divisor of k and b with a larger one only increases this lower bound. Thus all sum heights are ≥G, whereas the first admitted sum has height strictly less than G (including zero height at an exact root). Skipping k loses no first-position witness under the specified factor-size promise. The threshold can be computed entirely with integers before factoring any inputs, using the ceiling to make rejection conservative. [Rust implementation](geometry.rs)

On the two new 256-input panels combined, refilling the 128-square budget from the rest of the frozen list raised 40-bit hits from 312 to 344. It used 76.0 rather than 82.5 square tests per input, while inspecting 92.2 entries instead of 82.5. For the full 512-entry list, 477 inputs split either way, and mean square tests fell from 135.1 to 104.2. At 48 bits the 128-square hit count rose from 72 to 83; at 56 bits from 14 to 17; at 60 bits from 4 to 5. At the largest width, even the full lists split only 7 of 512 new inputs. Validation checked every skipped entry from the full list against the exact divisor incidence on each input, including entries after early success. [Per-panel counts](geometry.tsv)

A deployment holding only thresholds for these lists and odd residues needs 512×32×8=131,072 bytes per width. The diagnostic verifier builds the full 8,192-multiplier table to avoid relying on a trained list. A known full-product width with unknown individual factor sizes is insufficient for the no-loss assertion: unbalanced factors can fall outside this interval. The available square tests and any complete fallback remain valid in that case.

~~~sh
rustc -O --edition=2021 -D warnings -C overflow-checks=yes geometry.rs -o /tmp/ratio-filter
/tmp/ratio-filter | diff - geometry.tsv
~~~
