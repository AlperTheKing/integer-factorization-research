# Reusing the native MPQS presieve tile

On 132 published 72–104-bit semiprimes, caching one tiny-prime tile per leading coefficient reduced single-thread elapsed factorization time by 2.67%. Mean time across inputs went from 265.473 to 258.386 µs in the same-context comparison (1.0274×). Both native kernels returned the two reference prime factors on every run. An independent diagnostic compared every byte of the scored sieve before survivor selection. All 37,015,552 bytes agreed. [Input set](../reference104/replication-inputs.tsv) · [Paired timings](native_paired.tsv) · [Score comparisons](native_qa.tsv)

## Why one tile works

At physical index $i$ and fixed displacement $d$, the native polynomial satisfies $A Q_B(i)=(A(i-d)+B)^2-kN$. Let $T$ be the product of the native odd tiny primes and $P=16T$. The kernels remove the pool of primes available to form $A$ before selecting $T$, and $A$ is odd. Hence $A$ has an inverse modulo $P$. Let $B_0$ denote the first polynomial in a group with the same $A$. Set

$$h=(B-B_0)A^{-1}\pmod{P}.$$

Then $A(i+h-d)+B_0\equiv A(i-d)+B\pmod P$. This preserves the divisibility of $Q$ by every prime of $T$, including the single-root multiplier primes. Integers equal modulo 16 have equal squares modulo 32. Dividing by odd $A$ preserves the congruence modulo 32, which determines the native power-of-two weight. Thus the tiny-prime score at $i$ for $B$ equals that at $i+h$ for $B_0$.

The kernels add two-adic weights to eight odd-score bytes at once. These additions have no inter-byte carry over this panel's bit range and default parameter tables. The upstream scaling constant is $s=128/\log(\sqrt{kN/8}\,L/2^{\mathrm{accept}})<9$ from $N\ge2^{71}$, $k\ge1$, $L\ge768$ and $\mathrm{accept}\le22$. Each prime contributes at most its rounded $s\log p$ and the two-adic contribution is at most six times the rounded $s\log 2$. Since $T<128$ contains at most three odd primes, the combined byte weight is below $9\log(128\cdot64)+(3+6)/2<86$. The subsequent segmented bias addition uses the original word boundaries in the physical sieve. [Small kernel](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/kmpqs/kmpqs1.c#L1235) · [Large kernel](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/kmpqs/kmpqs3.c#L1370) · [Native segmented fill](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/kmpqs/kmpqs_kernels.h#L219)

The implementation stores the first complete period twice with 64 extra bytes for the existing packed loads. Each subsequent polynomial in the group computes $h$ and points the native fill at that offset. Each modified native context adds 4,160 tile bytes and two 32-bit fields. The native selection of the multiplier, polynomial progression, remaining sieve writes, candidate checks and linear algebra follow their original paths for a fixed multiplier policy. [Rust phase arithmetic](native_phase.rs) · [Source transformation and build](native_build.py)

## Results

Times below are arithmetic means of the per-input median of twelve full factorizations. Both modes used the same compiled function, allocated context and classical multiplier score. Each timed call followed one untimed, verified cache-disabled factorization of the same input. The slot order alternated so each mode came first six times per input. All 6,600 warmup, conditioning and timed solves in this comparison returned both factors. The harness used the published factors to verify the result, and supplied only $N$ and the fixed size limit to the factorizer. [Paired driver](native_pair.c) · [Factor checks](native_bench.c)

| Input size | Inputs | Disabled wall µs | Cached wall µs | Wall speedup | Thread CPU speedup |
|---|---:|---:|---:|---:|---:|
| 72–96 bits | 100 | 167.690 | 161.810 | 1.0363× | 1.0362× |
| 97–104 bits | 32 | 571.047 | 560.188 | 1.0194× | 1.0197× |
| All | 132 | 265.473 | 258.386 | 1.0274× | 1.0275× |

The two 66-case seeds gave 1.0243× and 1.0306× wall speedups. A paired delta-method interval across the 132 inputs was 1.0218–1.0331× (approximate 95%). With disabled and cached times $a_i,b_i$ and $r=\bar a/\bar b$, its standard error estimate is $\operatorname{sd}(a_i-rb_i)/(\sqrt n\,\bar b)$. It describes variation among these paired cases. Independent host sessions and other CPUs would address reproducibility across machines. [All repetitions](native_paired.tsv) · [Aggregation](native_report.py)

In the separate four-way run, stock, unmodified-sieve classical, same-build disabled and cached paths averaged 316.761, 289.534, 272.193 and 266.420 µs of wall time respectively. The stock variant uses the upstream multiplier policy. The two separately compiled classical controls differed by 6.4% in their time ratio. Switching the cache within one build gave 1.0217× in that run, with a separate context for each arm. The tighter same-context result above estimates the effect of tile reuse. [Four-way timings](native_times.tsv)

The byte comparison exercised 5,794 small-kernel polynomials with 872 tile builds, and 3,831 large-kernel polynomials with 493 builds. It checked the complete live interval before candidate selection on every polynomial. The native implementation still writes each destination to populate the full interval. On an earlier 384-input diagnostic the entire sieve took 39.50% of factorization time. Even eliminating this whole measured phase while keeping the rest of that trajectory fixed would give about 1.65×. [Phase measurements](../cm104/README.md) · [Score comparisons](native_qa.tsv)

## Reproduction

Use a clean YAFU checkout at `aa04cda61605377f0bc1ea12c167d45aa9ebe0d0`, a GMP prefix, Clang and Rust. Run from the project root. The reported run used arm64 macOS 27.2.1, Apple Clang 21.0.0 and Rust 1.100.1. The driver runs one thread. The build disables native KMPQS SIMD and both compilers' automatic loop and SLP vectorization. All arms link the same system GMP. Context allocation is outside the measurements. They cover full per-input initialization and factorization on warm contexts. Each timed method also includes the same two-factor result check.

~~~sh
python3 -B factorization/period104/native_build.py /path/to/pinned-yafu /path/to/gmp /tmp/phase-mpqs
/tmp/phase-mpqs/qa < factorization/reference104/replication-inputs.tsv
/tmp/phase-mpqs/time < factorization/reference104/replication-inputs.tsv
/tmp/phase-mpqs/pair < factorization/reference104/replication-inputs.tsv
python3 -B factorization/period104/native_report.py
~~~

The first three executables emit new tab-separated records to standard output. The final command checks the panel coverage and aggregates the three recorded files distributed here.
