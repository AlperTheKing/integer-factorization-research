# Factor-base size and sieve interval on 72–104-bit products

On a fresh confirmation cohort, a 7/8-sized base and a 3/4-length sieve interval for the upstream MPQS3 kernel gave a 1.0214× stock-to-modified time ratio on the 32 balanced products of 97–104 bits. Across 132 products of 72–104 bits the ratio was 1.0118×. The kernel already exposes these two settings through its public parameter-table API. The measured improvement uses this existing capability. [Confirmation results](../results/lp104-tune-confirm-summary.txt) · [Pinned public KMPQS interface](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/kmpqs/kmpqs.h)

| Cohort | Width | Inputs | Stock, µs | Reduced base and interval above 96 bits, µs | Stock / modified |
|---|---|---:|---:|---:|---:|
| Discovery, 104513 | 97–104 | 32 | 575.891 | 564.672 | 1.0199 |
| Discovery, 104519 | 97–104 | 32 | 528.406 | 506.375 | 1.0435 |
| Confirmation, 104543 | 97–104 | 32 | 546.547 | 535.109 | 1.0214 |
| Confirmation, 104543 | 72–104 | 132 | 254.943 | 251.977 | 1.0118 |

We froze five fixed alternatives to stock before the first two cohorts. A smaller base aims to reduce the number of independent relations needed. A shorter interval reduces the absolute size of typical polynomial values but requires more polynomial changes for the same number of sieve locations. Loosening the survivor threshold admits more opportunities to find relations and increases trial-division work. On both discovery cohorts, each input ran through all six configurations. Choosing the fastest measured configuration for each input in hindsight gives ratios of 1.0563 and 1.0560 relative to stock. This diagnostic bounds selection within these six measured times on these inputs. [Discovery summary](../results/lp104-tune-summary.txt) · [Prespecified schedules](tune-protocol.md)

The two discovery cohorts motivated applying both reductions only to the larger of the two Kleinjung kernels. Before drawing the confirmation cohort we fixed its seed and left the smaller kernel's table at stock values. The upstream bit-length dispatch implements the switch. The stock and modified code paths therefore do the same arithmetic through 96 bits. On the 32 larger inputs the modified table won 21 individual comparisons. A paired bootstrap stratified by exact width gave a descriptive 95% interval of 1.0024–1.0391 for the ratio on those inputs, and 1.0023–1.0214 for the full confirmation cohort. Widths carry equal weight within the 72–104-bit corpus. These intervals describe sampling variability on this host. [Raw confirmation observations](../results/lp104-tune-confirm.tsv) · [Verification and bootstrap](tune_analyze.py)

Every input is a generated product of two distinct primes with balanced widths. The harness proves primality of both labels with FLINT, reconstructs the input and verifies the returned prime pair after every call. Inside the timed service every result is copied out, checked for primality and exact reconstruction, and sorted. A failed or invalid native result takes an exact FLINT fallback in the same timed call. All 11,088 timed calls and 1,848 warmups completed using MPQS. The fallback was also exercised separately by injecting a fixed failure return on four independent smoke inputs. Each of the resulting 56 calls produced the certified pair. The timed domain is the balanced two-prime class only. [Generator](tune_inputs.py) · [Factoring harness](tune.c) · [Raw discovery observations](../results/lp104-tune.tsv)

Measurements used a single thread on arm64 Darwin, Apple clang 21.0.0 at -O3, the pinned YAFU sources compiled with KMPQS_NO_SIMD, GMP 6.3.0 and FLINT 3.7.0-dev. Each input/method has one warmup and six timed measurements, occupying every method position equally often. The table uses arithmetic means of per-input wall-time medians. Thread CPU times are also archived. Both methods use the same allocator, kernel context and workspace bounds. Each fixed policy configures the existing 406-byte library parameter tables. Harness configuration storage is 2,520 bytes for the six-way experiment and 840 bytes for the two-way confirmation. Table switching between timed calls is needed to interleave methods in one process. A fixed policy installs its table once. Cold setup and generic reusable memory are excluded from all measured calls. Prior allocation measurements for these pinned, warmed contexts gave about 2.43 MB. [Build and library pin](../batch104/build_qs.sh) · [Shared context measurements](../batch104/README.md)

Run in this directory with GMP_PREFIX, FLINT_PREFIX, MPFR_PREFIX and YAFU_SRC pointing to the specified builds.

```sh
out=/tmp/asal-kmpqs-tune
sh tune_build.sh "$out"
python3 -B tune_inputs.py > "$out/inputs.tsv"
"$out/tune" < "$out/inputs.tsv" > "$out/discovery.tsv"
python3 -B tune_analyze.py "$out/discovery.tsv" "$out/inputs.tsv"
python3 -B tune_inputs.py 104543 > "$out/confirm-inputs.tsv"
"$out/tune-confirm" < "$out/confirm-inputs.tsv" > "$out/confirm.tsv"
python3 -B tune_analyze.py "$out/confirm.tsv" "$out/confirm-inputs.tsv" --confirm
```
