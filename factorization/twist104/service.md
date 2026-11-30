# Native complete factorization with short curve and twist prefixes

Direct classical-score MPQS averaged **231.721 µs** on 132 fresh balanced 72–104-bit semiprimes. All 24 prespecified Montgomery prefixes went on to MPQS on every input. The fastest of them, one start at `x=2` and `B1=64`, averaged **247.081 µs**. The paired ratio of direct time to its complete time was **0.9378** (pointwise 95% bootstrap interval 0.9285–0.9459). The upstream two-curve Edwards prefix split two inputs before MPQS. Its complete service averaged **256.457 µs**. Direct classical-score MPQS also had the lowest mean on each 66-input seed separately. [Raw times](service_times.tsv) · [All paired comparisons and both seeds](service_summary.tsv)

## Complete service wall times

Each cell is the mean across inputs of the median of 28 serial measurements in microseconds. Both bounds use the same second-stage schedule. All misses include the full classical-score MPQS run and both returned primes are verified. Direct stock MPQS averaged 300.916 µs, direct classical-score MPQS 231.721 µs, and the upstream single-curve Edwards control 244.916 µs. The one- and two-curve Edwards controls use the library's `B1=125, B2=3125`, with IDs 0 then 1. Both Edwards splits came on the second curve, both on seed 105823. No method reached the final FLINT fallback. [Frozen protocol](service_protocol.md) · [Native driver](service_bench.c)

| Montgomery prefix | B1 = 64 | B1 = 128 |
|---|---:|---:|
| `A=5`, x = 2 | 247.081 | 252.611 |
| x = 2, 3 | 262.309 | 273.994 |
| x = 2, first same-sign Jacobi start | 262.956 | 274.452 |
| x = 2, first opposite-sign Jacobi start | 263.261 | 274.400 |
| `A=5,9`, x = 2 on each | 263.366 | 274.997 |
| x = 2, −24/5 | 263.253 | 274.454 |
| x = 2, then residue-selected rational start | 263.635 | 274.367 |
| x = 2, −24/5, −3 | 279.588 | 295.869 |
| x = 2, 3, 4 | 278.739 | 295.926 |
| x = 2, −24/5, −3, −2 | 295.309 | 318.863 |
| x = 2, 3, 4, 5 | 295.088 | 317.660 |
| Suyama σ = 11, same ladder | 250.263 | 257.170 |

