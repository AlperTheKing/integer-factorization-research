# Integer factorization research

On two disjoint sets of 160 products, each 256–8192 bits with small prime factors and up to two additional primes, overlapping A4 checks with residual factorization reduced average complete time from 44.91 to 41.63 µs and from 45.23 to 41.75 µs under the same two-worker cap. The previous carry extractor using the same schedule took 41.74 and 41.62 µs. The paired intervals for the extractor comparison included a tie on both sets. [Theory, independent panels and A4 validation](smooth_adaptive/README.md)

On 18 balanced 198–206-bit products, reusing per-prime inverse tables in the nine-prime SIQS polynomial families gave complete factoring times of 394.49 ms on one worker and 216.87 ms on two. The same solver with its original root initialization took 418.78/233.47 ms, standard msiqs took 434.90/238.42 ms, and balanced TIFA took 487.46/265.34 ms. Each method multiplies the returned pair and runs A4 v2 prime-first on both factors within the clock. The Rust method's peak resident memory was 20.56/23.72 MiB. On 12 new products, the same fixed method took 389.98/215.16 ms, saving 9.31%/10.34% of standard msiqs time and 6.85%/6.86% against the previous nine-prime solver. [Mathematics, measurements and separate A4 comparison](reference104/family_yield/README.md) · [Independent confirmation](reference104/family_yield/transfer_results.md)

On two independent panels of 18 balanced 198–206-bit semiprimes, incremental square detection with deferred Rust reconstruction took 420.22/233.51 ms and 423.39/232.18 ms at one/two workers, including A4 v2 on both factors. The matched batch-solver speed ratios were 1.031×/1.044× and 1.030×/1.053×. On the confirmation panel balanced TIFA took 497.00/271.56 ms and scalar Yamaquasi SIQS took 1,520.63/851.60 ms. Peak memory for deferred reconstruction and matched batch was 19.02 and 13.77 MiB at two workers. [Measured comparison, algorithm and proof](reference104/early_square/README.md)

One-large-prime signed SIQS factored 48 balanced 144–192-bit semiprimes in 84.12 ms per input with one worker and 47.47 ms with two. The matched two-large-prime method took 163.59 and 93.76 ms. Across three disjoint panels every method used A4 v2 on both factors, totaling 11,520 successful checks in 5,760 complete runs. On 20 separate sieve streams, batch gcds discarded 40,760 double-prime rows while preserving all square dependencies and all 20 checked factors. The batch classification and cycle-basis construction together took 4.10 times the native component time. [Complete comparisons, finite-stream proof and verified square certificates](reference104/two_lp/README.md)

On 80 balanced 144–192-bit semiprimes, every factoring method checked both factors with prime-first A4 v2. Across 3,120 complete requests, all 6,240 probable-prime verdicts matched independently proved labels. On the same 72–96-bit factors, two standalone A4 checks averaged 66.66 µs per pair, compared with 107.01 µs for SQFT3 and 195.57 µs for 64-round Miller–Rabin. An exact residual cache changed complete signed-sieve latency from 72.26 to 72.16 ms on one worker and from 41.02 to 40.58 ms on two. A geometry-dependent threshold increased latency. [Paired measurements, factor checks and sieve analysis](reference104/sieve_norm/README.md)

On two independent mixtures of balanced and asymmetric 144-, 168- and 192-bit semiprimes, a bounded elliptic-curve search followed by a signed quadratic sieve improved on general TIFA. In the 144-input confirmation, a Rust dispatcher using a fitted curve order averaged 64.53 ms against 71.55 ms on one thread, and 36.04 ms against 39.57 ms on two. Reordering and pruning the levels accounted for a 1.016× and 1.018× speed ratio over their natural order. The bare signed sieve was faster on balanced numbers. [Frozen policies, comparison groups and data](reference104/wide_prefix/README.md)

The 144–192-bit comparison transfers a signed quarter-moment multiplier rule into mainline msiqs. On 36 sign-selected balanced inputs it averaged 90.22 ms on one thread versus 95.24 ms for the fastest fixed control, signed quarter-moment TIFA. On 24 asymmetric inputs general TIFA averaged 73.41 ms and the transferred rule 87.16 ms. Two A4 v2 calls on the returned factors cost 72.97 µs averaged across all 120 examples. [Comparison, A4 validation and checked inputs](reference104/mainline_moment/README.md)

A signed quadratic sieve at 132–192 bits averaged 46.66 ms versus 53.04 ms for mainline msiqs on sign-selected balanced products. Unfiltered balanced products averaged 37.37 and 36.94 ms respectively. A second experiment jointly changed the real-size and small-prime scores and measured both single-worker and two-worker performance. [Complete experiments and bounds](reference104/wider_sign/README.md)

