# Prime-power sieve scores on ordinary balanced semiprimes

On 132 independently drawn 72–104-bit semiprimes, supplementing MPQS with both odd prime-power and dyadic scores reduced the number of polynomials by 20.8%. It also delivered 19.5% more candidate offsets to the exact evaluator. In the counter-free build, the compressed combined marker took 288.31 µs per complete factorization against 247.61 µs for classical MPQS and 243.86 µs for the same binary with marking disabled. Its ratio against classical MPQS was 0.859×, with a paired 95% interval of 0.844–0.873×. The direct marker reached 279.57 µs. [Protocol](bench_protocol.md) · [Full results](../results/adic104-bench-sensitivity-summary.tsv)

The fastest marked configuration on the pooled sample used only compressed dyadic scores at the original threshold. It averaged 242.56 µs. Against the same kernel with the marker disabled, the ratio was 1.005×, with a 95% interval of 0.997–1.014×. This was a secondary comparison selected from the same sample. An instantaneous per-input choice of the fastest measured classical or augmented configuration gives 232.92 µs, a 1.063× empirical ratio even with knowledge of every measured outcome. This last figure describes only these implementations and inputs. [Timings and work counts](../results/adic104-bench-sensitivity-raw.tsv)

## Comparison

The table gives mean wall time in microseconds. Each sampled integer has equal weight after taking the median of its six complete factorizations. The matched and independent controls both use the classical Pomerance multiplier scoring rule. Unmodified stock MPQS, complete FLINT factorization and PARI `factorint` averaged 300.68, 1,373.15 and 705.03 µs respectively. Size dispatch uses Kleinjung's first kernel through 96 bits and the third kernel above it. Both references and all 14 patched configurations returned the independently proved factors on every timed call, and every measured MPQS call completed without fallback. [Certified inputs](../results/adic104-bench-inputs.tsv) · [All widths and both clocks](../results/adic104-bench-sensitivity-summary.tsv)

| Inputs | Classical | Matched disabled | Combined compressed | Dyadic compressed |
|---|---:|---:|---:|---:|
| All 132 | 247.61 | 243.86 | 288.31 | 242.56 |
| Seed 105211 | 242.90 | 239.78 | 281.20 | 237.75 |
| Seed 105223 | 252.32 | 247.94 | 295.42 | 247.36 |
| 72–79 bits | 73.92 | 72.00 | 86.17 | 73.06 |
| 80–87 bits | 131.73 | 127.94 | 146.34 | 128.42 |
| 88–96 bits | 279.29 | 278.23 | 322.90 | 275.46 |
| 97–104 bits | 501.53 | 492.99 | 593.51 | 489.17 |

For each seed and width there are two products. PARI `isprime` certified the labels. The driver checked both prime factors with FLINT `n_is_prime` and their exact product with 128-bit arithmetic before timing. Solvers received only the composite. The service charged multiplier selection, polynomial setup, sieving, decomposition, retries and factor verification. Each returned pair was checked against the labels outside timing. The 792 per-input direct/optimized pair comparisons agreed exactly on multiplier, fallback, number of attempts, polynomials, visited positions and accepted candidate counts. The separate original and sensitivity replays agreed on all saved counters, labels and fallbacks. Across the two runs the 28,512 timed decisions produced the expected factorizations. [Runner](bench.c) · [Result checker](bench_report.py)

## Timing sensitivity

In the original protocol each timed observation followed a complete classical call on the identical classical context. The score-disabled patched copy still collected four native work counters and its new data structure shifted subsequent context fields by 5,296 bytes. That run gave 237.04 µs for classical, 269.34 µs for disabled and 294.96 µs for the compressed combined sieve. [Original raw data](../results/adic104-bench-raw.tsv) · [Original summary](../results/adic104-bench-summary.tsv)

The sensitivity run removed all four counters from timed patched kernels, placed the 5,296-byte plan after the original context fields, and balanced conditioning between fresh, independently allocated classical and disabled-patch contexts. Each measured method followed three classical and three disabled conditioning calls on the same input. The separate instrumented replay supplied the work counts. The gap between independently compiled controls fell to about 1.5%, with the disabled copy faster. The changes were applied together, so the individual contributions of instrumentation, layout and conditioning are unresolved. All production-sized sieve buffers retained the upstream dimensions. Single-thread context initialization took about 0.29–0.30 ms per pair of width variants in the sensitivity run, with library initialization at 5.34 ms. Timed calls include all input-specific work. [Sensitivity build](bench_sensitivity.py) · [Initialization and samples](../results/adic104-bench-sensitivity-raw.tsv)

Both runs used Darwin arm64, Apple clang 21.0.0, the portable `-O3 -DKMPQS_NO_SIMD` Kleinjung build at YAFU revision `aa04cda61605377f0bc1ea12c167d45aa9ebe0d0`, FLINT 3.7.0-dev, GMP 6.3.0 and PARI 2.19.1. The program set FLINT and PARI to one thread and disabled PARI's factor cache. Sampling intervals quantify variation across these inputs conditional on this build and machine. The runs did not establish a speed ratio for other input sizes, distributions or hardware. [Pinned stock build](../batch104/build_qs.sh) · [Library configuration](../batch104/back.c)

## Reproduction

Export `YAFU_SRC`, `GMP_PREFIX`, `FLINT_PREFIX`, `MPFR_PREFIX` and `PARI_PREFIX` for the pinned checkout and dependencies. Make the dynamic libraries visible to the loader. From this directory run the following. The native and reference builders reject a modified upstream checkout. [Native kernel builder](native_build.py)

```sh
out=/tmp/asal-adic104-reproduction
mkdir -p "$out"
python3 -B bench_inputs.py --gp "$PARI_PREFIX/bin/gp" > "$out/inputs.tsv"
python3 -B ../lp104/multiplier_build.py "$YAFU_SRC" "$out/ref" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
python3 -B native_build.py "$YAFU_SRC" "$out/native" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
sh bench_build.sh "$out/ref" "$out/native" "$out/bench"
"$out/bench" < "$out/inputs.tsv" > "$out/original.tsv"
python3 -B bench_report.py "$out/inputs.tsv" "$out/original.tsv" > "$out/original-summary.tsv"
python3 -B bench_sensitivity.py "$out/ref" "$out/native" "$out/sensitive"
"$out/sensitive/bench" < "$out/inputs.tsv" > "$out/sensitivity.tsv"
python3 -B bench_report.py "$out/inputs.tsv" "$out/sensitivity.tsv" > "$out/sensitivity-summary.tsv"
```
