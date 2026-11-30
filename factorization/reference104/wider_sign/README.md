# Signed quadratic sieves at 132–192 bits

On 64 generated balanced semiprimes whose input-only score favored a negative multiplier, the signed quadratic sieve averaged **46.66 ms** for a complete single-worker factorization. The fastest existing fixed control on those inputs, mainline msiqs, averaged **53.04 ms**. With two workers the signed service took **26.36 ms**, against **29.87 ms** for positive, balanced-hint TIFA. The same rule selected a negative sign on 93 of 960 background products. The five tested widths were 132, 144, 160, 176 and 192 bits. [Sampling protocol](protocol.md) · [Background counts](prevalence.tsv) · [Full timings](calls.tsv.gz)

## Which inputs benefit?

Times include parsing, the complete search, both A4 v2 decisions at the 128-bit target, exact product validation and converting the factors to hexadecimal. For the two balanced classes the signed candidate uses the balanced TIFA hint throughout. For the asymmetric class both the candidate and its matched control use the general TIFA interface. Each entry is a mean of input medians over three rotations. The comparator is the fastest existing fixed service across that entire class and worker cap in the main experiment. [Service-level results, coverage and CPU time](summary.tsv) · [Ratios and stratified paired intervals by seed and width](ratios.tsv)

| Sample | Inputs | Workers | Signed (ms) | Fastest existing control (ms) | Control / signed |
|---|---:|---:|---:|---|---:|
| Balanced, score selects negative | 64 | 1 | 46.66 | msiqs, 53.04 | 1.137 |
| Balanced, score selects negative | 64 | 2 | 26.36 | Balanced TIFA, 29.87 | 1.133 |
| Balanced, unfiltered | 88 | 1 | 37.37 | msiqs, 36.94 | 0.989 |
| Balanced, unfiltered | 88 | 2 | 21.28 | Balanced TIFA, 21.69 | 1.019 |
| Smaller factor has one third of the bits | 32 | 1 | 34.07 | General TIFA, 33.93 | 0.996 |
| Smaller factor has one third of the bits | 32 | 2 | 19.16 | General TIFA, 19.16 | 1.000 |

For the two single-worker negative-selected panels considered separately, speed ratios against msiqs were 1.179 and 1.096. The second panel's paired 95% interval included one. At 192 bits, msiqs led the unfiltered balanced group on one worker at 221.2 ms against 236.9 ms for the signed sieve. On the eight negative-selected products at that width the signed sieve averaged 232.1 ms, msiqs 266.9 ms. The larger widths have just four ordinary and four selected balanced cases per seed. The pooled timing means inherit these sample sizes and the much higher cost of the larger inputs. [Inputs and both factors](inputs.tsv) · [All implementations by width](summary.tsv)

