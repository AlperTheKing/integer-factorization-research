# Exact division in the matched-cofactor step

Computing a shorter integer representative for each matched pair made the complete single-thread factorization slightly slower on both tested ranges. The existing packaged implementation remains the control. [Per-input timing observations](cofactor_lift-dev-cases.tsv.gz) · [Summary and intervals](cofactor_lift-dev-summary.tsv)

| Public balanced products | Inputs | Packaged control, µs | Exact division, µs | Control / exact division | Inputs faster with exact division |
|---|---:|---:|---:|---:|---:|
| 72, 80, 88, 96, 104 bits, trained grid | 40 | 209.667 | 210.615 | 0.99550 [0.99097, 0.99983] | 18 |
| 112, 116, 120, 124, 128 bits, built-in settings | 40 | 1,583.662 | 1,591.371 | 0.99516 [0.99378, 0.99645] | 11 |

When two partial SIQS relations have the same residual integer $r$, TIFA removes $r^2$ from the combined right side. For the combined left side, let $Z=U_1 U_2$. TIFA multiplies $Z$ by a representative of $r^{-1}$ modulo $N$. This operation applies to composite residuals coprime to $N$ as well as primes. The candidate instead computes $t=-Z N^{-1} \bmod r$, with $0\le t<r$, and returns the integer $W=(Z+tN)/r$. The numerator is divisible by $r$ and $rW\equiv Z\pmod N$. The two forms therefore represent the same residue whenever $\gcd(r,N)=1$, including signed $Z$. Both implementations skip a nonunit $r$. The small extended Euclidean algorithm runs on the reduced words in Rust. GMP supplies signed remainders and the exact division. [Rust correction](cofactor_lift.rs) · [GMP bridge](cofactor_lift.c)

The comparison used the existing public mixed-width panel with eight process runs per engine and input, balanced engine order, one TIFA worker and the same balanced-input hint. Each range used identical SIQS parameters on both arms. In the narrow grid the large-cofactor path is enabled from 96 bits and the low-width rows serve as controls. Each mean uses the per-input median time around the complete factoring call. Intervals are paired input bootstraps stratified by width. The driver independently verified both factors in all 1,280 calls with zero fallbacks. We ended the experiment after this development comparison. [Input manifest](joint_holdout-inputs.tsv) · [Benchmark](cofactor_lift_bench.py) · [Complete-process timings](cofactor_lift-dev-runs.tsv)

A separately instrumented build checked all 5,381 live cofactor operations against GMP inversion and verified both final factors on the 80 inputs. There were 737 matched operations in the narrow group and 4,644 in the wider group. Another 1,200 signed GMP cases included 400 nonunits, negative operands, zero and the largest accepted cofactor. The Rust test exhausted all residue pairs for each modulus from 2 through 90. [Independent checks](cofactor_lift_check.py)

The executable SHA-256 hashes were `e50f0467271e8fd4cb58220700ac393689bbf92e92cf4b51ba7b93bbee213ca1` for the packaged control and `1caeddab9bf683f47d57435721605ec7e89a8a92669cb63f99e3bf0cc159a9d3` for the candidate. To reproduce, supply the same pinned TIFA 0.5.1 build, packaged archive, extended-width balanced service driver, GMP, FLINT and MPFR. Each build writes a new directory. The grid file must have the native name `siqs.tuning`. [Build patch](cofactor_lift_build.py) · [Verification driver](cofactor_lift_check.py)

~~~sh
python3 -B tifa104/cofactor_lift_build.py "$STOCK_BUILD" "$PACKAGE" "$DRIVER" "$GMP" "$FLINT" "$MPFR" "$LIFT"
python3 -B tifa104/cofactor_lift_build.py "$STOCK_BUILD" "$PACKAGE" "$DRIVER" "$GMP" "$FLINT" "$MPFR" "$CHECK" --check
python3 -B tifa104/cofactor_lift_check.py "$CHECK" "$GMP" "$GRID/siqs.tuning" tifa104/joint_holdout-inputs.tsv
python3 -B tifa104/cofactor_lift_bench.py "$PACKAGE/service" "$LIFT/service" "$GRID/siqs.tuning" tifa104/joint_holdout-inputs.tsv "$OUT/dev"
~~~
