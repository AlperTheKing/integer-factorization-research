# Default FLINT factorization on the same 80 balanced products

With only the integer passed to each solver, the expanded TIFA package took 231.731 and 1,719.310 µs per factorization on the smaller and larger width groups. FLINT's ordinary complete factorization entry point, fmpz_factor, took 1,695.505 and 5,479.650 µs respectively. Expanded TIFA won on all 80 input medians. All 1,280 timed calls returned both certified primes. [Breakdown by width](default-summary.tsv) · [Raw factor pairs and timings](default-cases.tsv.gz)

| Product bits | Distinct inputs | FLINT time / expanded TIFA time | 95% paired input interval | Median peak RSS, FLINT / TIFA |
|---|---:|---:|---:|---:|
| 72–104 | 40 | 7.317× | 6.163–8.567 | 5.188 / 5.352 MiB |
| 112–128 | 40 | 3.187× | 3.063–3.339 | 6.164 / 5.461 MiB |

Both processes ran on one software thread. Each native input was prepared outside the individual call timer. Inside the timer the programs allocated their result structures, factored the integer, verified both factors for primality, recovered the exact product, sorted the two factors and released result storage. The public FLINT routine itself returns a complete result. The TIFA binary had its ordinary random-input policy and the same fallback as the PARI comparison, with zero fallbacks observed. Validation outside the call checked both prime labels once more. Eight counterbalanced fresh process passes supplied one observation per input and arm per pass. Each group mean averages the eight-pass per-input medians. The intervals resample paired inputs by bit width. Process peaks include library and allocator state. [Harness](flint_default.py) · [Memory and fallback observations](default-runs.tsv)

The comparison used the previously built native FLINT 3.7.0-dev shared library on an Apple M5 Max. The shared library retained its distribution build settings. The TIFA changes and the two calling adapters used scalar code. The native FLINT library loaded by the executable was checked against the hash in the freeze file. Its executable text section also matched the local upstream build. Source files for general factorization, cofactor dispatch, smooth-factor removal and QS were checked against the source archive at revision 7ba1360cd9a71a7a3e226c267dd713ab30e1d410. The general API includes checks and factor-size dependent strategies outside SIQS, and these times cover the whole call. No per-input algorithm route is inferred from timing. TIFA used an official grid trained on other balanced products at 72–104 bits and its built-in table at 112–128 bits. [Frozen hashes](default-freeze.json) · [Upstream FLINT cofactor policy](https://github.com/flintlib/flint/blob/7ba1360cd9a71a7a3e226c267dd713ab30e1d410/src/fmpz_factor/factor_no_trial.c) · [TIFA parameter training](tune.md)

A separate comparison called FLINT's direct QS entry point under its composite-input precondition and gave TIFA the balanced-input hint. The two studies time different public requests and use different TIFA settings. The published 80 numbers all have 22–39 decimal digits. The strongest measured reference for the pooled balanced groups remains stock TIFA. [Direct QS comparison](flint_qs.md) · [Stock TIFA and independent msiqs](msiqs.md)

Use the N-only joint build and grid from the PARI comparison. With the same FLINT, GMP and MPFR prefixes, run the command below from the TIFA study directory, using a fresh output directory. The script reuses the verified common bridge, builds a FLINT caller, then runs both programs. [N-only build](pari-paired.md)

~~~sh
python3 -B flint_default.py "$JOINT_BUILD" "$GRID_DIR/siqs.tuning" "$FLINT_PREFIX" "$GMP_PREFIX" "$MPFR_PREFIX" "$OUTPUT"
~~~
