# Choosing the first divisor in complete integer factorization

A small-prime gcd can contain both the multiplier that exposes a large perfect power and primes belonging to its base. Their multiplicities distinguish them. Let $P$ be the product of all primes through 65,535, and let $d=\gcd(n,P)$. The integer $c=d/\gcd(d,n/d)$ contains exactly the small primes that occur once in $n$. The scalar Rust search returns $c$ when it is a proper divisor.

If $1<d<n$ and $c=1$, all the primes of $d$ repeat. Write $n=d^m r$ with $m$ maximal. The search tries to find a bounded divisor $x$ of $r$ such that $r/x=y^m$. On success $n/x=(dy)^m$ exactly. An unsuccessful search keeps the proper divisor $d$. When the primorial supplies no useful divisor, the existing bounded modular search runs on $n$; a miss falls back to two stock Pollard–Brent attempts of 8,192 iterations. For $n=s(pq)^k$ with prime $s$ in the 21–27-bit range, a small prime $p$ and prime $q$ above the 28-bit search bound, $d=p$ and $m=k$. On the sampled degrees the smaller input $s q^k$ has exactly one bounded proper divisor, $s$. A small repeated base prime in the original integer can otherwise lead the complete solver to factor a much larger remaining operand. [Proof, assumptions and counterexamples](proof.md) · [Scalar Rust](dispatch.rs) · [Earlier modular schedules](../power_sequence/README.md)

