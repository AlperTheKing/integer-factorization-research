# Yamaquasi Auto and the combined TIFA 0.5.2 library

On the 132 published, balanced 72–104-bit semiprimes used to test the packed factor-base product and weighted smoothness changes, the general TIFA build took **206.640 µs** per number and unmodified Rust Yamaquasi Auto took **956.129 µs**. The elapsed-time ratio was **4.627×**, with a paired 95% interval of **4.349–4.903×**. The TIFA build won 114 individual input medians and Yamaquasi won 18. Both libraries returned the two certified primes on every call. [132 certified inputs](../tifa104/root_product-inputs.tsv) · [Ratios by bit width](rustlib-root-summary.tsv) · [4,224 timed calls](rustlib-root-cases.tsv.gz)

| Library and input policy | µs per number | Median peak process RSS, MiB |
|---|---:|---:|
| Packed-root and weighted TIFA, general | 206.640 | 5.688 |
| Yamaquasi Auto, upstream ARM backend | 956.129 | 5.609 |
| Yamaquasi Auto, portable arithmetic backend | 1,033.264 | 5.930 |
| Packed-root and weighted TIFA, balanced-input hint | 173.082 | 4.773 |

The portable Yamaquasi build took 5.000× the general TIFA time (4.701–5.299×) and 1.081× the unmodified Yamaquasi time (1.075–1.086×). All services had zero external fallbacks. The stronger existing control for evaluating the actual package improvement remains stock TIFA. On this same panel, the earlier matched stock-versus-combined experiment measured 1.081× with the general input policy and 1.106× with the balanced-input hint. These results apply to the sampled semiprimes, implementations and machine. [Stock comparison](../tifa104/root_product_study.md) · [Peak-memory samples](rustlib-root-rss.tsv) · [Complete process timings](rustlib-root-runs.tsv) · [Frozen binaries and settings](rustlib-root-freeze.json)

Suppose a chooser knew both full call times for every input and always chose the faster one for free. Taking the lower of the two per-input medians on the latest panel would reduce the mean from 206.640 to 195.779 µs, a further 1.055×. The same calculation gives 1.024× on the earlier panel. Among all thresholds that choose Yamaquasi below a specified bit width and TIFA above it, always selecting TIFA minimizes this observed mean on each panel. This calculation bounds a choice between the two complete calls. A hybrid that runs only one stage before switching has a different cost. [Per-panel calculation](rustlib-choice.tsv) · [Recompute from both raw files](rustlib_choice.py)

## What each call measures

The primary comparison uses the public `factor(n, Algo::Auto, &prefs)` API of Rémy Oudompheng's Yamaquasi 0.3.0 at commit `dd5868b72079cff56db12672eb454fead6c4ef55`. Each call receives one integer and fresh preferences with `threads = Some(1)` and `Verbosity::Silent`. A preliminary run exposed diagnostic output from the default interactive logging level. Both panels were rerun with the upstream library's silent setting before reporting results. At these widths its automatic dispatcher strips small divisors, tries Pollard's p−1 and ECM, and sends unresolved cofactors of up to 80 bits to an ECM schedule and larger ones to SIQS. The comparable TIFA arm receives only the integer and the general policy, `TIFA_FACTOR_RANDOM`. A separate arm measures the same TIFA build with the library's balanced-input hint. [Upstream implementation](https://github.com/remyoudompheng/yamaquasi/blob/dd5868b72079cff56db12672eb454fead6c4ef55/src/lib.rs#L624-L739) · [Yamaquasi project](https://github.com/remyoudompheng/yamaquasi)

All four services use one software thread on an Apple M5 Max. Both Rust builds use a generic AArch64 target with LLVM loop and SLP vectorization disabled. The unmodified upstream library includes explicit 128-bit ARM NEON via its pinned `wide` dependency. A separate build selects `wide`'s existing portable fallback by making its 211 NEON feature guards false in 10 source files. The factoring algorithm and resolved crate versions are identical. Neither build enables SME2. TIFA uses the project's scalar C and Rust kernels and its installed GMP library. These controls describe the project arithmetic and compiler settings. The standard libraries, machine ABI and external libraries retain their normal implementations. [Yamaquasi sieve](https://github.com/remyoudompheng/yamaquasi/blob/dd5868b72079cff56db12672eb454fead6c4ef55/src/sieve.rs#L575-L592) · [Wide's documented fallback](https://docs.rs/wide/0.7.33/wide/) · [Build helper](rustlib_build.py)

For each of eight repetitions, each service processes all 132 inputs in a fresh process. Four rotations and their reversals put every engine in each execution position twice. Input order changes across repetitions. Each timed call includes complete factorization, checking two distinct word-sized primes using the same FLINT `n_is_prime` routine, verifying their product in 128 bits and sorting the pair. Both services parse the input representation before the clock and compare the returned pair with the certified labels afterward. Yamaquasi gets no backup factorizer. The TIFA bridge records every backup invocation. The primary statistic is the ratio of arithmetic means of the 132 individual wall-time medians. The interval resamples the four cases within each bit width and describes variation across samples of this form. Four separately launched processes per arm supply peak RSS through Darwin `wait4`. [Rust service](rustlib.rs) · [TIFA bridge](../hasse104/tifa_driver.c) · [Counterbalancing and checks](rustlib_study.py)

## Earlier fixed-fill variant

On the separate 132-number panel for the earlier fixed-count sieve fill plus weighted smoothness build, the general TIFA policy took 216.910 µs per number. The unmodified Yamaquasi Auto took 982.048 µs, a ratio of 4.527 (95% paired interval 4.336–4.717). Its portable build took 1,073.635 µs, a ratio of 4.950 (4.744–5.151). The class-informed TIFA call took 181.446 µs. All 4,224 timed calls returned both certified prime factors through their own engines. The earlier and later TIFA builds have distinct kernels and input panels. [Earlier TIFA study](../tifa104/fill_runs.md) · [Inputs](../tifa104/fill_runs-inputs.tsv) · [Ratios](rustlib-summary.tsv) · [Raw calls](rustlib-cases.tsv.gz) · [Process times](rustlib-runs.tsv) · [Peak memory](rustlib-rss.tsv) · [Build identities](rustlib-freeze.json)

## Reproduction

Use Python 3.11 or later, Rust, Git and a checked-out upstream revision as pinned above. Both Rust services link the same 64-bit FLINT library used by the TIFA bridge. The build helper verifies the frozen upstream lockfile and the original crates.io checksum of `wide`. It uses an unmodified source archive for each build, applies only the dependency guard override to the portable variant, and checks every resolved package version and dependency. Use a fresh build directory. The earlier TIFA and latest TIFA build instructions specify the matching common tuning grid, general and balanced drivers. [Latest TIFA build](../tifa104/root_product_study.md) · [Earlier TIFA build](../tifa104/fill_runs.md)

```sh
CARGO_HOME="$cargo_cache" cargo fetch --locked --manifest-path "$yama_source/Cargo.toml"
python3 -B rustlib_build.py "$yama_source" "$cargo_cache" "$flint_prefix" "$build"
python3 -B rustlib_study.py --root-product "$joint_default" "$build/yama-portable" \
    "$build/yama-upstream" "$joint_balanced" "$grid/siqs.tuning" "$build/build.json" "$results"
```

For the earlier build, omit `--root-product` and supply the two drivers linked to the fixed-fill object and the weighted smoothness archive. The saved freezes identify the four measured executables in each comparison.