For `A=5`, let `f(x)=x(x²+5x+1)`. Among x from 3 through 31, the adaptive second start is the first whose `Jacobi(f(2)f(x),N)` matches the requested sign. The ratios `f(x)/30` at x = −24/5, −3 and −2 are −4/625, 1/2 and 1/3. Their rational square classes are −1, 2 and 3. The residue lookup picks the first of these three with negative Jacobi symbol and defaults to −24/5. A negative Jacobi symbol changes the underlying twist at exactly one of the two good prime factors. The resulting point order still has to meet the stage bounds. The fixed Suyama control uses `A=−679442/268279`, `A24=−35721/268279` and `x=24389/1331`. Its additional coefficient multiplication and the setup inversion are timed. The `A` field value 11 in its event ledger identifies σ. [Scalar arithmetic and selection code](service.c) · [Montgomery, 1987](https://doi.org/10.1090/S0025-5718-1987-0866113-7)

## Validation and measurements

Stage one applies `lcm(1,…,B1)` with a 90- or 184-bit binary ladder. Test the product of both projective coordinates of the endpoint `Q` for a gcd, recovering the individual coordinates Z then X when necessary. Repeat on `[30]Q`. Stage two uses baby indices 1, 7, 11 and 13, and giant indices `30i` for `2≤i≤51`, covering both signs through x-coordinate equality. Batch-normalize the usable projective denominators, test collision products in blocks of eight giants and recover individual collisions for a saturated gcd. Curve discriminants, rational denominators and cubic values undergo nonunit checks. Eight fixed asymmetric semiprimes exercise setup, stage one, stride, normalization, collision and ordinary miss cases. [Exceptional-case fixtures](service_edges.c)

The public cohort contains two products per width for each of seeds 105811 and 105823. PARI independently certified both prime factors. Every timed call received only its policy and the modulus/derived width. The 103,488 complete outputs matched the certificates. One scalar arm64 process with one FLINT thread ran the prespecified balanced order. Every method occupied every position once per input and every ordered pair occurred once as an adjacent pair within a repetition across its 28 repetitions. Each method had two independent reusable width contexts warmed on separate previous public examples. Input-dependent setup, prefix attempts, fallback, and output prime and product checks were timed. Factor-label comparisons and output serialization were outside the clock. Bootstrap intervals resample paired inputs and apply to individual comparisons. [Input generation](service_inputs.py) · [Timing and summary checks](service_report.py)

A separate Python implementation checked the native projective endpoints and stage events on 4,488 points from the earlier 66-input diagnostic panel and 8,976 points from the fresh 132-input panel. At `B1=64`, even an oracle given a free choice of integer start 2 through 31 at `A=5` split zero fresh inputs. At `B1=128` it split one. On the older diagnostic panel eight point starts at `B1=128` split the same one input. All 264 fresh Suyama events and their projective endpoints were additionally compared with the Python ladder using the rational Suyama coefficient. [Independent event checks](coverage_native.tsv) · [Suyama points](service_suyama_points.tsv)

Three fresh processes per method each factored the 132 inputs with only that method's two width contexts initialized. Peak RSS across the 84 processes was 3,968–4,064 KiB. Median peak was 3,968 KiB for classical MPQS, 4,032 for stock, 4,064 and 4,048 for the two Edwards controls, 4,000 for the single start at `B1=64` and 4,048 for the opposite-sign pair at `B1=128`. This whole-process metric includes library and allocator pages. All memory runs reproduced the corresponding complete-service fallback counts. [Memory measurements](service_memory.tsv)

## Reproduction

Run from the project root with a clean YAFU checkout at `aa04cda61605377f0bc1ea12c167d45aa9ebe0d0`. Export `YAFU_SRC`, `GMP_PREFIX`, `FLINT_PREFIX` and `MPFR_PREFIX` pointing to the checkout and dependency installations. Point `PARI_LIBRARY` at the PARI dynamic library. Use a fresh output directory and allow the timing executable to run alone.

```sh
out=/tmp/asal-twist-public
mkdir -p "$out"
python3 -B factorization/twist104/service_inputs.py "$PARI_LIBRARY" > "$out/inputs.tsv"
python3 -B factorization/lp104/multiplier_build.py "$YAFU_SRC" "$out/refs" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
sh factorization/batch104/build_ecm.sh "$YAFU_SRC" "$out/ecm" "$GMP_PREFIX/include"
sh factorization/twist104/service_build.sh "$out/native" "$out/refs" "$out/ecm"
"$out/native/edges"
"$out/native/bench" --points < "$out/inputs.tsv" > "$out/points.tsv"
"$out/native/bench" --suyama-points < "$out/inputs.tsv" > "$out/suyama.tsv"
"$out/native/bench" < "$out/inputs.tsv" > "$out/timing.tsv"
python3 -B factorization/twist104/service_report.py "$out/inputs.tsv" "$out/points.tsv" "$out/suyama.tsv" "$out/timing.tsv" > "$out/summary.tsv"
for repeat in 0 1 2; do
    for index in $(seq 0 27); do
        "$out/native/bench" --memory "$(((index+repeat)%28))" < "$out/inputs.tsv"
    done
done
```

SHA-256 of the recorded manifest is `8f8f80e9d1225cc3e9154fd732b93aedf4decc487ea5d26b13a64f3585c8b50e`. SHA-256 of the recorded raw timing table is `3a2a78c7f7d99003f8f2c55631780fef6603a0d3298c82aa8b60989ef13740f0`.