A quadratic-sieve multiplier chosen from either sign reduced complete single-worker time by 10.3% and 21.0% on two independent 48-product samples whose modulus favored the negative sign. On the unfiltered balanced samples the reductions were 1.8% and 4.5%. Each complete request sends both factors through A4 v2. [Matched controls, parallel results, proof and benchmark data](reference104/dyadic_family/README.md)

An unrestricted dependency census found factors in the early sieve intervals of all sixteen balanced 120-bit inputs across two panels. The measured native setup, earliest productive fills and A4 checks give a 5.15× optimistic ratio on the original eight. [Exact arithmetic, scalar controls and parallel matrix measurements](reference104/mirror_interval/README.md)

The current A4 factor-checking drivers accept recovered factors at a configurable output guarantee. The default uses the released high-confidence A4 v2 decision, with an explicit option for an exact proof. [Benchmarks, supported populations and usage](reference104/pairproof/README.md)

The modified TIFA implementation cut the mean per-input median from 220.498 to 198.517 µs in a matched balanced-input comparison on 132 new semiprimes. [Implementation, holdout and worker throughput](tifa104/README.md)

The theory review compares the mathematical mechanisms, identifies the conditions for a tenfold improvement, and gives exact bounds for several candidates on the public inputs. [Methods, proofs and comparison](theory.md)

A classical elliptic curve coefficient exposed a factor in exact small examples, including one where all integer translations failed and a quadratic extension succeeded. On 132 balanced 72–104-bit semiprimes, an input-only rule selected a curve with the required two reduction types in every case. Computing the exact coefficient at these sizes remains open in this experiment. Forty fast folded substitutes yielded zero factors. [Coefficient, coverage, counterexamples and Rust checks](hasse104/README.md)

Computing just one class-polynomial value and taking its exact cube root where available reduced the average time from 585.920 ms to 118.633 ms on 16 selected small semiprimes. On 132 balanced 72–104-bit inputs the first 1,024 leading coefficients of our form scan already took longer on average than complete MPQS. [Measurements and limits](hasse104/scalar_bench.md)

These benchmarks compare complete integer factorization methods on repeated small queries, individual machine-word inputs, and multiprecision inputs with known small prime factors. The initial measurements ran on an arm64 host with other workloads active and load averages around 16. Differences below 10% were unresolved in those runs. [Experiment protocol](PROTOCOL.md)

On 132 new balanced semiprimes generated after fixing the Rust implementation, scalar Rust MPQS averaged 1,695.65 µs per factorization and the established scalar C MPQS averaged 289.50 µs. Within the Rust implementation, six workers sieving one input reduced its mean latency from 1,677.63 to 896.96 µs in the parallelism experiment. Spreading independent inputs across 18 workers reduced the complete 132-input batch time from 221.18 to 21.82 ms. [Rust results and reproduction](rust104/README.md) · [Replication](rust104/replication_summary.tsv)

A residue rule for selecting elliptic-curve twists visited both twists at one or both unknown prime factors on 65 of 66 diagnostic inputs. It split one input at a first-stage bound of 128. On 132 fresh 72–104-bit semiprimes the complete rule followed by MPQS took 274.367 µs at that bound, versus 231.721 µs for direct classical MPQS. [Group counts, complete times and reproduction](twist104/README.md)

Sharing modular roots across several denominators in MPQS took 248.88 µs per complete factorization in the fastest such configuration on 132 new balanced 72–104-bit semiprimes. The same online collector using only the ordinary denominator took 241.85 µs. On 66 separate inputs, ordering the shared positions by increasing norm found a factor on 15 within the four-polynomial budget. The ordinary sieve found one on 25 at the same per-input position budgets. [Complete timings and exact position counts](homogeneous104/README.md)

Pooling MPQS relations from different multipliers produced verified mixed-family dependencies on balanced 72–104-bit semiprimes. On 132 new inputs, the fastest pooled schedule averaged 295.33 µs per complete factorization versus 267.56 µs with pooling disabled in the same build. On 66 other inputs we certified the minimum physical position count over all prefix allocations among four recorded multipliers. In every case a single multiplier attained the minimum. Choosing it perfectly saved a pooled factor of 1.066 in positions over the classical first choice. [Complete timings, allocation minima and square witnesses](multimult104/README.md)

