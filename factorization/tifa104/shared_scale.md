# Retaining a common Montgomery scale in dependency extraction

The candidate removes 3,414 Montgomery products on a separate trace of 268 extraction attempts. Its end-to-end speedup did not replicate on two fresh 132-input panels. With the general input hint, the current combined package divided by the candidate measured 1.00429× on panel A and 0.99998× on panel B. With balanced inputs declared to both, the candidate was slower on both panels. These results retain the previously measured combined package for normal use. [Matched results](shared_scale-summary.tsv) · [Exact operation counts](shared_scale_audit.md)

| Panel | Hint | Stock 0.5.2 µs | Current combined µs | Candidate µs | Combined / candidate (95% interval) |
|---|---|---:|---:|---:|---:|
| A | General | 237.944 | 215.592 | 214.672 | 1.00429 (1.00206–1.00656) |
| B | General | 228.602 | 209.763 | 209.766 | 0.99998 (0.99814–1.00176) |
| A | Balanced | 203.545 | 179.182 | 179.980 | 0.99557 (0.99282–0.99836) |
| B | Balanced | 194.559 | 175.255 | 175.726 | 0.99732 (0.99568–0.99888) |

For odd $N$ occupying at most two 64-bit limbs, the native routine accumulates residues $x=XR^{-k_x}$ and $y=YR^{-k_y}$ modulo $N$, with $R=2^{128}$. Each multiplied relation increments $k_x$ once, and each packed prime-power product increments $k_y$ once. Multiplying the larger-count side by $R^{|k_x-k_y|}$ gives both a common factor $R^{-\min(k_x,k_y)}$. As $R$ is invertible modulo $N$, both the difference and sum have exactly the same gcd with $N$ as the fully restored residues. This holds for zero and nonunit residues and for signed relation representatives. The upstream call examines the difference. The candidate uses the native unscale function zero times when counts match and once otherwise. It preserves the C factoring ABI and uses the ordinary upstream arithmetic on its other input paths. [Upstream extraction](https://github.com/milanje/tifa/blob/v0.5.2/lib/utils/src/lindep.c#L799) · [Patched archive builder](shared_scale_build.py)

On the trace, restoration products fell from 6,390 to 2,976, a reduction of 53.43%. Including accumulation, the change saved 5.46% of the 62,473 Montgomery products counted within extraction. The trace checked all 268 difference gcds. A separate test compared both gcd signs and both scaled residues against GMP at 126 modulus settings, including equal exponents, zero, nonunits, signed inputs and maximum 32-bit exponents. All 11,088 gcd checks agreed, including 4,848 proper factors. The candidate passed 20 upstream C tests and the ordinary CLI's 132 panel examples, 14 additional API checks and five invalid inputs. [GMP regression oracle](shared_scale_test.c) · [Raw trace events](shared_scale_events.tsv)

Both panels were drawn after freezing the six scalar executables and four seeds. Each contained four independently generated balanced semiprimes at each width from 72 to 104 bits. PARI certified the prime labels before timing. Both policies and all three implementations received the same grid. The externally driven benchmark reversed the policy and arm order between panels and used all six permutations per policy. Every one of the 9,504 full calls returned both certified primes without a fallback. The endpoint is the ratio of means of per-input median wall times. Confidence intervals use 4,000 paired input resamples stratified by width. This experiment measures a single thread. Separate six-process and native-worker studies refer to the prior combined implementation. [Frozen hashes and seeds](shared_scale-freeze.json) · [Raw timings](shared_scale-cases.tsv.gz) · [Run checks](shared_scale-runs.tsv) · [Combined-package worker data](root_threads.md)

## Reproduction

Supply the generic stock 0.5.2 build, the directory containing the existing `libtifa-root-product.a` with its smooth-power change, and the directory containing the matched general and balanced `driver-*.c` files. Use fresh output paths. The ordinary `tifa-fast` command accepts a single integer.

```sh
python3 -B shared_scale_build.py --qa "$stock" "$combined" "$drivers" \
  "$gmp" "$flint" "$mpfr" "$out"
python3 -B fast_check.py "$out/tifa-fast"
python3 -B upstream_tests.py "$stock" "$out/libtifa-shared-scale.a" "$gmp"
for step in freeze measure summary; do
  python3 -B shared_scale_study.py "$step" "$out" "$grid/siqs.tuning" "$pari" "$prefix" || exit
done
```
