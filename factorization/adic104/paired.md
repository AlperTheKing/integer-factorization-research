# Reusing roots from partial relations

On 132 fresh balanced semiprimes, a cached-root sieve produced 1,608 matched partial relations from 1,646 extra candidate offsets. The original time comparison favored an immediately warmed classical reference, so a second experiment used 132 different semiprimes, separate conditioning contexts, counter-free timed builds and faster modular arithmetic. The fastest active policy in the second panel averaged 248.17 µs per complete factorization. The independent classical reference averaged 245.67 µs and the patched kernel with the feature disabled averaged 235.77 µs. [First comparison](../results/adic104-paired-summary.tsv) · [Independent replication](../results/adic104-paired-replication-summary.tsv)

## Relation and algorithm

MPQS uses a polynomial satisfying A Q(x) = (Ax+B)² − kN. When the native factor base leaves a residual q in an accepted partial relation, r = |Ax+B| mod q satisfies r² ≡ kN mod q. On a later polynomial with coefficients A′, B′ and gcd(A′,q)=1, the offsets x ≡ (±r−B′)/A′ mod q satisfy q | Q′(x). This argument includes composite q. Such a q can have additional square roots. The test uses the two known classes and counts a coincident pair once. The native data provide the root as part of ordinary relation collection. The cache starts empty for each input and for each retry. Seeking partners for known large-prime relations in quadratic sieving dates to Davis, Holdridge and Simmons. Our experiment feeds these roots into the candidate threshold of an existing multiple-polynomial sieve. [Davis, Holdridge and Simmons (1985)](https://doi.org/10.1007/3-540-39757-4_18) · [Silverman (1987)](https://doi.org/10.1090/S0025-5718-1987-0866119-8) · [Lenstra and Manasse (1994)](https://infoscience.epfl.ch/server/api/core/bitstreams/490ebcc2-36fb-4a5a-80fa-6a8e6f0831fe/content)

The kernel retains the smallest distinct residuals seen by its hash table, calculates two progressions per residual and credits positions close to the native threshold. The native exact evaluator decides which promoted positions generate a relation. The placebo cyclically shifts the progressions away from the learned roots. The counters report a promoted candidate closing any exact native pair. They do not attribute it to a particular scheduling residual. The capacity counter totals original high-score bytes absent from the native candidate buffer, including truncations that could also occur without extra promotions. [Policy definitions](paired_protocol.md) · [Implementation](paired.h)

## Complete factorization on the two panels

Both panels contain two distinct balanced prime pairs per seed and width from 72 to 104 bits. A single scalar thread returns the two certified primes. Table entries average per-input medians from six runs. The first panel favors the independent reference's warm context. The replication alternates separate conditioning contexts and uses a different timed kernel without any work counters. The controls on each panel therefore matter. [First raw measurements](../results/adic104-paired-raw.tsv) · [Replication raw measurements](../results/adic104-paired-replication-raw.tsv)

| Panel and method | Time, µs | Polynomials | Additional candidates | Additional candidates closing any pair |
|---|---:|---:|---:|---:|
| Initial, patched feature disabled | 262.25 | 9,358 | 0 | 0 |
| Initial, 64 true roots, four-bit credit | 307.58 | 8,813 | 1,646 | 1,608 |
| Initial, 64 shifted roots, four-bit credit | 324.52 | 9,272 | 3,931 | 154 |
| Replication, patched feature disabled | 235.77 | 8,740 | 0 | 0 |
| Replication, 16 roots, four bits, division | 253.82 | 8,582 | 622 | 610 |
| Replication, 16 roots, four bits, reciprocal | 248.53 | 8,582 | 622 | 610 |
| Replication, eight roots, eight bits, reciprocal | 248.17 | 8,619 | 1,343 | 462 |
| Replication, 32 roots, eight bits, reciprocal | 266.56 | 8,333 | 3,726 | 1,460 |
| Replication, 32 shifted roots, eight bits, reciprocal | 284.35 | 8,677 | 7,904 | 138 |

The table's root counts refer to the number of cached residuals, each supplying up to two progressions. The independent references took 235.88 and 245.67 µs respectively. The ratio of the replication reference time to the fastest active time was 0.990×, with a pointwise paired 95% bootstrap interval of 0.981–0.998×. Its ratio against the matched disabled kernel was 0.950×. Selecting the fastest active row on the same panel makes this a descriptive comparison. Original and reciprocal 16/4 arithmetic produced identical counters on every replication input. Their time ratio was 1.021×. Across all methods on both panels every output matched both labels. On the first panel, visiting every learned-root position regardless of score caused 46 of the 132 inputs to need FLINT fallback and left 276,911 original high-score positions outside the native survivor buffer. All other policies completed without fallback. [Primary panel](../results/adic104-paired-inputs.tsv) · [Replication panel](../results/adic104-paired-replication-inputs.tsv)

The wide-kernel audit also checked that A and the absolute value of B stayed below 2⁶² before using their 64-bit representations. Rebuilding with this check reproduced all factors, multipliers, fallback flags and work counters in the 1,056 original and 1,452 replication input-method rows.

## Arithmetic, memory and reproduction

For division by q, the refined method stores m = floor((2⁶⁴−1)/q). For any machine word u, u/q − um/2⁶⁴ lies in [0,1), so the quotient from the high word of the product is either exact or one too small. A single conditional subtraction gives u mod q. The kernel caches r/A′ mod q when A′ changes and computes the two progressions by adding or subtracting the cached shift. The original and expanded caches occupy 1,544 and 2,568 bytes per kernel context respectively. Both reserve 64 entries even when a policy uses fewer. The separate audit uses an 8,192-byte mask outside the timed path. A brute-force test checked 10,081,575 score bytes in each implementation under AddressSanitizer and UndefinedBehaviorSanitizer. It covers signed coefficients, common factors, composite residuals, duplicate roots and cache admission. The replication check also exercises the signed 64-bit minimum and the largest unsigned words. [Arithmetic](paired_fast.h) · [Baseline check](../results/adic104-paired-check.txt) · [Replication check](../results/adic104-paired-replication-check.txt)

Set the library prefixes and pinned YAFU path as in the main benchmark. Run the following commands from this directory. The denominator in the timing tables always comes from the same run as its numerator. [Build prerequisites](bench.md)

```sh
out=/tmp/asal-root-feedback
mkdir -p "$out"
python3 -B ../lp104/multiplier_build.py "$YAFU_SRC" "$out/ref" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
python3 -B paired_build.py "$out/first" "$out/ref"
python3 -B paired_build.py --refined "$out/second" "$out/ref"
python3 -B bench_inputs.py --gp "$PARI_PREFIX/bin/gp" --seeds 105251 105263 > "$out/first.tsv"
python3 -B bench_inputs.py --gp "$PARI_PREFIX/bin/gp" --seeds 105277 105289 > "$out/second.tsv"
"$out/first/bench" < "$out/first.tsv" > "$out/first-raw.tsv"
"$out/second/bench" < "$out/second.tsv" > "$out/second-raw.tsv"
python3 -B paired_report.py "$out/first.tsv" "$out/first-raw.tsv"
python3 -B paired_report.py --refined "$out/second.tsv" "$out/second-raw.tsv"
cc -std=gnu11 -O2 -fsanitize=address,undefined paired_check.c paired_state.c -o "$out/check"
"$out/check"
cc -DPAIR_REFINED -std=gnu11 -O2 -fsanitize=address,undefined paired_check.c paired_state.c -o "$out/check-fast"
"$out/check-fast"
```
