# A blind test of one fixed real-multiplication comparison

On 30 fresh balanced 48-, 56-, and 60-bit semiprimes, both the
genus-two RM probe and its ordinary scalar control split **0 of 30**.
The scalar Edwards micro-ECM service split **30 of 30**. Including
fallback, reconstruction and two A4 factor checks, the mean of per-input
median times was **458.98 µs for RM, 273.80 µs for scalar genus two,
and 65.05 µs for direct Edwards**. Each width had ten inputs, each
measured in three interleaved passes. [Frozen protocol](protocol.md) ·
[Products](inputs.tsv) · [Raw measurements](timings.tsv.gz) ·
[Summary and pass ratios](summary.txt)

| Bits | RM extraction / complete µs | Scalar genus-two extraction / complete µs | Edwards extraction / complete µs |
|---:|---:|---:|---:|
| 48 | 363.12 / 414.04 | 195.27 / 245.83 | 3.70 / 52.83 |
| 56 | 425.21 / 476.78 | 232.51 / 283.27 | 15.91 / 65.92 |
| 60 | 432.74 / 486.10 | 238.46 / 292.31 | 23.54 / 76.39 |
| All | 407.02 / 458.98 | 222.08 / 273.80 | 14.38 / 65.05 |

The solver receives $N$ alone. It draws $s,x,y$, constructs the curve
parameter $t=(y^2/L(x)-x^4+1)/(v^2-x^2)$ and checks good reduction.
It computes generic Cantor compositions using polynomial Bézout and
reduction over $\mathbb Z/N$. Integer inversions use extended Euclid and
propagate proper nonunit gcds. Both arms compute $Q=[M]P$ and $[79]Q$,
where $M=\operatorname{lcm}(1,\ldots,47)$. The scalar arm compares with
$\pm[23]Q$. The RM arm evaluates the two-point correspondence on the
original mark and compares with $\pm[23M]\psi(P)$. This formulation
pays for its second long multiplication in full. The pilot tests one
fixed pair with affine Mumford arithmetic. Its times do not project a
Kummer implementation, a larger schedule, or large-input asymptotics.
[Solver](solver.rs) · [Corrected correspondence](../rm_local/README.md)

All 270 timed solutions reconstructed the input, passed both A4 checks
and matched the independently validated labels. All 60 genus-two
input/arm combinations reached the comparison stage in all three passes
and returned a miss. The host used a single thread per solver and
generic CPU code with Rust loop and SLP vectorization disabled. Initial
load averages were 2.08, 2.35, 2.71. Affinity, frequency and exclusive
machine use were uncontrolled. [Timing harness](bench.rs) ·
[Independent result auditor](summary.rs) · [Reference service and linked versions](../../octahedral/wide/README.md)

## What actually splits the designed example

On the published mark of $N=125159$, the whole-modulus implementation
first discovers **487 during the common stage-one scalar multiplication**
in both arms. The first nonunit occurs when adding the base point to the
prefix $[12884866546]P$ at bit 35 of $M$ (bit zero is least significant).
This factor preempts the proposed RM comparison. Independent local
execution still reproduces the exact designed endpoint: it agrees
modulo 257 and differs modulo 487. The generic field implementation
passed 528 comparisons with an independent point-addition and
correspondence verifier over four small prime fields. [Tests](check.rs) ·
[Original marked example](../rm_equal/check.rs) · [Equal-order proof](../rm_local/equal5183.md)

## Throughput across independent inputs

Two persistent workers split the *input batch*. Each individual
factorization still runs in one worker. Times are medians across three
blocks for the same 30 products, including dispatch, fallback, A4 and
completion acknowledgement. At two workers Edwards delivered 6.71 times
the throughput of RM plus fallback. [All 12 batch measurements](throughput.tsv) ·
[Worker and driver](throughput.rs)

| Arm | 1 worker, ms | 2 workers, ms | Independent-input throughput gain | 2 workers, inputs/s |
|---|---:|---:|---:|---:|
| RM plus fallback | 12.657 | 6.975 | 1.815× | 4,301 |
| Edwards | 2.063 | 1.040 | 1.984× | 28,858 |

## Reproduce

Compile bench.rs with the scalar rustc flags, native FLINT/A4/GMP
directories and the two Edwards objects used by the
[reference service](../../octahedral/wide/README.md), naming the binary
/tmp/asal-rmblind-bench. From this directory the following commands
recreate the input panel, test field and whole-modulus behavior, time
all three arms, and audit the independently generated labels.

~~~sh
rustc --edition 2021 -O -C overflow-checks=yes check.rs -o /tmp/rmblind-check
/tmp/rmblind-check
/tmp/asal-rmblind-bench panel /tmp/rm-inputs.tsv /tmp/rm-labels.tsv
cmp inputs.tsv /tmp/rm-inputs.tsv
cmp labels.tsv /tmp/rm-labels.tsv
/tmp/asal-rmblind-bench measure /tmp/rm-inputs.tsv > /tmp/rm-raw.tsv
rustc --edition 2021 -O summary.rs -o /tmp/rmblind-summary
/tmp/rmblind-summary /tmp/rm-labels.tsv /tmp/rm-raw.tsv
/tmp/asal-rmblind-bench throughput /tmp/rm-inputs.tsv
~~~
