# Single-input factorization and Lucas stage-two coverage

Two fresh experiments timed 12 complete methods per integer. The inputs are 72–104 bits, with the width sampled uniformly. Half are uniform integers at that width. The other half are products of three independent primes of balanced widths, conditioned on the product reaching the chosen width. Each experiment contains 1,152 integers across three seeds. All methods receive a single integer and return all prime factors and multiplicities. These are single-input latencies on one arm64 host. [Protocol](../PROTOCOL.md) · [Timing harness](bench.c) · [Service implementations](service.c)

## How much can a dispatcher gain?

For each integer we measured every method six times after a warm-up. An optimistic dispatcher selects the smallest of the 12 per-input medians. A second diagnostic selects a method using the odd repetitions and evaluates it on the even ones, then reverses the roles. The latter requires prior timings of the very same integer. It quantifies repeatable differences among implementations on this corpus. Curve seeds are fixed by the input. Alternative arithmetic, intermediate checkpoints and new splitting kernels can change this result.

| Population | Fastest single policy | Fixed, µs/input | Best observed choice per input, µs | Choice evaluated on other repetitions, µs | Paired held-out speed ratio |
|---|---|---:|---:|---:|---:|
| Uniform | Four Edwards curves then MPQS | 57.71 | 40.80 | 40.93 | 1.410× |
| Three primes | YAFU's size rule then MPQS | 129.88 | 90.92 | 91.49 | 1.421× |
| Both, equal counts | Choose route using the observed small factor | 94.55 | 65.86 | 66.21 | 1.429× |

Times are arithmetic means of per-input medians. The ratio in the last column uses the fixed method on the identical held-out triples of repetitions. On the pooled data the best choice agreed across the two halves on 85.2% of inputs. A fresh-process repeat after extending the shared trace implementation reproduced the first cohort’s pooled paired speed ratio at 1.421×. [Repeat raw timings](../results/portfolio104-single-repeat.tsv) · [Repeat summary](../results/portfolio104-repeat-summary.txt)

The slowest 116 inputs consumed 46.3% of the best fixed method’s time. Among uniform numbers, the 58 slowest accounted for 52.1%. Inputs with at least four prime factors counted with multiplicity accounted for 68.8% of the total time on that uniform population. [First experiment, all raw measurements](../results/portfolio104-single.tsv) · [Selection and time concentration](../results/portfolio104-summary.txt)

The first experiment included an alternative tiny self-initializing quadratic sieve from YAFU, the multiple-polynomial quadratic sieve by Kleinjung, native FLINT and PARI, several scalar Edwards schedules, and three Lucas first attempts. Direct tiny SIQS found a proper partition on 244 of 248 eligible uniform inputs and on all 576 eligible three-prime inputs. Its mean full latency was 190.55 and 634.68 µs on those two populations. Direct KMPQS took 98.39 and 328.77 µs. The additional splitting success rate therefore needs to be valued against the cost of the attempt. The SIQS adapter resets the original RNG starting state for each call, checks a proposed partition by division, recursively finishes composite parts and invokes FLINT on a miss. All ten non-native methods include the same one-input primorial extraction through 65521. FLINT's published p+1 routine processes a batch of 1,024 primes in its first iteration even when requested B1=64, and its stage-two implementation initializes a large difference table. The matched linear trace comparison uses the same scalar double-limb arithmetic for both discriminants. [Mechanism counts and checked prime factors](../results/portfolio104-probe.tsv) · [SIQS adapter](siqs.c) · [Upstream SIQS](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/qs/cofactorize_siqs.c#L2524-L2565) · [FLINT p+1 source](https://github.com/flintlib/flint/blob/7ba1360cd9a71a7a3e226c267dd713ab30e1d410/src/fmpz_factor/factor_pp1.c)

## A coefficient search for Lucas stage two

