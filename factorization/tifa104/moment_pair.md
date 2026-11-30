# Comparing the two highest-scoring SIQS multipliers

TIFA's ordinary Knuth–Schroeppel score selected a multiplier from 41 admissible values on each of 200 fresh 100–104-bit balanced semiprimes. A scalar Rust comparator reranked its top two by their finite-factor-base moment. The new selection changed 31 multipliers. With selection cost included, general-input factorization took 0.16% less time on panel A and 0.16% more on panel B. Both paired confidence intervals include equality. The predeclared condition for multicore testing required a clear improvement on each panel and was unmet. The existing combined implementation remains the preferred default. [Freeze](moment_pair-freeze.json) · [Paired results](moment_pair-summary.tsv)

| Panel | API hint | Stock TIFA, µs | Existing combined, µs | With comparator, µs | Combined / comparator, paired 95% interval |
|---|---|---:|---:|---:|---:|
| A | General | 488.151 | 453.592 | 452.858 | 1.00162 (0.99205–1.01207) |
| B | General | 473.664 | 438.075 | 438.797 | 0.99835 (0.99044–1.00625) |
| A | Balanced | 435.889 | 399.206 | 398.767 | 1.00110 (0.99084–1.01218) |
| B | Balanced | 421.195 | 384.095 | 386.328 | 0.99422 (0.98512–1.00356) |

The two disjoint panels have 20 inputs per bit width and differ from the exploratory fixed-multiplier set. Six orders permuted the three single-thread service arms at each hint. Each cell reports the mean of per-input wall-time medians. The percentile intervals use 4,000 paired resamples within bit widths. The general hint passes only the integer to TIFA's ordinary random-input API. Balanced uses its prior on factor sizes. Every one of the 7,200 timed calls returned both PARI-certified factors with zero external fallbacks. These figures apply to the tested 100–104-bit inputs and scalar build. [Panel A](moment_pair-a-inputs.tsv) · [Panel B](moment_pair-b-inputs.tsv) · [Individual observations](moment_pair-cases.tsv.gz) · [Runs](moment_pair-runs.tsv)

## Selection rule and cost

After native KS scoring, retain the two highest scores. Equal native scores use the earlier multiplier in ascending order. For each finalist, estimate the benefit of small prime powers with the quarter moment. Start the log-score at $-\log(k)/8$. For each prime in the actual ordered SIQS factor base, add $\log \mathbb E[p^{v_p(x^2-kn)/4}]$ for uniform $x$ in the $p$-adic integers. This local statistic is a model for choosing a productive sieve polynomial. A larger value implies neither more usable relations on a particular finite interval nor a shorter complete factorization.

For odd $p$, write $a=p^{1/4}$. A split prime contributes a moment of $1+2(a-1)/(p-a)$ from the two roots and their lifts. A prime dividing the squarefree multiplier contributes $1+(a-1)/p$ when $p$ is coprime to $n$. Inert primes do not occupy a slot. The exact comparator stops after the same number of admitted odd primes as the native base, with one slot reserved for 2. Set $a=2^{1/4}$ for the following local moments.

| $kn\bmod 8$ | Moment at 2 |
|---|---|
| 1 | $(1+a^3/(2-a))/2$ |
| 5 | $(1+a^2)/2$ |
| 3 or 7 | $(1+a)/2$ |

Half of the 2-adic inputs have even $x$ and contribute 1. Among odd inputs the valuation is 1 for residue 3 or 7, exactly 2 for residue 5, and for residue 1 starts at 3 with successive tail probabilities halving. This accounts for all four admissible classes.

The implementation uses the ordinary selector's first 299 odd-prime characters, two class masks per prime, precomputed log weights, scalar word reduction and quadratic-residue bitsets for the remaining primes. It retains the ordinary choice outside the targeted bit widths, on an incomplete table, or if a scanned prime divides the input. An independent Python implementation using Euler's criterion recovered all 200 native leaders, all runners-up, both finite scores within $10^{-12}$ and every final selection. All four 2-adic input classes occurred. The normal command-line check passed 132 panel inputs, 14 API controls and five invalid arguments. All 20 upstream native tests passed. [Rust comparator](moment_pair.rs) · [Build and native integration](moment_pair_build.py) · [Study and independent verification](moment_pair_study.py) · [Per-input selection ledger](moment_pair-oracle.tsv)

With the general hint, 17 panel-A multipliers switched and saved 23.16 µs on average over those 17 inputs. On the 83 unchanged inputs, the comparator arm took 3.86 µs longer on average. Panel B had 14 switches, saving 4.81 µs over those 14, while the other 86 took 1.62 µs longer. These are descriptive differences between complete matched calls, including timing variation. They explain why the prospective test showed little net gain. The read-only tables total 509,336 bytes in the compiled arm64 object. Across four fresh processes per arm, median maximum resident memory for combined and comparator was 5.164 and 5.258 MiB under the general hint and 4.023 and 4.227 MiB under the balanced hint. [Memory readings](moment_pair-rss.tsv)

## Reproduction

Use the configured stock TIFA 0.5.2 build, the existing combined archive, both matched drivers, dependency prefixes, the trained grid and the relocated PARI library. Choose a fresh output directory and result prefix.

~~~sh
python3 -B moment_pair_build.py "$stock" "$combined" "$drivers" "$gmp" "$flint" "$mpfr" "$build"
for step in freeze measure memory summary oracle; do
    python3 -B moment_pair_study.py "$step" "$build" "$grid/siqs.tuning" "$pari" "$prefix" || exit
done
python3 -B fast_check.py "$build/tifa-fast"
python3 -B upstream_tests.py "$stock" "$build/libtifa-pair.a" "$gmp"
~~~
