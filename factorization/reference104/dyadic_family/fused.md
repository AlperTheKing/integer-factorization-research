# Joint signed Knuth–Schroeppel selection

Mode m4 implements the signed multiplier rule of m3 on odd 72–128-bit synthetic inputs. It shares the work of scoring both signs and preserves the original floating-point decision. The original positive solver m0 and the three signed-geometry controls m1–m3 have byte-identical libraries in each matched general and balanced mount. The native C change permits a comparison within the existing TIFA provider. The complete Rust runner checks both factors using A4 in the prime-expected order at the 128-bit error target.

## Score and implementation

For each odd prime p in the scoring window put wₚ = log(p)/(p−1). For a fixed candidate k, p dividing k contributes wₚ. Otherwise the contribution is 2wₚ when the two Legendre symbols of k and ±N have product 1, and zero in the other cases. The multiplier penalty and two-adic term depend only on k and the signed residue kN modulo 8.

One pass over p computes N modulo p and its quadratic character. The character for −N is the same for p ≡ 1 modulo 4 and changes sign for p ≡ 3 modulo 4. Zeros stay zero. In blocks of eight primes, two masks identify quadratic residues and the primes dividing k. A 256-entry table for each block supplies weighted sums for subsets. Both signs share the residues, the ramified contributions and the block masks. The p ≡ 1 modulo 4 contributions enter both sums identically.

Let U = 2²⁴ and P be the length of the scoring window, including 2. For screening, weights are rounded to the nearest integer multiple of 1/U. Each prime contributes an absolute rounding error of at most 1/U after the factor of two. The initial score contributes at most 1/(2U). The native sequential binary64 accumulation contributes less than 1/U of total rounding error. Indeed, there are fewer than 300 additions, each partial sum has absolute value below 512 since wₚ < 0.55, and the rounding error per addition is at most 2⁻⁴⁵. Thus the integer proxy differs from U times the original score by less than P+1 units. Integer accumulators cover the full range of all allowed weights and candidate penalties.

If a proxy score lies more than 2P+4 integer units below the largest same-sign proxy, its native score is strictly smaller than the native score at that proxy maximum. Recompute all remaining candidates in the original prime order with the native binary64 contributions, and compare them in the original multiplier order. This preserves the first candidate on an exact tie. The guard for N/k a square retains the pre-guard score, as in the native selector. Finally compare the two binary64 maxima with the original negative-geometry penalty of 1.12565524633589. The selected signed k, residues of the selected signed input, and quadratic characters of its product with k then agree with m3. The polynomial construction and sieve object files are byte-identical to the respective m3 objects.

## Cold and steady-state cost

There are 53,454 bytes of additional static arrays per loaded solver image. The table of 38 × 256 integer subset sums uses 38,912 bytes, the 49 × 39 prefix table uses 7,644, two 49 × 38 masks use 3,724, the sign-change masks use 38, and the 49 × 8 binary64 initial scores use 3,136. The native arm64 macOS once flag adds 16 bytes. These object sizes exclude linker padding and existing TIFA lookup tables. Initialization runs on the first eligible SIQS multiplier selection in each process. The per-input residue masks and candidate scores are temporary. The positive square guard can allocate a temporary GMP integer.

The resident runner loads the solver before starting its per-row timer. The first eligible call initializes the tables inside that timer. Subsequent calls in the same process reuse them. The benchmark runs warm-up inputs for each arm and bit width, then records full input parsing, splitting, product checks and A4 factor checks for each measured row. If warm-up reaches SIQS, per-row steady-state timings omit the cold build. Otherwise the first recorded call that reaches SIQS includes it. The correctness data below contain no speed measurements.

## Exact checks

Across the original 252 panel rows and two independent signed panels of 144 rows each, both mounts matched both native double scores bit for bit, both magnitudes, the sign, each selected residue, and each selected quadratic character. All 1,080 native comparisons required one exact finalist per sign. The 540 input rows include conditionally selected negative cases. The factor-base and prime window lengths at native settings were as follows.

| Bits | Factor-base size | Scoring primes including 2 | Eligible candidates per sign |
|---:|---:|---:|---:|
| 72 | 98 | 197 | 9–11 |
| 80 | 126 | 253 | 9–11 |
| 96 | 185 | 300 | 9–11 |
| 104 | 235 | 300 | 41 |
| 120 | 400 | 300 | 41 |
| 128 | 400 | 300 | 41 |

A further 3,564 comparisons varied the prime window and included inputs divisible by small primes and inputs of the form kq². Two fixed close-score examples sent two candidates on one side to exact scoring, one example for each sign. Three inputs demonstrably triggered the square guard. Another 112 comparisons below 72 and above 128 bits matched the original positive m0 and m3 selectors.

Four matched one-worker complete split checks covered positive and negative choices on both mounts with known factors. The full polynomial traces matched in order for each pair, and the diagnostic kernel checked 11,858 physical roots across 49 polynomial entries. In the general mount the positive example split before SIQS, so that pair has an empty trace. The balanced positive case and both negative cases entered SIQS.

The build entry point is `fused_build.py`, built against the same stock sources and archive as `signed_native_build.py`. Its positional inputs are the stock source build, expanded sieve directory, retained archive directory, reference build directory, m0–m3 general mount, m0–m3 balanced mount and output directory. Pass `--qa` and the corresponding diagnostic m0–m3 mounts to build the diagnostic version. The output is arranged as `general/m0` through `general/m4` and `balanced/m0` through `balanced/m4`. The production objects use the original build flags.

Run `python3 -B fused_check.py QA_MOUNT TUNING_GRID RUST_RUNNER A4_LIBRARY OUTPUT_JSON` in this directory to repeat the checks. The recorded counts, targeted inputs and trace hashes are in `fused_checks.json`. The exact sources, production and diagnostic binaries, A4, runner and tuning file are hashed in `fused_pins.json`.