Write V_m(x)=α^m+α^(−m), with α+α^(−1)=x. For x=2/7 one may take α=(1+4√−3)/7. At a prime p greater than 65521 its order divides H=p−χ_p(−3), which is always a multiple of 6. Set M=lcm(1,…,64) and β=α^M. First check both signs of the trace endpoint. The linear stage uses k=2,…,51 and j in {1,7,11,13}. It accumulates differences of traces indexed by 30k and j, takes a gcd per block, and replays individual terms and signs on a saturated gcd. A control in the same arithmetic uses trace 6/7 and quadratic field of square class −10. The 2/7 starting value has published experimental precedent. [Kruppa's published experiments](https://docnum.univ-lorraine.fr/public/SCD_T_2010_0054_KRUPPA.pdf) · [Williams' p+1 method](https://doi.org/10.1090/S0025-5718-1982-0658227-7) · [Implementation](torus.c)

For the extension f(t)=t²−a, the traces indexed by f(30k) and f(j) coincide modulo p when the order of β divides at least one of (30k)²−j² and (30k)²+j²−2a. Only the second expression depends on a. The training program tests the sufficient divisor H/gcd(H,M). It scores each prime once after removing stage-one and common-difference hits. It chooses the smallest maximizing coefficient from 0 through 63. The Brent–Suyama polynomial extension, the Dickson family and the 2/7 starting point are established techniques. Here the experiment tests this finite coefficient search at fixed cost and compares its full factorization time with the conventional choices. [Brent, Kruppa and Zimmermann, §8.2.4](https://maths-people.anu.edu.au/~brent/pd/rpb264.pdf) · [Published Dickson parameter convention](https://members.loria.fr/PZimmermann/papers/ecm.pdf) · [Search and verification](select_shift.py)

Training chose **a=32**. The validation generator drew 256 primes at each width from 17 to 36 bits with replacement and a different seed. The two samples shared 21 distinct primes. The table gives all-prime hit counts, including the common hits. An additional 640-prime sample used exact element orders and direct Lucas comparisons, with two distinct primes also present in either earlier sample.

| Prime sample | a=0 | a=−2 (Dickson) | a=32 |
|---|---:|---:|---:|
| Training group orders, 5,120 samples | 726 | 746 | 799 |
| Held-out group orders, 5,120 samples | 816 | 803 | 858 |
| Independent seed, exact element orders, 640 samples | 99 | 101 | 107 |

On held-out group orders, the chosen shift gained 75 prime hits and lost 33 relative to zero. Two other shifts each gained two more total hits than the frozen choice on that holdout. The entire offline program, including the exact-order and direct-trace validations, took 1.90 s and reached 26,689,536 bytes peak process resident memory in a reproducibility run. Runtime uses a compiled integer coefficient. [All coefficient scores, overlaps and digests](../results/portfolio104-shift-design.tsv)

The implementation recovers both coordinates of β in the norm-one algebra from two adjacent Lucas traces. It uses a constant second difference of the giant exponents to advance β^((30k)²−a) with two norm-one products per giant step. The regression tests compared 30,160 compiled quadratic calls across 65 shifts with an independent finite field calculation, including signed-collision recovery and the last block. The linear regression checked 576 compiled outputs. [Linear verification](check_torus.py) · [Quadratic verification](check_torus_quadratic.py)

| First attempt on the new integers | Proper splits on 272 uniform eligible residuals | Proper splits on 576 three-prime residuals | Full latency on all 1,152 inputs, µs/input |
|---|---:|---:|---:|
| Size rule + MPQS directly | — | — | 113.39 |
| Linear 2/7 trace, then size rule | 65 | 51 | 115.19 |
| Quadratic, a=0 | 65 | 58 | 116.05 |
| Dickson, a=−2 | 66 | 56 | 115.96 |
| Quadratic, a=32 | 67 | 61 | 116.31 |

All remaining factors follow the same exact completion path. The trained stage found 128 proper splits compared with 116 for linear and 123 for the unshifted quadratic. It took 2.58% longer end to end than proceeding straight to the size rule. The fastest complete policy on this pooled second experiment was again the prior small-factor-aware method at 100.01 µs/input. The input-wise selector evaluated on held-out repetitions took 69.00 µs/input, a paired ratio of 1.452×. [Independent corpus timings](../results/portfolio104-shift.tsv) · [All method and selection statistics](../results/portfolio104-shift-summary.txt) · [Checked divisor output](../results/portfolio104-shift-probe.tsv)

## A finite bound for all 65 shifts

The second experiment also permits a stronger check than comparing the observed split counts. For every prime p of the first eligible residual, compute β directly over the norm-one algebra mod p. A common difference collision covers all offsets. Otherwise a prime event for an offset a requires β^((30k)²+j²)=β^(2a) for at least one pair. Compute the union over the full 65 shifts and all prime divisors of each residual, including the stage-one endpoints. If a nontrivial factor had been returned, one of its prime divisors would have produced an event. This implication also holds with repeated primes. The analysis independently reconstructed all inputs, verified 3,092 distinct prime factors with PARI, and checked the group masks against direct Lucas traces.

On these 1,152 inputs, **243** could have any event across the entire family. There were 848 eligible multiword residuals. Only 128 inputs were eligible for the single frozen shift a=32. For an optimistic timing diagnostic, assign zero time for the *complete* factorization on every possible event, including the common setup and any remaining factors. On every miss charge the measured time of the original size-rule/MPQS policy. This grants a free choice of coefficient and free successful completion. The result is conditional on this corpus, one initial rough cofactor, these indices and stage-one exponent, and the specified work on misses.

| Population | Original size rule, µs/input | Optimistic time for all 65 shifts | Largest ratio over original size rule | Fastest measured fixed method, µs/input |
|---|---:|---:|---:|---:|
| Uniform | 91.38 | 84.20 | 1.085× | 65.13 |
| Three primes | 135.39 | 119.44 | 1.134× | 132.60 |
| Both | 113.39 | 101.82 | 1.114× | 100.01 |

For the pooled cohort the same optimistic calculation with only a=32 gives 108.17 µs/input. In a further relaxation, select the best observed per-input median among all twelve methods on each of the 909 misses, still solving every possible hit for free. The pooled floor drops to **61.96 µs**, giving **1.614×** over the fastest measured fixed policy. The corresponding ceilings are 1.603× for the uniform population and 1.592× for three-prime products. These are finite, measured-work diagnostics for this set of operations. They leave open new kernels and different workloads. [Exact coverage analysis](ceiling.py) · [All per-seed ceilings and verification results](../results/portfolio104-ceiling.tsv)

## Reproduction and measurement limits

Use the FLINT, PARI, GMP and YAFU versions and environment variables in the preceding [72–104-bit study](../batch104/README.md). In this directory run the commands below with the corresponding shared libraries on the loader path. On macOS wall time uses mach_absolute_time with 125/3 ns ticks. Median empty brackets in these runs were 0 ns for the inner wall interval and 125 ns for the outer thread CPU interval. No overhead was subtracted. For each method/input the verifier checks all prime factors and exponents on all seven calls, including warm-up. The input hashes and complete raw samples accompany each dataset. The shared tree starts at 48,793 explicitly owned bytes. The native libraries, primality verifier, both sieve contexts and allocator overhead occupy additional memory. The tiny SIQS allocator used about 295 kB at initialization in a separate measurement. The per-process cold setup, including both sieves, took about 6.5 ms in each main run. These timings describe scalar single-input latency on this host with other work present.

```sh
python3 -B select_shift.py > /tmp/asal-shift-design.tsv
sh build.sh bench /tmp/asal-portfolio
sh build.sh probe /tmp/asal-portfolio
sh build.sh shift /tmp/asal-portfolio
sh build.sh shift-probe /tmp/asal-portfolio
/tmp/asal-portfolio/bench > /tmp/asal-single.tsv
/tmp/asal-portfolio/shift > /tmp/asal-shift.tsv
awk -F '\t' '$8 ~ /^0$/ {print $4}' /tmp/asal-single.tsv | /tmp/asal-portfolio/probe > /tmp/asal-single-probe.tsv
awk -F '\t' '$8 ~ /^0$/ {print $4}' /tmp/asal-shift.tsv | /tmp/asal-portfolio/shift-probe > /tmp/asal-shift-probe.tsv
python3 -B analyze.py /tmp/asal-single.tsv
python3 -B analyze.py /tmp/asal-shift.tsv
python3 -B ceiling.py /tmp/asal-shift.tsv /tmp/asal-shift-probe.tsv --gp "$PARI_PREFIX/bin/gp"
cc -std=gnu11 -O3 -I"$YAFU_SRC/arith/limb" -I"$GMP_PREFIX/include" -c torus.c -o /tmp/asal-torus.o
python3 -B check_torus.py /tmp/asal-torus.o /tmp/asal-portfolio/ecm/limb2.o
python3 -B check_torus_quadratic.py /tmp/asal-torus.o /tmp/asal-portfolio/ecm/limb2.o --all-shifts
```