The roster includes general and balanced TIFA, stock TIFA, mainline msiqs, both the general and direct quadratic sieve interfaces of FLINT, and single-thread PARI. The direct FLINT call checks its input preconditions within the timer. msiqs uses one native worker at both process budgets because its parallel option requires a third coordinating thread. Both TIFA and FLINT take the two-worker setting. Use the bundled dependency hashes and build recipes to reproduce this scalar arm64 macOS comparison. System GMP supplies its own arithmetic kernels. [Measured runner](runner.md) · [Dependency hashes](runner-build.json) · [FLINT direct and general interfaces](https://flintlib.org/doc/qsieve/index.html) · [PARI factoring algorithms](https://pari.math.u-bordeaux.fr/faq)

The searches run in warmed processes. The single-worker, signed balanced provider's median block peak was 8.20 MiB, versus 8.34 MiB for its positive control and 5.80 MiB for msiqs. The observed median host busy fraction was 7.1%, with a range of 5.4–15.3% in the main experiment. Timings describe this shared machine and the generated input populations. [Per-block memory, utilization and return codes](blocks.tsv)

## Arithmetic and verification

The signed sieve preserves the original modulus throughout dependency and gcd recovery. The width extension keeps the earlier logarithmic score, candidate set, scale and geometric penalty fixed. Both sign choices change which primes split and how the sieve polynomial's size varies over its interval. The native arithmetic uses GMP for the modulus and the signed discriminant. One QA fixture at 192 bits exercised a 193-bit radicand, and a different one returned a single prime factor of 152 bits. [Signed geometry](../dyadic_family/sign_geometry.md) · [Native provider and root checks](providers.md) · [Classical self-initializing quadratic sieve](https://math.dartmouth.edu/~carlp/implementing.pdf)

The main benchmark returned the exact labeled pair in all 10,488 timed calls. Each search receives only the hexadecimal modulus. Independent PARI proofs establish the reference labels for every measured and screened number. The Rust service calls A4 on both outputs and accepts its prime or probable-prime verdict. Deliberately supplying a composite cofactor with the correct product exercises the rejection path. [Runner checks](runner-check.json) · [Full list of screened inputs](screened.tsv.gz) · [Archive checker](archive_check.py)

## A fractional-moment score

A second selector gives more weight to the tail of the small-prime divisibility distribution. The same exponent, one quarter, determines how the real size of a polynomial varies across the sieve interval. Maximizing the two real integrals gives coefficient scales 1.555366 and 2.680781 and a negative-sign penalty of 1.208032. An exact prime-power expectation gives the finite-prime weights. Among 384 separate background products the quarter-moment rule and the logarithmic rule chose different signed multipliers 96 times, including 30 changes of sign. [Derivation](moment.md) · [Prospective protocol](moment_protocol.md) · [Background counts](moment-frequency.tsv)

The new samples used balanced factors at 132, 160 and 192 bits. On the 32 products selected for disagreement, the quarter-moment service took 74.09 ms against 83.06 ms for its logarithmic predecessor on one worker. Mainline msiqs took 75.62 ms, placing the new service within sampling uncertainty of the fastest independent scalar implementation. With two workers the moment service took 41.28 ms against 45.52 ms for its strongest measured competitor, the logarithmic service. The speed ratio was **1.103** (paired 95% interval **1.038–1.161**). Both seeds favored the moment rule in this two-worker subgroup. [Matched timings](moment-calls.tsv.gz) · [All comparisons](moment-ratios.tsv)

| New balanced products | Workers | Quarter moment (ms) | Logarithmic (ms) | msiqs (ms) |
|---|---:|---:|---:|---:|
| Unfiltered, 40 | 1 | 59.80 | 61.14 | 59.95 |
| Unfiltered, 40 | 2 | 33.53 | 34.31 | 60.02 |
| Different score choices, 32 | 1 | 74.09 | 83.06 | 75.62 |
| Different score choices, 32 | 2 | 41.28 | 45.52 | 75.40 |

On the 40 unfiltered products the two-worker ratio against the previous logarithmic service was 1.023 (1.002–1.049). The scalar comparison against msiqs was 1.002 (0.954–1.059). All 2,592 requests completed. Two additional independent scalar Rust controls, Yamaquasi SIQS and Auto, averaged 189.9 and 192.4 ms on the same unfiltered sample. The experiment used their scalar paths at both worker budgets. [Yamaquasi configuration and checks](extra_ref.md) · [Per-service costs](moment-summary.tsv) · [Native quarter-moment witnesses](moment_verification.md)

## A 192-bit hybrid on fresh inputs

In the first experiment, positive and negative sign choices appeared to favor different scalar backends at 192 bits. We fixed an input-only Rust dispatcher before generating a third panel. At this width with one worker it sends a positive logarithmic score choice to msiqs and a negative choice to signed balanced TIFA. With two workers it always calls signed balanced TIFA. All costs of checking the sign, dispatching and any repeated scoring inside the selected solver enter the timed request. [Implementation](route.md) · [Fresh sampling and comparison protocol](route_protocol.md)

On 24 unfiltered balanced products the scalar hybrid averaged **217.06 ms** versus **215.43 ms** for fixed msiqs. On 12 additional negative-selected products it averaged **225.06 ms** versus **224.57 ms** for signed balanced TIFA. On eight asymmetric products msiqs took **208.81 ms** against **222.56 ms** for the hybrid. The two-worker unfiltered comparison averaged 129.64 ms through the dispatcher and 129.59 ms through the direct signed provider. On this third panel the measured advantages of choosing different backends did not yield an overall gain from the fixed rule. [Fresh hybrid results](route_results.md) · [Coverage and memory](route_blocks.tsv) · [Paired comparisons](route_ratios.tsv)

## Can the two signs share their sieve work?

Rows from different discriminants can enter the same congruence-of-squares calculation modulo the input. For example, for $N=119$ and $u=13$, the two norms $u^2-N=2\cdot5^2$ and $u^2+N=2\cdot12^2$ have the same odd-parity prime. Combining the two gives $\gcd(169-120,119)=7$. Dropping the second row solely because its numerator matches the first would lose this factor. The rank identity for the extra mixed dependencies and a separate equal-budget census show when sharing supplies genuinely new square relations. [Proof, example and census](mixed.md)

We recorded every admitted full relation and single-large-prime partial from 32 native runs on 16 ordinary 80- and 96-bit products, and charged both streams for every sieve position they painted. Cross-sign matching at 96 bits produced nine additional factor-producing prefix pairs. Linking a prime left over in one stream with the same numerical prime in the other stream's factor base produced one more. On each of the 16 inputs the lowest total position count over all stream allocations still coincided with the better fixed sign. This result favors choosing a sign in advance for this sample. The analysis supplies the captured relations offline and measures sieve positions. [Native capture](mixed_native_capture.md) · [Partial relations, exact work counts and gcd witnesses](mixed_partial.md)

## Run a single modulus

Build the GMP-width Rust runner and the desired provider with the commands in the linked guides. The example uses the quarter-moment provider. With either worker setting the modulus splits as `2d9aedf4543ea64d9` times `32eb37247a120d53b`, and the final two output fields both equal 2, A4's probable-prime verdict. [Runner guide](runner.md) · [Signed provider guide](providers.md) · [Quarter-moment provider](moment_verification.md)

~~~sh
export A4PAIR_LIB=/path/to/liba4pair.dylib
export PAIRPROOF_REFERENCES=/path/to/qs-widersign-moment/balanced
echo 9122984f065931e0fdc169760c10dcb03 | "$RUNNER" retained1
echo 9122984f065931e0fdc169760c10dcb03 | "$RUNNER" retained2
~~~

The dataset and measurement drivers accept explicit binary and directory paths. The primary panel and prospective confirmation each have disjoint generator streams. The archived raw files use one row per checked timed response. The analysis takes within-input medians, ranks complete fixed methods for each population and resamples paired moduli within seed and width. [Primary measurement](study.py) · [Prospective measurement](moment_study.py) · [Analysis](analyze.py)

Together the transfer, quarter-moment and routing panels contain 300 distinct timed moduli and 14,400 checked requests. All returned pairs matched independently proven prime factors. The per-factor A4 false-acceptance target was $2^{-128}$ throughout. [Transfer and moment audit](archive-check.json) · [Routing audit](route_audit.json)
