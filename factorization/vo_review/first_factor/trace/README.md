# TIFA first root split

TIFA 0.5.1 reached SIQS on six of the twenty products with one small prime, one of the twenty with two small primes, and zero of the twenty with four. The products share the smallest prime within each matched block. Counts below describe these 60 fixtures.

| Number of 32–33-bit primes | Root split by p−1 | By ECM | By SIQS | Mean ECM curves attempted |
|---:|---:|---:|---:|---:|
| 1 | 0 | 14 | 6 | 8.10 |
| 2 | 1 | 18 | 1 | 5.60 |
| 4 | 2 | 18 | 0 | 3.85 |

`roots.tsv` gives the first successful divisor and its exact complement for each original input. Two four-prime inputs first split into pairs of primes. `events.tsv` gives every root p−1 attempt, completed ECM curve and SIQS dependency gcd up through the first nontrivial divisor. The root trace contains 423 observations. Of these, 60 are p−1 attempts, 351 are ECM curves and 12 are SIQS dependency gcds. A failed curve only reveals that the implementation returned no proper divisor. Its stage-specific or intermediate gcds require a separate probe.

## Observation and checks

The driver calls `tifa_factor(..., FIND_COMPLETE_FACTORIZATION, ...)` with one thread and the general `TIFA_FACTOR_RANDOM` hint. The stock executable loads the original dylib. A separate executable links the same build’s objects and replaces two objects with observed copies compiled from the original sources and flags. One hook reads the returns of the p−1 and successive curve calls in `ecm_schedule.c`. The second reads computed dependency gcds in `lindep.c:find_factors_decomp`. Each callback filters on numerical equality with the original positive modulus. Recording stops on the first proper divisor. Operands and the complete-factorization control flow are preserved.

The reported run verified every leaf and multiplicity against the manifest, and reconstructed all 60 inputs in both the stock and observed executables. A second observed run in a fresh process reproduced all 423 events and all leaves. Each successful recorded divisor divides the root strictly between 1 and the root. These are untimed diagnostics.

## Reproducing a probe

The prepass runs base-2 p−1 with B1 = 315 and B2 = 15750. ECM then uses the following inclusive zero-based indices into `lib/data/src/z2z8_curves.c`. Each row gives rational Edwards parameters `d = dn/dd` and `y0 = yn/yd` for the Z/2 × Z/8 family. The attempted curve IDs and the four integer entries are in the event file. Suyama curves begin at index 27 and the fixture policy stops at index 10.

| Level | Curve indices | Nominal B1 | Effective B1 | B2 |
|---:|---|---:|---:|---:|
| 0 | 0–1 | 50 | 105 | 2500 |
| 1 | 2–3 | 100 | 105 | 5000 |
| 2 | 4–6 | 200 | 200 | 10000 |
| 3 | 7–10 | 400 | 400 | 20000 |

`b1` and `hit_b1` are schedule labels. `effective_b1` identifies the actual first-stage prime-power bound. In `lib/utils/src/mont_ecm.c:alloc_mont_ecm_plan` the stage-two stride is 210 on all these plans. The constructor raises the first-stage bound to at least half the stride and keeps the supplied B2. Stage one therefore uses the prime-power product through 105 even for nominal levels 50 and 100. B2 is always 50 times the nominal B1 on these fixtures. In the p−1 implementation a full-modulus stage-one gcd ends that attempt. A full-modulus stage-two gcd invokes the secondary stage-two check.

The schedule in `lib/utils/src/ecm_schedule.c` compares cumulative estimated level costs against 20% of the interpolated reference SIQS cost, about 671.66 model microseconds at 130 bits. It applies a 1.82 cost multiplier at three limbs. The first four levels together cost 517.426 model microseconds, while adding the next would exceed the budget. These estimates were calibrated upstream on Apple M hardware. The diagnostic does not measure elapsed time.

On the observed path the p−1 base is fixed, and ECM selects its curve table row deterministically. SIQS initializes its polynomial selection rank from the target in `lib/utils/src/approx.c` and traverses combinations by fixed increments. Where the block Lanczos solver is used, its starting vector seed derives from matrix dimensions and attempt index in `lib/utils/src/block_lanczos.c`. These paths do not require a process-level random seed. The table carries dependency indices from the current SIQS extraction call, starting at zero.

Run `python3 trace.py` from this directory within the original workspace with the native TIFA and GMP builds installed. Input and source digests are enforced in the script. It compiles the observation copies in a temporary directory, loads the stock library for the control run, and regenerates the two TSVs. The original library SHA-256 is `37f12389cd20b5ed140c9cb4c2fc68780053c035a1bcabd7e155979a99f6f2be`. The upstream TIFA 0.5.1 package declares LGPL-2.1-or-later. [Upstream release](https://pypi.org/project/tifa-factor/0.5.1/)
