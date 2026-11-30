# How much does unrestricted cofactor matching buy in the expanded quadratic sieve?

On the 80 balanced semiprimes in the final package comparison, the sieve passed 140,584 candidate rows to its smoothness routines. We kept this stream fixed and allowed every product of rows whose right-hand sides multiply to an integer square. On the smaller 40 inputs this gave exactly the same first factor-producing row as simply allowing equal residuals to pair. On the wider 40 inputs it produced a factor earlier on 18, while reducing the total number of candidates needed by **1.23%**. All 80 stopping positions were independently reproduced using fully prime-factored residuals. [Per-input counts and recovered factors](cofactor-prefix.tsv) · [Panel and reference timings](joint_holdout.md)

| Earliest factoring prefix, summed over inputs | 72–104 bits, 40 inputs | 112–128 bits, 40 inputs |
|---|---:|---:|
| Candidate rows offered by the native service | 27,406 | 113,178 |
| Smooth rows and the native policy for equal residuals | 24,126 | 107,536 |
| Smooth rows and unrestricted equal residuals | 22,853 | 107,536 |
| All rational-square dependencies among these rows | 22,853 | 106,209 |

The native-policy comparison grants an exact early stop. It accepts smooth rows and, when large-prime matching is enabled on that input, pairs with equal residuals at most 15,000,000. The second comparison permits equal pairs at any size on every input. Counts include every original row through the first splitting row, even if a particular policy discards it. The candidate phase may offer more rows than the native check consumes at the end of its last batch. In the wider group, unrestricted matching moved the split to an earlier batch on eight inputs. In a separate complete executable measurement, forcing equal-residual matching on where the native tuned table disabled it increased elapsed time by 7.79% on the affected inputs. [Matched native control](cofactor_lp_control.md)

## Determining square dependencies without factoring the residuals

