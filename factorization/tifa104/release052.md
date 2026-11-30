# Comparing the expanded library with upstream TIFA 0.5.2

TIFA **0.5.2** was the latest published release on 30 November 2026. GitHub records publication on 9 November at 16:03:01 UTC. PyPI records the source archive upload that day at 22:32:50.121760 UTC. Its SHA-256 is `602fc976c0fbb284da3b9274be6487c964e9f769bd5d107864b7e32830d16bca`. The project's earlier baseline used 0.5.1, uploaded at 06:07:37.007435 UTC that day. [Upstream release](https://github.com/milanje/tifa/releases/tag/v0.5.2) · [PyPI release metadata](https://pypi.org/pypi/tifa-factor/json)

On the archived panel of 80 balanced semiprimes, the expanded 0.5.1 library was 1.057–1.060× as fast as stock 0.5.2 through the ordinary interface and 1.082–1.096× as fast when both received the balanced-input hint. Times are single-thread wall-clock microseconds, averaged over each group's 40 per-input medians. The interval uses 4,000 paired bootstrap resamples stratified by bit width. [All comparisons](release052-summary.tsv) · [Per-input timings](release052-cases.tsv.gz)

| Input hint | Bits | Stock 0.5.1 µs | Stock 0.5.2 µs | Expanded 0.5.1 µs | Stock 0.5.2 / expanded (95% interval) |
|---|---|---:|---:|---:|---:|
| Default | 72–104 | 255.974 | 252.287 | 238.644 | 1.057 (1.043–1.073) |
| Default | 112–128 | 1,847.299 | 1,821.327 | 1,718.506 | 1.060 (1.054–1.066) |
| Balanced | 72–104 | 225.321 | 224.098 | 204.469 | 1.096 (1.079–1.116) |
| Balanced | 112–128 | 1,620.477 | 1,619.027 | 1,495.748 | 1.082 (1.076–1.090) |

Between the two stock releases, 0.5.2 was faster through the default interface by a factor of 1.015 at 72–104 bits and 1.014 at 112–128 bits. The balanced-mode ratios were 1.005 and 1.001, with both intervals including parity. In the downloaded source distributions, `tifa_factor.c`, `siqs.c`, `siqs_poly.c` and `siqs_sieve.c` have identical bytes, and the Gaussian elimination change corrects a comment. Version 0.5.2 changes ECM stage 1 and several stop checks. The default factoring route can call the ECM prepass. The balanced hint skips it. These measurements cover the complete call. [Upstream explanation and experiments](https://github.com/milanje/tifa/blob/v0.5.2/readme/releases/0.5.2.md) · [Dispatcher](https://github.com/milanje/tifa/blob/v0.5.2/lib/algo/src/tifa_factor.c#L420)

The trial reused the existing certified panel with eight inputs at each of ten widths, together with the same pre-trained official grid at 72–104 bits and built-in settings at 112–128 bits. Six executable identities were fixed in advance. For each policy and size group we used all six permutations of the three same-driver implementations, in fresh service processes. The timed region includes the factoring call, verification that both outputs are prime, and reconstruction of the product. Every one of the 2,880 calls returned the certified pair and every fallback counter was zero. C and Rust factoring kernels follow the project's generic scalar build. The results describe warm per-input latency on the Apple M5 Max and this panel. [Manifest](joint_holdout-inputs.tsv) · [Build and input hashes](release052-freeze.json) · [Process controls](release052-runs.tsv)

## Reproduction

Use the verified PyPI source archive above, the earlier stock 0.5.1 build and its expanded package. The builder reuses the earlier CMake protocol, updates the verified source hash and release path, audits all 47 native compile commands for disabled automatic vectorization, and checks that the four explicit vector sieve branches are disabled. Each stock service compiles against its own version's headers. Supply the trained grid in a directory under the native filename `siqs.tuning`. [Release build script](release052_build.py) · [Matched study driver](release052_study.py) · [Earlier build](../hasse104/tifa_build.sh) · [Rebased 0.5.2 package and checks](release052_package.md)

```sh
python3 -B release052_build.py "$archive052" "$stock051" "$expanded051/libtifa-fast.a" \
  "$gmp" "$flint" "$mpfr" "$build"
for step in freeze time summarize; do
  python3 -B release052_study.py "$step" "$build" "$grid/siqs.tuning" "$out_prefix" || exit
done
```
