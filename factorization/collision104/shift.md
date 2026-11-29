# Signed exponent searches after Pollard or Williams stage one

On 66 ordinary balanced 72–104-bit semiprimes a search using Lucas traces with a 2,048 by 2,049 grid split **26** inputs before fallback. Classical prime pairing with the same group and nearly the same number of pairs split **24**. Four inputs were exclusive to the grid and two to prime pairing. The complete services averaged 6,748 and 6,781 µs respectively, versus **255 µs** for direct classical-scored MPQS. At dimension 512 the classical method led on coverage. [Results by seed, cost and overlap](../results/collision104-shift-fast-summary.tsv)

## Local splitting mechanism

Let N = pq, with distinct odd primes, and set E = lcm(1,…,B). We use either the multiplicative element 2 or the norm-one element (1+4√−3)/7 of trace 2/7. At primes exceeding 7 the second element has order dividing p−χₚ(−3). After exponentiation by E the local order d equals the original order divided by its gcd with E. The implementation tests both trace endpoints and can replay individual prime-power steps on saturation. Pollard and Williams popularized these group methods. Prime pairing and polynomial continuations have long-established precedents, and the chosen Lucas base has been studied previously. [Montgomery](https://doi.org/10.1090/S0025-5718-1987-0866113-7) · [Williams](https://doi.org/10.1090/S0025-5718-1982-0658227-7) · [Kruppa](https://docnum.univ-lorraine.fr/public/SCD_T_2010_0054_KRUPPA.pdf)

Write T = N+1−⌈2√N⌉. For the powered element u, compare the traces of u^(hT) and u^j for 1 ≤ h ≤ H and 0 ≤ j ≤ H. At a prime divisor the traces agree exactly when d divides hT−j or hT+j. If d < (H+1)², a local collision is guaranteed. Indeed, among the H+1 residues 0,T,…,HT on the circle modulo d, some circular gap is at most ⌊d/(H+1)⌋ ≤ H. The indices at its ends differ by an integer h between 1 and H. A zero gap obeys the same conclusion. Larger orders can also produce hits. The guarantee applies to one prime at a time. To recover a proper divisor, the implementation takes product gcds, separates saturated batches and checks the two signs when necessary. A full-modulus collision can also reveal the true integer sum. The input 23·691 exercises a split that requires sign recovery. [Implementation](shift.c) · [Independent native checks](shift_native_check.c)

Classical prime pairing compares the same baby and giant trace sequences using a fixed stride D. In the fast control D = 30H/4, with power-of-two H. The H baby indices are the integers j in [1,D/2] coprime to 30. The giant indices are D,2D,…,HD. Each cell tests whether d divides hD+j or hD−j. The small scalar control instead fixes D=30 and expands the number of giants to keep approximately the same number of tests. Every input and method pays for its own stage-one exponentiation. [Scalar protocol](shift_protocol.md) · [Fast control and holdout protocol](shift_fast_protocol.md)

## Polynomial evaluation and timings

The general implementation forms the monic polynomial with baby traces as its roots and evaluates it at all giant traces via FLINT. The input modulus may be composite because the subproduct-tree polynomials used as divisors are monic. Multiplying each trace coordinate by the common Montgomery unit scales the output differences by a unit and preserves their gcd with N. The benchmarked process with a maximum dimension of 2,048 had peak resident memory of 17,711,104 bytes. At dimension H the explicit vectors hold 3H or 3H+1 FLINT integers plus H or H+1 indices, with additional storage inside FLINT. [FLINT polynomial arithmetic](https://flintlib.org/doc/fmpz_mod_poly/index.html) · [Process memory](../results/collision104-shift-fast-memory.txt)

For base 2 we also specialized the polynomial arithmetic to geometric progressions. Signed-grid baby roots run from u^(−H) to u^H, with 1 included twice to reproduce the trace product up to a unit. Wheel baby roots form eight step-30 progressions. A convolution evaluates the polynomial at the giant powers. The implementation can obtain the geometric polynomial coefficients by one modular inversion. A nonunit triggers division-free construction. This preserves the matched search space in the comparison. On the fresh base-2 holdout only two of 66 inputs at H=2,048 had any nonunit grid denominator. Giving those two an instant complete answer still leaves 2,039 µs per input. [Geometric backend](shift_chirp.c) · [Timings and denominator counts](../results/collision104-shift-chirp-summary.tsv)

All entries below are µs per complete two-prime factorization. The first cohort contains the 66 ordinary products from seeds 105037 and 105049. The geometric replication uses 66 fresh ordinary products from 105101 and 105103. They cover every width from 72 through 104. The solver gets only N, the same MPQS finishes a miss, and both factors are verified on every call. All methods run on one arm64 thread. Each mean weights the per-input medians of four measurements equally.

| Cohort and group | B | H | Wheel hits | Grid hits | Wheel time | Grid time | Direct MPQS |
|---|---:|---:|---:|---:|---:|---:|---:|
| First, base 2, FLINT tree | 1,024 | 512 | 14 | 9 | 1,395.68 | 1,407.25 | 255.15 |
| First, base 2, FLINT tree | 1,024 | 2,048 | 20 | 22 | 6,780.30 | 6,754.07 | 255.15 |
| First, Lucas, FLINT tree | 1,024 | 512 | 14 | 10 | 1,405.60 | 1,421.08 | 255.15 |
| First, Lucas, FLINT tree | 1,024 | 2,048 | 24 | 26 | 6,781.00 | 6,748.42 | 255.15 |
| Fresh, base 2, FLINT tree | 1,024 | 2,048 | 24 | 22 | 6,794.51 | 6,788.35 | 242.46 |
| Fresh, base 2, convolution | 1,024 | 512 | 12 | 12 | 948.97 | 665.43 | 242.46 |
| Fresh, base 2, convolution | 1,024 | 2,048 | 24 | 22 | 3,763.02 | 2,129.87 | 242.46 |
| Fresh, base 2, convolution | 1,024 | 8,192 | 36 | 32 | 19,953.57 | 12,018.66 | 242.46 |

The specialized grid was **3.19× faster** than the general polynomial tree on the same fresh inputs at H=2,048. Direct MPQS was **8.78× faster** than the specialized grid. The relative coverage of the two searches changed across seeds and dimensions. At H=8,192 the grid found one product missed by prime pairing, and prime pairing found five missed by the grid. The full run including both implementations had peak resident memory of 28,491,776 bytes. At H=2,048 the geometric wheel and grid explicitly allocate 737,392 and 852,368 bytes per input respectively, in addition to GMP's internal scratch. [Raw replication](../results/collision104-shift-chirp.tsv) · [Process memory](../results/collision104-shift-chirp-memory.txt)

## Exact cost threshold on an independent set of 462 ordinary products

We can locate each grid's first factor-producing dimension without building it. Treat the two signs as distinct. For any local order d, the number of pairs with d dividing hT−j is the sum over h of ⌊hT/d⌋−⌊(hT−H−1)/d⌋. Substituting −T counts the other sign. Call the total C(d). If the local orders are dₚ and d_q, their signed collision sets intersect in exactly the set counted by C(lcm(dₚ,d_q)). A sign divisible on exactly one side therefore exists precisely when C(dₚ)+C(d_q) exceeds twice that intersection count. Such a sign produces a proper gcd, including when other cells saturate the same block.

If the signed sets agree, test the remaining exact-square case. Let z=p+q−⌈2√N⌉, m=lcm(dₚ,d_q). The true sum is recovered at a common cell j=hz when hz≤H and either m divides h(T−z) or m divides h(T+z). For either sign the smallest possible h is m/gcd(m,T±z). The intersection calculation, exact-square check and stage-one endpoints predict every observed scalar, tree and convolution outcome. We additionally validated the per-prime orders by exponentiation and factorization of their order bounds. These checks use the factors only for analysis. [Exact count and threshold search](shift_exact.py) · [Order calculations and certificates](shift_orders.py) · [Verification ledger](../results/collision104-shift-exact-check.txt)

At B=1,024, granting both grids all their attainable answers instantly while charging the measured direct MPQS time for misses, the first common dimension H supporting 10× is **352,116**. For 20× it is **668,428**. The 10× crossing goes from 9.81755× one step earlier to 10.25979× at the threshold, with 436 of 462 inputs reachable. For base 2 alone the 10× crossing is at 833,013 and for the Lucas group alone at 661,014. These are exact finite-corpus thresholds for the stated cost model. They do not assert that the searches can run that quickly or constrain other factorization methods. [Exact thresholds](../results/collision104-shift-exact-thresholds.tsv) · [Reach by group and dimension](../results/collision104-shift-ceilings.tsv)

## Reproduction

From this directory, use the compiler, pinned factoring objects and library prefixes in the parent benchmark. The first command uses all 330 inputs, including the auxiliary input classes. The two longer runs use ordinary balanced products. For the geometric check, compile the same sources with SHIFT_CHIRP defined. [Complete-service build environment](../forms104/bench.md)

```sh
sh bench_build.sh "$FORMS_BUILD" /tmp/asal-shift shift_policies.inc shift.c
/tmp/asal-shift/bench < ../results/collision104-inputs.tsv > /tmp/shift.tsv
sh bench_build.sh "$FORMS_BUILD" /tmp/asal-tree shift_fast_policies.inc shift.c
awk -F '\t' 'NR==1 || $7=="ordinary"' ../results/collision104-collective-inputs.tsv | /tmp/asal-tree/bench > /tmp/tree.tsv
sh bench_build.sh "$FORMS_BUILD" /tmp/asal-chirp shift_chirp_policies.inc -DSHIFT_CHIRP shift.c shift_chirp.c
python3 -B shift_inputs.py --gp "$PARI_PREFIX/bin/gp" > /tmp/chirp-inputs.tsv
/tmp/asal-chirp/bench < /tmp/chirp-inputs.tsv > /tmp/chirp.tsv
python3 -B shift_orders.py --gp "$PARI_PREFIX/bin/gp" > /tmp/group-orders.tsv
python3 -B shift_exact.py collision104-shift.tsv collision104-shift-fast.tsv collision104-shift-chirp.tsv
python3 -B shift_exact.py thresholds
python3 -B shift_report.py collision104-shift-chirp.tsv
sh shift_native_check.sh /tmp/asal-shift-check
```