The trace records a candidate \((u,q,a)\) and checks \(u^2-aq=kN\). Write \(|aq|=s r\) with \(s\) supported on the factor base. Use a sign column and a parity column for each base prime. Throughout these traces all \(u\) are coprime to \(N\); residuals have at most 35 bits. The Rust kernel takes only positive residuals and returns additional parity columns. It uses a GMP product/remainder tree to compute the overlaps among distinct values. Its finite-size refinement loop follows the classical coprime-base principle. Bernstein gives a faster asymptotic construction of a coprime base. [Bernstein, *Factoring into coprimes in essentially linear time*](https://cr.yp.to/lineartime/dcba-20040404.pdf) · [Rust kernel](cofactor_basis.rs) · [GMP bridge](cofactor_gcd.c)

For each distinct residual \(r\), compute \(g=\gcd(r,\prod_{t\ne r}t)\). Strip from \(r\) all powers of primes dividing \(g\) by repeated gcds and exact divisions. The part left over is coprime to every other distinct residual and to its own shared part. Split intersecting shared factors by their gcd until the resulting atoms are pairwise coprime. Every residual is then a product of powers of these atoms and its private part. For each nonsquare atom keep its exponent modulo two. Square atoms and square private parts impose no constraint. A nonsquare atom has a prime with odd exponent occurring in no other atom. Therefore a product of residuals is a square exactly when all retained coordinates vanish. Duplicate values reuse the same coordinates.

We applied binary elimination to the complete signed rows in their original order. For each vanishing parity vector the replay constructs the actual integer square, checks its square root and tests the gcd. On a squarefree semiprime with unit rows, a square dependency determines two CRT signs up to simultaneous negation. Multiplying dependencies multiplies their sign classes, so testing a kernel basis suffices to establish the first nontrivial split at each prefix. Duplicate absolute roots with the same polynomial identity can be omitted. The instance was replayed again using only the winning prefix to reconstruct its coprime base. The independent FLINT verifier factored all distinct residuals and checked the translation of every atom label into prime parity, including linear independence of those labels. [Trace builder](cofactor_trace.py) · [Prefix reconstruction](cofactor_study.py) · [Independent prime oracle](cofactor_prime_oracle.c)

## Cost of the implemented refinement

Giving the kernel the exact stopping prefix in advance, its mean time for sorting residuals, gcd/refinement and constructing the labels was **90.36 µs** in the smaller group and **871.15 µs** in the wider group. These are means of six-call medians, excluding candidate generation, removal of the factor-base part, matrix elimination, square roots, factor verification and I/O. The earlier whole-program stock reference means in these groups were 231.59 and 1,738.58 µs. The isolated step alone exceeded the respective tenfold time budgets of 23.16 and 173.86 µs. The count bound applies to this particular fixed stream. A different way to generate candidates changes that stream. [Separate phase timings](phase_budget.md) · [Exact native-row stopping bounds](dependency_budget.md)

For memory accounting, four fresh processes per group ran the residual-label kernel on the exact winning prefixes and four ran the complete expanded service on the original inputs. Their median high-water RSS was 3.91 and 4.22 MiB respectively in the smaller group and 5.08 and 4.63 MiB in the wider group. The isolated kernel would need to coexist with the collector in a complete implementation. These process measurements include their respective libraries and buffers. [RSS observations](cofactor-memory.tsv) · [Measurement harness](cofactor_rss.py)

## Can lower-scoring positions supply a much earlier square?

We also changed the candidate stream. On eight 80-bit and eight 120-bit synthetic semiprimes, we inspected every valid score in the first quarter of the ordinary half-interval sequence, rounding the number of halves upward separately on each input. An independent wide-integer sieve checked the score at each of the 12,210,000 positions. Within that window we retained the rows that passed the original threshold, four fewer score points or eight fewer. For each input and each cutoff, we computed the rank of the signed parity matrix using the coprime-base method, then independently using full prime factorizations. [Window construction, thresholds and source hashes](cofactor_window.md) · [Exact per-input ranks and nullities](cofactor-early.tsv)

| Width | Tested inputs | Original candidates | Threshold −4 | Threshold −8 | Inputs with any nonempty square product at −8 |
|---|---:|---:|---:|---:|---:|
| 80 bits | 8 | 857 | 2,340 | 6,658 | 0/8 |
| 120 bits | 8 | 4,630 | 11,246 | 27,407 | 0/8 |

**Every one of the 48 matrices had full row rank.** Thus in these windows no nonempty subset of admitted rows multiplied to a positive integer square, even allowing an arbitrary number of external prime factors and free relation processing. This statement covers these 16 moduli, the observed polynomial order, the stated window and score cutoffs. It leaves open other positions, other polynomials and other ways to construct a factor. [Rank calculation and independent checks](cofactor_early.py)

The 34,065 rows of the largest sets are supplied in a 743 kB compressed archive. From this directory the following two commands check their polynomial identities, fully factor their external residuals, reconstruct the prime-parity matrices and verify full rank separately for all 16 inputs. This check requires Python and a 64-bit FLINT installation. Reconstructing which positions the sieve assigned to the window is covered by the separate capture experiment. [Raw signed relations](cofactor-low8.txt.gz) · [Verification code](cofactor_verify.py)

~~~sh
cc -O2 -I"$FLINT/include" cofactor_prime_oracle.c -L"$FLINT/lib" -lflint -o /tmp/cofactor-prime-oracle
python3 -B cofactor_verify.py /tmp/cofactor-prime-oracle
~~~

We measured both looser thresholds in complete TIFA runs on the same inputs. Dropping the cutoff by four increased mean time by about 8.3% at each width. Dropping it by eight took 120.825 versus 84.065 µs at 80 bits and 1,845.268 versus 1,309.271 µs at 120 bits. At 120 bits the number of filled halves dropped from 1,560 to 970 while the number of candidates passed to the smoothness test rose from 18,445 to 67,489. All 288 timed results returned both correct factors. These complete runs use the existing native large-prime policy. [Matched timings and operation counts](cofactor_gate.md)

## Reproduction

Run from this directory with the existing expanded package, original TIFA build, extended balanced driver and official grid. Provide the native table under its runtime filename `siqs.tuning`. The trace output directory must be new. The local trace SHA-256 was `5aa58ffba49a54d8535440177a518fc1da70f2f6dc37a93d28ab78501f655654`.

~~~sh
python3 -B cofactor_trace.py "$TIFA_BUILD" "$EXPANDED_BUILD" "$EXT_BUILD" "$GRID" \
  "$GMP" "$FLINT" "$MPFR" "$OUT"
clang -O3 -fno-vectorize -fno-slp-vectorize -I"$GMP/include" \
  -c cofactor_gcd.c -o "$OUT/cofactor_gcd.o"
rustc --edition=2021 -O -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp \
  -C "link-arg=$OUT/cofactor_gcd.o" -L "native=$GMP/lib" -l gmp cofactor_basis.rs -o "$OUT/basis"
cc -O2 -I"$FLINT/include" cofactor_prime_oracle.c -L"$FLINT/lib" -lflint -o "$OUT/prime-oracle"
python3 -B cofactor_study.py "$OUT/trace.txt" "$OUT/basis" "$OUT/prime-oracle" "$OUT/rows.tsv"
~~~

For the first-quarter experiment, first generate the three window files as described in the [window study](cofactor_window.md). Then run `python3 -B cofactor_early.py "$WINDOW_DIR" "$OUT/basis" "$OUT/prime-oracle" "$OUT/early.tsv"`.