The complete-service timer includes input parsing, the exact-power screen, the first-divisor search, all remaining factorization, prime-first A4 v2 on each distinct returned factor and exact product reconstruction. Each implementation receives only the input integer. Independent primality labels and exponents verify every final answer. The Rust code targets a generic CPU with vectorization disabled. Native GMP, FLINT and PARI are shared across the corresponding arms. The primorial has 11,760 significant bytes. Setup, memory, single-number latency and the throughput of independent inputs are recorded separately. [Frozen roster](comparison.md) · [A4 release](https://github.com/AlperTheKing/fast-primality/tree/c2f7a3f89502dad6950535a50326cb00618bf7d9/speedup/anchor4/v2) · [Native checks](driver_check.json)

## Why test ordinary integers separately?

For a uniformly drawn 192-bit integer, the probability of **any** representation $n=s b^k$ with $1\le s<2^{28}$ and $b,k\ge2$ is at most $2.51\times10^{-25}$. At 204 bits the bound is $3.91\times10^{-27}$. These are upper bounds over all bases, exponents and small multipliers. An improvement on ordinary integers would have to be explained by its operation on those inputs, such as an incidental small divisor or a better backend. Frequency alone gives a bound on expected savings only when request cost is capped. [Counting proof and integer-arithmetic checks](density.md)

## Experiment design

I and J each contain 64 scored integers and 32 warm-ups across eight equally weighted populations. They include ordinary uniform numbers, rough uniform numbers, squarefree products, structured inputs with a small repeated prime, and multipliers beyond the search bound. The pure uniform inputs include even integers and primes. The rough distribution conditions only on coprimality to the primes through 97; two of its four widths fall below the driver's 192-bit gate. Raw timing and all negative results are retained. [Population definitions](protocol.md) · [Input audit](input_audit.json)

The matched alternatives include returning a raw primorial gcd, extracting its entire smooth part, a second stock Brent call on the smaller residual, the older structural schedule with either Brent budget, ECM and direct PARI. The conventional smooth-part control transfers every occurrence of the bounded primes to one coprime component before returning it. Bernstein studied smooth-part extraction on batches; the single-input classical control here uses repeated gcd and exact division. A supplementary trial uses full FLINT and bounded smooth-factor FLINT followed by completion on the same driver. [Classical comparators](controls.rs) · [Bernstein on smooth parts](https://cr.yp.to/factorization/smoothparts-20040510.pdf) · [FLINT’s factoring methods](https://flintlib.org/doc/fmpz_factor/index.html) · [Supplementary comparison](flint_protocol.md)

## Contribution of the individual steps

| One-worker mean complete latency, ms | I, 64 inputs | J, 64 inputs |
|---|---:|---:|
| New residual search | **51.277** | **50.530** |
| Singleton split, no search on the smaller integer | 51.462 | 50.653 |
| Earlier modular schedule with wide Brent on a miss | 51.671 | 50.784 |
| Matched stock Brent search on the smaller integer | 54.263 | 52.202 |
| Wide Brent alone | 55.512 | 53.536 |
| Earlier modular schedule with its original short Brent fallback | 58.376 | 72.881 |

The new policy had the shortest observed mean of the eleven resident arms for the prespecified eight-family mixture. Its ratios against wide Brent were **1.083×** (paired 95% interval 1.056–1.132) and **1.059×** (1.034–1.118). Its advantages over the closest ablation, skipping the smaller-operand search, were **1.004× and 1.002×**. The larger improvements over the preceding release come mostly from spending more on the Brent fallback when the multiplier is outside the modular search bound. The archived E/F first-divisor records predicted the direction of that change before I/J timing. [I estimates](i_summary.tsv) · [J estimates](j_summary.tsv) · [I comparisons](i_ratios.tsv) · [J comparisons](j_ratios.tsv) · [Historical prediction and calibration](wide_projection.md)

On the inverse-small family, the new path recovered the true multiplier on all **16 of 16** scored integers. After removing all copies of the small repeated prime the average operand shrank from 2,639 to 1,932 bits on I and from 1,945 to 1,422 bits on J. Complete times were **0.157 and 0.175 ms**, against **1.733 and 0.643 ms** for the previous release. The paired ratios were 11.05× (10.06–12.29) and 3.67× (0.77–7.40), with eight cases per panel. On the mixed-small family the conventional singleton calculation already identified the small multiplier. A pure large-base input generally pays the added primorial check while using the same earlier wheel algorithm. [Branch counts from independently known multiplicities](route_counts.tsv) · [Actual first divisors and exact-power quotients](power_quotients.tsv)

The supplementary FLINT comparison used two fixed integers per family per panel. All 288 requests completed before the two-second deadline and matched their complete vectors and 3,375 A4 checks. On I, request latency averaged 41.83 ms for the residual method, 93.12 ms for direct FLINT, and 69.19 ms for smooth-factor FLINT. On J, the corresponding means were 90.08, 78.18 and 69.88 ms. The relative ranking changed with the sampled numbers. Across four genuinely uniform inputs, direct FLINT averaged 39.25 ms against 64.23 ms for residual search with PARI completion. [I full-library comparison](flint_i_summary.tsv) · [J full-library comparison](flint_j_summary.tsv)

For the mixed parallel subset, granting a second worker on a single number changed primary mean latency from 51.96 to 51.67 ms on I and from 74.68 to 74.71 ms on J. Using four independent workers on a queue raised throughput from 20.75 to 47.43 numbers/s and from 11.66 to 21.15 numbers/s. The four-process sums of individual peak RSS were 57.03 and 56.34 MiB. [I single-number](i_parallel_summary.tsv) · [J single-number](j_parallel_summary.tsv) · [I throughput](i_queue_summary.tsv) · [J throughput](j_queue_summary.tsv)

## Uniform integers without planted factors

K and L each contain 32 scored integers drawn uniformly from their four fixed-width intervals of 192, 196, 200 and 204 bits. Both samples were frozen before obtaining their factors. The residual method averaged 95.024 and 69.836 ms, against 94.606 and 69.817 ms for wide Brent with the same completion backend. Finishing the factorization after the initial split accounted for **99.71% and 99.79%** of the residual method’s time. On the same inputs, stock single-thread TIFA with general settings reduced complete request times from 94.802 and 69.854 ms for direct PARI to **27.209 and 9.014 ms**. Adding the new residual stage before TIFA gave **27.251 and 9.002 ms**. The corresponding stock/hybrid confidence intervals both included a tie. All 768 four-arm requests finished and their final factors triggered 4,224 A4 checks. [Unconditional population and phase analysis](ordinary_results.md) · [Paired TIFA control and backend test](tifa_results.md)

In a separate seven-method comparison on those same integers, each method received the same time budget, ran in the same randomized rotations and returned the complete factorization. Times below are arithmetic means of the three-run median for each input. All 1,344 requests returned the independent reference factor vectors, including 7,392 final A4 decisions. [K measurements](ordinary_flint_k_summary.tsv) · [L measurements](ordinary_flint_l_summary.tsv) · [Protocol and timer boundaries](ordinary_flint_protocol.md)

| Complete single-thread request, ms | K, 32 integers | L, 32 integers |
|---|---:|---:|
| Stock TIFA | **26.980** | **9.004** |
| Stock FLINT | 73.375 | 48.981 |
| FLINT smooth-factor search followed by full FLINT | 86.111 | 47.404 |
| Rust power screen followed by FLINT | 73.205 | 49.089 |
| Residual search followed by FLINT | 83.539 | 49.100 |
| Stock PARI | 93.675 | 69.684 |
| Residual search followed by PARI | 93.656 | 69.862 |

Stock TIFA had the shortest mean in both panels. A cheap initial divisor can change how much work the full solver performs. One 204-bit input accounted for about 329 ms of the 331 ms total excess native time of residual→FLINT over power screen→FLINT across K's 32 input medians. The residual probe itself took about 0.012 ms on that input. [K observations](ordinary_flint_k_calls.tsv.gz) · [Paired K estimates](ordinary_flint_k_ratios.tsv) · [Paired L estimates](ordinary_flint_l_ratios.tsv)

How much could a selector gain by choosing among the four conventional programs? Giving it every timing in advance and zero selection cost reduces the pooled mean from 17.992 to 16.874 ms, a **1.066×** speedup. TIFA won on 50 inputs, FLINT on four, smooth-factor FLINT on one and PARI on nine. This retrospective ceiling applies only to choosing one of those four fixed programs for each of the 64 inputs. [Panel results](backend_selection.tsv) · [Calculation from the raw timings](backend_selection.py)

A separate matched diagnostic found that 29 of the 64 integers entered TIFA's self-initializing quadratic sieve (SIQS). Those calls accounted for **77.55%** of total native request time. Montgomery ECM curve schedules used 15.04%, schedule initialization 6.38% and final A4 checks 0.54%. Halving the time of the entire SIQS stage with unchanged routes and other costs would imply a **1.63×** speedup on this sample. The share of time and the projection apply to the complete SIQS call. [Exclusive stage budgets, calibration and raw observations](tifa_profile.md)

## Reproduction

Build the pinned native driver, A4, and the earlier Rust modular schedule using the [previous study](../power_sequence/README.md#reproduction). The release records macOS arm64 paths, binary digests, compiler options and library versions. A new host should preserve the historical release and create new measurements in its own checkout. The main controls and population checks run from this directory:

~~~sh
python3 -B build.py
python3 -B controls_build.py
python3 -B inputs.py generate
python3 -B inputs.py check
python3 -B check.py
python3 -B driver_check.py
python3 -B bench.py freeze
python3 -B bench.py latency i j
python3 -B results.py latency i j
python3 -B routes.py
python3 -B bench.py parallel i j
python3 -B bench.py queue i j
python3 -B results.py parallel i j
~~~

Separate manifests bind both FLINT experiments, the fresh ordinary draws and the native TIFA comparison. The reported paired intervals use the generated input numbers as resampling units. Repetitions of the same number measure execution variability. [I/J native manifest](pins.json) · [Fresh uniform protocol](ordinary_protocol.md) · [TIFA comparison](tifa_protocol.md) · [Common-clock FLINT and TIFA benchmark](ordinary_flint_protocol.md)
