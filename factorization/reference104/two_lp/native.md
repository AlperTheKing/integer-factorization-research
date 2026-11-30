# One- and two-large-prime SIQS controls

The comparison uses the Rust signed quarter-moment multiplier on the same scalar msiqs checkout and the same one- or two-worker scheduler as the preceding sieve study. On the original 144–192-bit bands the stock solver admits at most one residual prime. The command-line option `--2lp` only bypasses selection of a 3LP band and therefore leaves those lower bands in 1LP mode. The experiment enables the cofactor resolver and graph that msiqs ordinarily uses for 2LP, while retaining the input's native polynomial and factor-base choices. [Build script](native_build.py) · [Production pins](native-build.json)

| Mount | Native rule |
|---|---|
| `one` | Byte-identical copy of the original signed-quarter binary and Rust provider |
| `two` | Set `max_large_primes = 2` on 144–192-bit post-trial cofactors |
| `two_small` | Additionally require the smaller endpoint of a double-large-prime relation to be at most twice the largest factor-base prime |

All three expose `int parallel_factor(mpz_srcptr n, mpz_ptr p, mpz_ptr q, unsigned cap)` from `/private/tmp/qs-twolp/<mount>/retained.dylib`. The Rust runner checks the returned factors with A4 v2. The study takes the original modulus as solver input. The smaller-endpoint predicate applies after the native residual split and proper-factor checks. It changes which edges enter the graph while retaining the broader sieve and cofactor-splitting costs of the unrestricted 2LP arm.

## Effects of switching LP mode

Let P be the actual largest prime in the factor base for the chosen signed multiplier. All three modes use the same individual endpoint bound L = floor(KP). In the selected bands, K is 4 at 144 bits, increases linearly from 8 to 20 at widths 145–184 and is 27.5 through the rest of the study. In 1LP the residual limit R is L. In 2LP it is LP, the product of L and P. The native coarse sieve bound is max(nominal bound, 2R). This changes the logarithmic sieve weights and fine residual filter. The accepted double-prime interval is `P < a ≤ b ≤ L` and `ab ≤ R`. The 2P gate further requires `a ≤ 2P`. At 144 bits the product bound alone implies this inequality because K is four.

The native resolver recognizes perfect squares, attempts a 64-bit ECM split and may call serial SIQS recursively on a residual it cannot split. Every retained pair passes exact proper-product and endpoint checks. Within the band R is below P³, so after complete factor-base removal an accepted double cannot retain a third prime above P. In the measured factor-base range the collector uses its large-prime spanning graph to convert cycles to factor-base relations and uses BIDS for the parity dependencies. The original one-LP mode pairs equal single endpoints directly.

| Bits | q | Factor-base size | Half interval | P | L = one-LP R | Two-LP R | Native coarse bound in 1LP / 2LP |
|---:|---:|---:|---:|---:|---:|---:|---|
| 144 | 7 | 851 | 12,032 | 14,281 | 57,124 | 815,787,844 | 3,178,688 / 1,631,575,688 |
| 168 | 8 | 1,926 | 14,080 | 36,073 | 543,869 | 19,618,986,437 | 72,285,352 / 39,237,972,874 |
| 192 | 9 | 3,610 | 20,992 | 73,529 | 2,022,047 | 148,679,093,863 | 2,499,859,730 / 297,358,187,726 |

These parameters describe the three generated QA moduli. P, L and R depend on the input's multiplier and factor base. The native code uses its original saturated bound arithmetic. Each 144–192-bit row uses the original band; outside that range all native parameters follow the original solver.

## End-to-end checks

The three release and three `SIQS_DEBUG` mounts returned the independent factor labels at both worker budgets on each of the three QA moduli. All 72 factor checks across the 36 requests received A4 status 2. All factorizations in the 12 debug 2LP runs used a nontrivial BIDS dependency containing at least one relation whose graph cycle included a double-large-prime edge. The diagnostic path also checked the raw congruences, re-evaluated each completed factor-base relation modulo the original cofactor, and validated the dependency parities. [Case ledger](native-check.json) · [Checks](native_check.py) · [Diagnostic pins](native-debug-build.json)

| Bits | Raw doubles in unrestricted / capped 2LP | Cycles containing a double in unrestricted / capped 2LP | Unrestricted doubles with both endpoints above 2P |
|---:|---:|---:|---:|
| 144 | 225 / 225 | 73 / 73 | 0 |
| 168 | 1,962 / 1,529 | 368 / 313 | 485 |
| 192 | 6,337 / 4,441 | 856 / 669 | 2,059 |

Counts are from the single-worker QA run. A change in accepted edges can also change the point at which the solver finishes. These counts validate the distinct collection policies; complete factorization wall times are measured separately.

Run these commands from this directory after preparing the signed quarter solver, A4 and the common Rust runner.

```sh
python3 -B native_build.py
python3 -B native_build.py --qa
python3 -B native_check.py
```
