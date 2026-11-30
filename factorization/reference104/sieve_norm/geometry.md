# Position-dependent first-stage SIQS sieve threshold

The experiment compares the signed quarter-moment SIQS with a position-dependent coarse sieve threshold against a flat threshold using the same word scanner. The SIQS implementation sieves values of `Q(x) = DA x² + 2 B x + C`. A location with smaller absolute Q can produce a usable relation with a lower score from the sieved primes. The test shifts the threshold according to a midpoint estimate of that norm. Its performance criterion is complete factorization time including the A4 v2 check on each factor. [Paired benchmark protocol](protocol.md)

## Frozen gate

The physical sieve has length `2M` and positions numbered from zero. Block `j` runs from `lo = floor(2Mj/32)` to `hi = floor(2M(j+1)/32)`, excluding `hi`. At the first polynomial of an A family, the Rust implementation evaluates its absolute norm at `xⱼ = (lo+hi−1)/2 − M` in binary64. Let `qⱼ = max(1, |Q(xⱼ)|)`, `wⱼ = (hi−lo)/(2M)`, and `1/H = Σ wⱼ/qⱼ`. The shift at that block is

    δⱼ = clamp(round(log_scale × ln(qⱼ/H)), −6, 6).

Rounding takes half-integers away from zero. The remaining polynomials in the same Gray-code family reuse the shifts. The weighted mean of `exp(−δⱼ/log_scale)` equals one before rounding and clipping. This normalization balances a model of first-stage candidate volume. It allows the actual number and quality of retained cells to change. The shape and flat methods replace the scanner only on 132–192-bit inputs. [Rust implementation](geometry.rs)

On biased bytes the threshold is `clamp(128+δⱼ, stage1_bias, 255)`. On raw bytes it is `clamp(128−physical_initial+δⱼ, 0, 255)`. The C routine compares eight unsigned byte lanes per word, preserving scan order even on different byte orders, and handles trailing cells one at a time. A selected cell passes its original logical score to the exact fine filter. The flat control assigns zero shifts in all blocks. [Physical thresholds and scan](geometry.h)

## Build and correctness evidence

The build verifies the hashes of the pinned Rust quarter selector, SIQS source, and original DSO before generating four mounts. The two production mounts export the same GMP `parallel_factor` entry point. The independent QA mounts add counters and a per-cell scalar check. Only QA mounts run the scanner twice to compare candidate sequences. [Build script](geometry_build.py) · [Build commands and hashes](geometry-build.json)

| Check | Result |
|---|---|
| Rust midpoint shifts against an 80-digit decimal calculation | All 192 shifts matched on six coefficient sets, including unequal block lengths and both clip endpoints |
| Portable byte comparisons | 13,312 word/threshold comparisons matched the per-lane scalar masks |
| Native biased bytes | 15,138,816 cells across 512 polynomial planes agreed with the scalar gate. All 256 flat planes also matched the upstream scanner in candidate count, order, and score |
| Forced raw, saturating bytes | 1,540,096 cells across 64 planes agreed with the scalar gate. All 32 flat planes also matched upstream |
| End-to-end, natural storage | Four generated moduli at 144, 168, and 192 bits, both worker caps, four mounts, 32 correct factor pairs and 64 accepted A4 endpoints |
| End-to-end, forced raw storage | Both mounts recovered the 144-bit case's independently recorded factors, with A4 status 2 for each factor |

On the sampled biased planes, the shape gate admitted 148 cells the flat gate would skip and skipped 430 the flat gate would admit. On the forced-raw shape planes these counts were 19 and 63. These are coarse candidates. The paired study measures the downstream effect on time. [Natural storage evidence](geometry-check.json) · [Forced raw evidence](geometry-raw-check.json) · [Decimal formula checks](geometry-formula-check.json)

To reproduce on the benchmark machine, run these commands from this directory after building the quarter SIQS and A4 dependencies.

```sh
python3 -B geometry_build.py
cp /private/tmp/qs-norm-geometry/geometry-build.json geometry-build.json
python3 -B geometry_formula_check.py
python3 -B geometry_check.py
python3 -B geometry_raw_check.py
```