A native MPQS extension admitted relations containing two large primes on 132 new balanced 72–104-bit semiprimes. Its fastest new configuration took 261.13 µs per input, versus 254.88 µs with the extension disabled in the same build. On 66 separate inputs, completely factoring 5,995,467 lattice values offline identified the first useful square dependency even with unrestricted prime supports. Native setup, polynomial generation and ordinary sieving through those stops alone consumed about one fifth of the time for complete classical MPQS. [Service, exact witnesses and measured limits](allrelations104/README.md)

The self-initializing quadratic sieve (SIQS) with odd B split all 132 previously published test products. Its primality precheck causes an early miss on a published 96-bit strong pseudoprime. At matched coordinates, its polynomial gives the same square congruences as the parity-restricted MPQS sieve. On 33 public inputs the median paired time ratio was 19.66 in favor of classical native MPQS over the SIQS implementation with its sieve and trial division in C. [Implementation and paired timings](independent/neon_native/README.md) · [Parity-restricted MPQS](window104/stride.md) · [Zhang’s strong pseudoprimes](https://doi.org/10.1090/S0025-5718-07-01977-1)

Four new panels (528 distinct balanced 72–104-bit semiprimes) tested shorter root-guided intervals, deferred complementary passes, and compressing the sieve into arithmetic progressions with guaranteed powers of two. Keeping favourable progressions reduced marking work substantially but increased the number of polynomials. On the progression replication, a hybrid took 257.66 µs versus 251.40 µs for direct classical MPQS. [Complete comparisons and exact coverage](window104/README.md)

On 396 distinct balanced 72–104-bit semiprimes, prime-power scoring and reuse of roots from partial relations did not yield a tenfold speedup. In a matched build the fastest prime-power setting took 242.56 µs versus 243.86 µs with scoring disabled (1.005×, paired 95% interval 0.997–1.014×). The strongest fixed-family diagnostic gave the sieve each input’s earliest usable stopping index for free and omitted all work after sieving. Its setup, polynomial generation and unchanged sieve still cost 83.67 µs against 233.74 µs for complete classical MPQS, an optimistic ratio of 2.79× on those inputs. [Complete timings, enumeration and measured limits](adic104/README.md)

A signed exponent search can split ordinary semiprimes without a nearby factor sum. On 66 fresh 72–104-bit products a base-2 grid at dimension 2,048 split 22, while classical prime pairing split 24. Geometric polynomial evaluation cut complete grid time from 6,788 to 2,130 µs, versus 242 µs for direct classical-scored MPQS. Exact signed counts on 462 ordinary products show that, even if both tested groups were free and every miss cost only its measured direct MPQS time, with smoothness bound 1,024 a common dimension of 352,116 is necessary to reach 10×. [Collision searches, timings, population bounds and exact thresholds](collision104/README.md)

A periodic Fermat sieve reduced complete time 1.80× over its two-period predecessor on 66 constructed 72–104-bit semiprimes with larger factor-sum offsets. In a matched comparison on the same numbers the published Hittmeir–Shanks filtered interval search led at 15.02 µs, versus 18.64 µs for the new sieve and 245.59 µs for direct MPQS. On the 66 ordinary balanced products MPQS led these two searches at 245.58 µs. A separate population bound shows that the long window can contain the true factor sum for at most 0.2737% of independently drawn 52-bit primes conditioned on a distinct pair with a 104-bit product. [Benchmarks, population bounds and reproduction](hyper104/README.md)

Direct classical-scored MPQS averaged 244.658 µs per complete factorization on 330 balanced 72–104-bit synthetic semiprimes. Adding half-integer continued-fraction rows directly to the live sieve's matrix reduced total sieve polynomials from 24,297 to 9,958 against the same online solver, but increased elapsed time to 1,337.876 µs at the largest prefix. The shortest positive prefix took 308.881 µs. The reference also led on the separate replication panel and in each of four width strata. A separate interval experiment increased early factors from 29 to 42 on 264 products using a half-integer basis. [Live comparison and mathematical results](cfrac104/README.md)

A signed search combining four binary quadratic forms split 30 of 192 balanced 72–104-bit semiprimes before fallback. Trying the same generators separately at the same smoothness bound split three. The combined search took 2,872 µs per complete factorization versus 243 µs for its matched direct quadratic sieve. A single-generator continuation split 28 of the same inputs, including four the combined search missed. Even free answers on all 34 distinct successes would yield only 1.088× with measured sieve costs on misses in these cohorts. [Mathematical search, timings and witnesses](forms104/README.md)

Two new cohorts of 288 synthetic integers tested whether selecting a different multiplier speeds up the scalar Kleinjung sieve. On balanced 72–104-bit two-prime products the quarter-moment score took 221.032 and 288.891 µs per complete factorization, versus 252.247 and 324.599 µs for the original. The published Pomerance score already achieved 225.630 and 289.789 µs. The extra speed ratio of the quarter moment over the published score was 1.021× and 1.003×, with the second paired interval crossing equality. Across the equally weighted uniform, three-prime and two-prime mixture, width-based ECM followed by MPQS with the classical score had the fastest measured means in both cohorts. A separate exact count on 198 products showed that even the best eligible multiplier chosen in hindsight could reduce sieve positions by at most 1.294× for these schedules. [Multiplier study and mathematical limits](lp104/README.md) · [Paired full-service comparisons](results/lp104-service-pairs.tsv)

Two fresh 288-integer cohorts tested relation generation using Hittmeir’s Smooth Subsum Search and three native variants. On balanced 72–104-bit two-prime products, direct Kleinjung MPQS averaged 250.740 and 270.021 µs per input. The fastest new variant took 263.675 and 286.435 µs. In a follow-up on the first 96 such products, an expanded search considered 81 progressions and almost four million candidate occurrences. Exact signed linear algebra found a factor-producing square congruence on all 25 inputs of 72–80 bits, on seven of 26 at 81–88 bits and on none of the 45 above 88 bits. The timed collector realized seven of the possible 32 splits. [Method, evidence, and reproduction](subsum104/README.md) · [Per-class counts and cost model](results/subsum104-roots-evidence.tsv)

Two fresh 1,152-integer studies tested additional elliptic-curve symmetries against ordinary stage two, Brent–Suyama square indices, and complete ECM/MPQS services. On the second cohort, the best of ten CM paths took 296.21 µs/input and the fastest measured fixed service took 191.59 µs/input. The two figures were 295.61 and 191.25 µs on the same-input repeat. On 384 balanced two-prime products, direct Kleinjung MPQS averaged 273.71–274.21 µs. The union of all ten CM front ends split just two of those products. Even granting instant complete answers on those two inputs and charging the fastest measured method on each other input in hindsight gives only 1.042× over direct MPQS on the primary run. An independent replay of the sieve found the first linear dependency after 91.16% of its polynomial batches across the 384 calls. [Matched methods, mathematical implications, and reproduction](cm104/README.md) · [Measured split audit](results/cm104-isogeny-hits.txt)

On two additional 72–104-bit single-input corpora, we measured 12 complete methods separately on each integer. Selecting a method using other timing repetitions of the very same input gave an optimistic 1.43–1.45× over the fastest fixed policy on the pooled workloads. A trained offset of a Lucas stage-two polynomial raised held-out prime coverage and returned 128 proper initial splits among 848 eligible residuals. It cost 116.31 µs/input to finish the second corpus, against 113.39 µs for its bare ECM/MPQS fallback. Even completely free solutions on every input reachable by any of the 65 tested offsets would give only 1.114× over that fallback on the measured corpus if misses keep the same cost. Even granting a separate hindsight choice among all 12 methods on each miss gives 1.614× over the fastest fixed method on that cohort. [Single-input methods, coverage proof and reproduction](portfolio104/README.md) · [Per-seed coverage diagnostics](results/portfolio104-ceiling.tsv)

On 72–104-bit inputs we evaluated batch small-factor removal, a Buchstab factor-size model, scalar Edwards ECM and Kleinjung MPQS. Three fixed-width studies and one mixed-width holdout checked complete factorizations on 8,448 input observations. On the 50:50 weighting of uniform and balanced three-prime inputs a rule using the presence of a small factor gave 118.72 µs/input, or 111.72 in a fresh-process repeat. The fastest fixed specialized control, Edwards default followed by MPQS, took 124.23 and 120.82 µs (1.046× and 1.081× the candidate time). PARI took 5.04× and 5.22× the candidate time. The 50:50 weighting is synthetic. On the three-prime population alone, the Edwards default control led. The repeated measurements also revealed substantial host variation in one panel. [72–104-bit report and reproduction](batch104/README.md) · [Holdout](results/batch104-mixed.tsv) · [Repeat](results/batch104-mixed-repeat.tsv)

The 40–56-bit full-factorization comparison includes FLINT, PARI, two scalar YAFU elliptic-curve routines and three policies combining a precomputed product of small primes with Brent and Edwards ECM. On fresh uniformly mixed widths of 40–56 bits, the product-first policy took 1.626–1.645 µs/input. The ratio of the best fixed-method time to its time was 1.069–1.116 across the three seeds. Its closest competing routing rule led on one seed. For three-prime products of the same widths, the standalone Edwards policy was fastest. The three experiments in this series independently checked full factorizations on 122,880 input observations. [40–56-bit report and reproduction](word56/README.md) · [Mixed-width timings](results/word56-mix.tsv)

## Repeated queries below 2²⁴

After removing 2, 3, and 5, write the remaining w > 1 as cP with P its largest prime factor. Cache the ID of c in one 16-bit cell for each residue coprime to 30. A small dictionary stores the sorted factorization of c and its inverse modulo 2³². Multiplying w by that inverse in uint32 arithmetic recovers the ordinary quotient P exactly. The procedure writes the full factor list including multiplicities.

The possible nontrivial c are exactly those satisfying gcd(c,30) = 1 and c · P⁺(c) < 2²⁴. Necessity follows from P ≥ P⁺(c); sufficiency follows by taking w = c · P⁺(c). This gives a bijection with numbers in the wheel whose largest prime factor occurs at least twice. That number-theoretic class is classical. It gives 9,130 dictionary entries here including 1, containing a total of 25,153 small prime factors with multiplicity. We have no priority claim for the data structure. [Ivić–Pomerance](https://math.dartmouth.edu/~carlp/paper48.pdf) · [Banks–Luca–Shparlinski](https://www.labmath.uqam.ca/~annales/volumes/29-2/PDF/131-145.pdf)

Every one of the 16,777,215 legal positive inputs passed independent verification under each of four methods. Outputs were checked for prime factors, multiplicities, ordering and complete reconstruction. The three classical baselines recover factors by exact division using smallest-prime-factor (SPF) tables for odd numbers or for residues coprime to 30. The 8-bit wheel table stores a prime index modulo 255 and resolves index collisions by exact divisibility. [Full-domain verification](results/verify24.txt) · [Shared SPF kernels](word24/factor24.c) · [Dictionary implementation](word24/cofactor.c)

| Input panel | Dictionary, ns/query | Fastest SPF, ns/query | FLINT, ns/query |
|---|---:|---:|---:|
| Uniform positive | 34.90 / 39.25 | 37.28 / 38.03 | 77.47 / 68.60 |
| Prime | 12.10 / 12.02 | 13.31 / 9.05 | 89.26 / 93.51 |
| Balanced two-factor | 19.68 / 9.93 | 14.73 / 11.28 | 286.39 / 299.52 |

Each pair reports independently seeded panels in the order 240011 / 240029; each cell is a median over nine passes on the same panel. The dictionary uses 9,071,194 bytes after construction, peaks at 10,385,986 bytes and took 42.6–43.7 ms to initialize. The compact SPF table uses 4,480,692 bytes and took 23.3–24.7 ms. In the balanced panel, the dictionary is 14.5–30.2× faster than the general FLINT routine at warm throughput. Against the fastest precomputed SPF it loses the first run and wins the second. A fresh one-off input also pays the setup time. The repeated-query experiment gives no evidence of a general 10× gain. [First run](results/word24-240011.tsv) · [Replication](results/word24-240029.tsv)

## Full uint32 range with small helper tables

All methods run on the same two synthetic cohorts. Uniform inputs cover all nonzero words. The balanced cohort consists of products of two 16-bit primes conditioned on a 32-bit product. The generic candidate removes small factors, checks primality and dispatches a residual known to be semiprime to a bounded Hart search followed by exact trial division. A second method shares that front end and substitutes classical Fermat search with a mod-256 square filter. Both work independently on each integer and use FLINT's exact word primality function. The complete five-method executable initializes 131,212 bytes of explicit helper tables. These are per-process setup costs, additional to internal library data. [Hart’s method](https://doi.org/10.1017/S1446788712000146) · [FLINT word factorization](https://flintlib.org/doc/algorithms/number-theory/factoring-word.html)

| Input panel | Hart hybrid, ns/input | Fermat hybrid, ns/input | FLINT, ns/input |
|---|---:|---:|---:|
| Uniform uint32 | 237.95 / 234.53 | 476.56 / 462.74 | **193.69 / 189.39** |
| Balanced 32-bit products | 2,125.52 / 2,103.49 | **432.07 / 434.24** | 3,056.09 / 2,952.79 |

The ratios of FLINT time to classical Fermat time on balanced products are 7.07 and 6.80. The different order on uniform uint32 inputs shows why both panels matter. These are two fresh seeds after the initial four-method pilot; 32,768 inputs per cohort/seed, seven rotated repetitions. The independent trial oracle agreed on all 131,072 panel observations. [Raw first run](results/word32-320031.csv) · [Replication](results/word32-320047.csv) · [Verification](results/verify32-five.txt) · [Source](word32/pilot.c)

### Reusing small-prime checks

The next experiment uses the small-prime scan for both factor extraction and the following primality check. Eight divisibility results can be collected before removing their prime powers because division by one prime leaves divisibility by the others unchanged. A scalar control uses the same primes through 149 and the same exact trial finish. A third variant uses the grouped scan with the previous Fermat finish. Standard FLINT already skips redundant work after its own scan through 311. All eight methods receive the integer alone. [Three variants](word32/blocked.h) · [FLINT word algorithms](https://flintlib.org/doc/algorithms/number-theory/factoring-word.html)

| Input panel | Scalar + trial | Grouped + trial | Grouped + Fermat | Previous Fermat | General FLINT |
|---|---:|---:|---:|---:|---:|
| Uniform uint32 | 162.28 / 157.91 | 163.12 / 157.79 | 365.74 / 377.75 | 379.68 / 390.01 | 163.86 / 171.88 |
| Balanced 32-bit products | 2588.84 / 2413.24 | 2610.73 / 2456.27 | 373.98 / 374.92 | 354.06 / 358.00 | 2611.72 / 2637.90 |

Cells are median elapsed nanoseconds per complete factorization for seeds 320071 / 320089. Each method got 256 warm-up inputs before each of eight timed passes. The scalar and grouped trial variants switch places on uniform inputs, within 1% of each other on both runs. Their best observed advantage over general FLINT is 1.01–1.09× across the two seeds. On balanced products the original mod-256 Fermat algorithm still wins, 7.37–7.38× over general FLINT and only 1.05–1.06× over the other Fermat implementation. Both processes report 0.149 ms common initialization and 131,212 bytes of explicit tables. Independent exact trial verified all eight methods on all 262,144 benchmark inputs. No new general-factorization speed record follows from this comparison. [Raw first run](results/word32-front-320071.csv) · [Replication](results/word32-front-320089.csv) · [Verification](results/verify32-front.txt)

## Multiprecision inputs with a declared smoothness bound

Here each input has exactly 256, 1024 or 2048 bits and all its prime factors are at most 997. For each input the generator samples with replacement either from all 168 eligible primes or from a fresh, randomly chosen eight-prime subset. It retries products that overshoot the required bit length. Factoring methods receive only the number and the global bound. The eight primes and the constructed factorization stay with the verifier. Every output contains all 168 exponents and must agree entry by entry. These populations model smooth integers.

For related work, Bernstein gives a batch algorithm for the largest smooth divisor. That output alone does not expose the full prime-exponent vector timed here. [Bernstein, How to find smooth parts of integers](https://cr.yp.to/factorization/smoothparts-20040510.pdf)

The first GMP method groups distinct odd primes into maximal products fitting one word. One multiword remainder per group identifies which primes divide the current residual. The method removes their complete prime powers and checks that the residual ends at one. The baselines include plain GMP extraction, FLINT trial-range, FLINT trial and general FLINT factorization. [Primary timing run](results/smooth-997.tsv) · [FLINT factoring API](https://flintlib.org/doc/fmpz_factor.html)

The second candidate uses a word-sized product of prime cubes. For each p in the block, N and its remainder r agree modulo p³. If p³ does not divide r, the exponent of p in N is exactly the exponent in r, including zero. When p³ divides r, exact extraction recovers the full exponent. All remaining prime powers determined from that word can be removed in a single exact division since their product divides the block modulus. This reasoning remains valid when another prime in the same block has already been removed, by coprimality.

| Bits | Generation pool | Cube-block µs/input | Best other method, µs/input |
|---:|---|---:|---|
| 256 | 168 primes | 1.94 / 1.94 | FLINT trial-range, 1.80 / 1.89 |
| 256 | 8 primes | 2.02 / 2.03 | GMP word-block, 1.57 / 1.58 |
| 1024 | 168 primes | **6.68 / 6.54** | FLINT trial-range, 9.98 / 9.91 |
| 1024 | 8 primes | 5.76 / 5.83 | GMP word-block, 4.83 / 4.94 |
| 2048 | 168 primes | **24.73 / 22.80** | FLINT trial-range, 29.54 / 25.39 |
| 2048 | 8 primes | 11.40 / 10.42 | GMP word-block, 10.14 / 10.22 |

Each cell contains the median elapsed time on two fresh seeds, 997061 / 997083. Every one of the six methods produced the constructor's exact exponent vector on all 1,152 inputs, both before timing and during all six rotations. The cube-block method wins both 1024-bit, 168-prime runs by 1.49–1.52× over the fastest alternative tested. It wins the corresponding 2048-bit runs by 1.11–1.19× and loses on the eight-prime generation pool. The program uses 77 odd-prime cube blocks compared to 24 products of first powers. These constants and the bound 997 are specific to this experiment. The main open question from the pilot is whether a single rule chosen from information available at run time can reduce the cost at both low and high prime multiplicities. [Full six-method run](results/smooth-valuation.tsv) · [Source](smooth/pilot.c)

## Exact small-prime extraction with a residual

This follow-up measures 11 single-threaded methods on 2,592 generated inputs. Every method writes the 168 exponents for primes up to 997 and the remaining cofactor. The broad and sparse smooth populations give full prime factorizations. The uniform population measures only removal of small prime factors. The verifier independently strips prime powers, reconstructs the original integer, checks that the cofactor is coprime to the primorial, and checks the constructor's exponents for both smooth populations. The common output was checked after warm-up and after every timed pass. FLINT's bounded factor routines received preconstructed native inputs. The timed adapter recovers any omitted cofactor. Two more FLINT baselines use its precomputed multiple-modulus kernel on primes or prime cubes. [Harness](smooth/stage.c) · [FLINT modular reduction](https://flintlib.org/doc/mpn_extras/multi_crt.html)

The square-block method precomputes word-radix powers modulo products of prime squares, accumulating a scaled remainder in two words. The residue detects which primes divide the input twice. For those primes, larger precomputed powers recover more copies. The other candidate groups active primes into word moduli and strips up to 1, 2, 4 and then progressively more copies. For odd block modulus M, input N and word radix B, it computes Q and C with MQ = N + C Bᴸ, where N and Q are smaller than Bᴸ. Hence D = gcd(C,M) = gcd(N,M). Multiplying Q by M/D and taking its low L words gives exactly N/D. The implementation obtains D by decoding the capped prime exponents in C. Its matched control uses the same groups with ordinary GMP remainder and exact division. Low-to-high division and scaled exact remainders are established GMP techniques. Bernstein gives prior algorithms for finding small factors and extracting exponents over a known coprime basis. Priority for this particular combination is unestablished. [Square-block source](smooth/limb.c) · [Carry source](smooth/support.c) · [GMP Algorithms, Exact Remainder](https://gmplib.org/gmp-man-6.3.0.pdf) · [Bernstein on small factors](https://cr-yp-to.viacache.net/papers/sf-20020923-retypeset20220327.pdf) · [Bernstein on coprime bases](https://doi.org/10.1016/j.jalgor.2004.04.009)

| Bits | Population | Fastest measured | µs/input | Second-fastest / winner | Fastest FLINT variant / winner |
|---:|---|---|---:|---:|---:|
| 256 | Broad smooth | Square blocks | 0.531–0.708 | 1.13–1.27× | 1.13–1.27× |
| 256 | Sparse smooth | Square blocks | 0.656–0.698 | 1.03–1.07× | 1.70–1.71× |
| 256 | Uniform, small factors | Square blocks | 0.333–0.396 | 1.11–1.18× | 1.16–1.18× |
| 1024 | Broad smooth | Square blocks | 2.312–2.448 | 1.14–1.26× | 1.63–1.71× |
| 1024 | Sparse smooth | Carry | 1.354–1.500 | 1.60–1.84× | 2.47–2.91× |
| 1024 | Uniform, small factors | Square blocks | 0.500–0.510 | 1.27–1.35× | 1.48–1.55× |
| 2048 | Broad smooth | Square blocks | 5.073–5.302 | 1.01–1.06× | 4.03–4.39× |
| 2048 | Sparse smooth | Carry | 2.875–2.885 | 1.58–1.66× | 2.75–2.78× |
| 2048 | Uniform, small factors | Square blocks | 0.844–1.083 | 1.22–1.59× | 1.35–1.68× |

Each range spans three seeds. Ratios pair medians on the same seed. The winning method stayed the same across all three seeds of each row for both elapsed and thread CPU time. These are warm timings on one arm64 machine. The smallest separation, 1.008× on one 2048-bit broad panel, is too small to support a reliable speed advantage. On uniform 2048-bit inputs replacing ordinary remainder with carry within the same support method increased time by roughly 6%. Choosing a winner after seeing the input class gives no measured performance for a single dispatcher. [All 297 rows and individual repetitions](results/smooth-support.tsv)

On this build the shared GMP block and prime setup took 10 µs. Additional setup took 11 µs for the GCD tree, 187 µs for the square blocks, 6 µs for both support modes together and 65 µs for both FLINT modular tables together. Setup-only static writable storage plus the measured incremental allocator footprint was 9,728 + 1,584 bytes for the tree, 141,800 + 2,688 for square blocks, 41,680 + 0 for support and 8,160 + 90,960 for both FLINT modular tables together. These figures exclude caller buffers, query-time scratch growth, code and library-wide caches. For a fresh batch, charge the applicable setup cost once. The square-block implementation therefore spends materially more memory and startup time than the carry implementation. Both use 64-bit GMP limbs. [Allocator probe](smooth/setup_space.c)

The separate carry regression suite exercises all integers through 8192, word boundaries, prescribed terminal carries, exponent saturation, mixed cofactors and in-place output. Both optimized and ASan/UBSan builds passed 44,656 calls on 11,164 test inputs. [Independent test](smooth/support_test.c)

## Relevant literature

- Word arithmetic and shared factor tables have a long history. Gries and Misra discuss reuse of complete cofactor lists. Hartman and Sorenson address the separate task of factoring a full interval with sublinear working storage. [Gries–Misra, §5](https://www.cs.cornell.edu/gries/TechReports/77-313.pdf) · [Hartman–Sorenson](https://arxiv.org/abs/2406.09150)
- Lenstra’s elliptic-curve method has an expected cost driven by the size of a factor. The general number field sieve is a different comparison for large unstructured composites, with a heuristic complexity analysis. The later experiments below 105 bits measured specific ECM implementations. GNFS has not been timed here. [Lenstra](https://annals.math.princeton.edu/1987/126-3/p09) · [Buhler–Lenstra–Pomerance](https://pub.math.leidenuniv.nl/~lenstrahw/PUBLICATIONS/1993e/art.pdf)
- Deterministic worst-case bit complexity is a separate objective from wall-clock throughput. Harvey and Hittmeir give an exponent-one-fifth bound with logarithmic improvements. Stănică’s 4 November 2026 preprint reports a further secondary-factor improvement. These are theoretical reference points; their proofs and practical performance have not been independently assessed here. [Harvey–Hittmeir](https://arxiv.org/abs/2105.11105) · [Stănică, preprint](https://arxiv.org/abs/2611.06580)

## Reproduce

Compiler for the 24-bit runs was Apple clang 21.0.0, arm64, with -O3 -flto -DNDEBUG. The 32-bit executable used -O3. The FLINT installation was 3.7.0-dev, upstream revision 7ba1360cd9a71a7a3e226c267dd713ab30e1d410. With FLINT, GMP and MPFR available to pkg-config:

```sh
make -C word24 CFLAGS="-std=c11 -O3 -flto -DNDEBUG"
word24/build/verify
word24/build/bench --count 65536 --seed 240011
word24/build/bench --count 65536 --seed 240029
cc -std=c11 -O3 word32/pilot.c $(pkg-config --cflags --libs flint) -lm -o /tmp/word32-pilot
/tmp/word32-pilot sanity
/tmp/word32-pilot verify 32768 320031
/tmp/word32-pilot verify 32768 320047
/tmp/word32-pilot bench 32768 7 320031
/tmp/word32-pilot bench 32768 7 320047
cc -std=c11 -O3 -DWORD32_BLOCKED word32/pilot.c $(pkg-config --cflags --libs flint) -lm -o /tmp/word32-front
/tmp/word32-front sanity
/tmp/word32-front verify 65536 320071
/tmp/word32-front verify 65536 320089
/tmp/word32-front bench 65536 8 320071
/tmp/word32-front bench 65536 8 320089
cc -std=c11 -O3 smooth/pilot.c $(pkg-config --cflags --libs flint gmp) -o /tmp/smooth-pilot
/tmp/smooth-pilot --count 96 --seed 997061 --seed 997083
cc -std=c11 -O3 smooth/stage.c smooth/tree.c smooth/limb.c smooth/support.c smooth/multimod.c $(pkg-config --cflags --libs flint gmp) -o /tmp/smooth-stage
/tmp/smooth-stage --count 96 --seed 997111 --seed 997139 --seed 997163
cc -std=c11 -O3 smooth/support_test.c smooth/support.c $(pkg-config --cflags --libs gmp) -o /tmp/smooth-support-test
/tmp/smooth-support-test
```

If pkg-config is unavailable, word24 accepts FLINT_CFLAGS and FLINT_LIBS as make variables. The benchmark prints its FLINT version when that comparator is enabled.
