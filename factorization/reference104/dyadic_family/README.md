# Choosing the sign of a quadratic-sieve multiplier

On two independent sets of 48 balanced semiprimes, choosing the sign and magnitude of the quadratic-sieve multiplier from the modulus reduced complete single-worker time by **10.3% and 21.0%** against the fastest measured reference in each set. The inputs had 80, 96, 120 or 128 bits, and the fixed score favored a negative multiplier on all 96. That condition held for **92 of 768** separately generated background products. On two unfiltered sets of 96 balanced products each, single-worker time fell by **1.8% and 4.5%**. All times include finding both factors, checking their product and testing each with A4 v2. [Protocol](signed_confirmation.md) · [Replication design](signed_replication.md) · [Results](complete_comparison.tsv)

## Complete factorization

Each cell gives the mean of the per-input median wall times over six rotations, in microseconds. The control column takes the fastest existing fixed service for that entire panel and worker count. For the first scalar negative panel this was tuned TIFA with its balanced hint. The other rows used direct SIQS with general TIFA recovery. All candidate and control services received the same modulus for a given comparison. The signed arm used the balanced hint for every input. Two workers cooperate on one modulus. Intervals resample the inputs within bit-width strata, holding the named control fixed. They quantify sampling variation within each panel. [Reference selection and interval calculation](complete_comparison.py) · [All services and widths](signed_summary.tsv)

| Input class | Workers | First control / signed (µs) | First speed ratio (95% interval) | Replication control / signed (µs) | Replication speed ratio (95% interval) |
|---|---:|---:|---:|---:|---:|
| Score selects negative, 48 per panel | 1 | 1,273.8 / 1,142.8 | 1.115 (1.058–1.189) | 1,387.3 / 1,096.1 | 1.266 (1.178–1.364) |
| Score selects negative, 48 per panel | 2 | 891.0 / 815.6 | 1.092 (1.051–1.145) | 950.9 / 797.1 | 1.193 (1.126–1.268) |
| Unfiltered balanced, 96 per panel | 1 | 1,163.8 / 1,142.5 | 1.019 (1.003–1.039) | 1,181.3 / 1,128.4 | 1.047 (1.014–1.088) |
| Unfiltered balanced, 96 per panel | 2 | 814.8 / 822.5 | 0.991 (0.976–1.007) | 833.3 / 805.7 | 1.034 (1.009–1.065) |

The scalar comparison included stock TIFA, both general and always-balanced tuned TIFA, direct SIQS with recovery, mainline msiqs, FLINT and PARI. A separate rotated run added scalar YAFU and Kleinjung MPQS. The signed candidate remained the fastest on average in both sign-selected samples. For those inputs the YAFU times were 3,205 and 3,545 µs, Kleinjung took 2,595 and 2,940 µs, and direct SIQS took 1,270 and 1,384 µs. The two-worker comparison used stock TIFA, both tuned hints and the direct parallel sieve. Intervals and rankings apply to these implementations, this host, and the indicated input distribution. [Supplementary experiment](additional_controls.py) · [YAFU and Kleinjung build](../order_geometry/ref.md)

The timing panels used two seeds and 12 sign-selected products per width and seed. The independent backgrounds had 55 negative selections in 384 products and 37 in another 384. Neither frequency calculation used the panels enriched for negative choices. On a separate 144-product mixture including asymmetric factors, the signed general service averaged 937.1 µs versus 960.2 µs for ordinary general TIFA. Dispatch and factor balance affect the result. [First background](signed_prevalence.tsv) · [Second background](replication/signed_prevalence.tsv) · [Per-arm measurements](signed_summary.tsv)

These timings used a resident process on a shared arm64 macOS host. The raw data include CPU time and available host utilization readings. A single request in a newly launched process was also measured 480 times on a stratified sample of 32 inputs. Including launch and teardown, the mean fell from 4.998 ms for balanced TIFA to 4.950 ms with sign selection. The warm-service gains have less effect on this one-request use case. [Cold requests, scope and memory](cold.md)

## Why the sign matters

For a polynomial with discriminant parameter $D=kN$, reducing the square identity modulo $N$ works with either sign of $k$. A negative sign can admit more small-prime divisors into the factor base, while making the sieve polynomial positive and increasing its typical absolute value. Minimizing the continuous mean log norm gives target scales of 1.5434 for positive and 2.3311 for negative discriminants. The optimized negative model pays an extra 1.125655 natural-log units. The candidate chooses negative when its excess Knuth–Schroeppel score clears this penalty. The integral fixes the model's threshold. Factoring speed still depends on the actual relations and their dependencies. [Derivation and prior work](sign_geometry.md) · [Native algorithm and four independently checkable gcd witnesses](signed_native.md)

The selected release uses the ordinary sequential scorer for the two signs. A single-pass implementation returned the same signed multipliers across the three input manifests, required 52.2 KiB of additional process state, and took slightly longer in the replication. [Single-pass arithmetic and equivalence checks](fused.md) · [Cold-process comparison](cold.md)

The original powers-of-two coefficient experiment selected ordinary SIQS at every width and both worker counts in training. On 144 holdout inputs the best of the three dyadic variants took 1,030.8 µs against the ordinary 961.1 µs on one worker. Exact elimination of duplicate sieve positions reduced the standalone search from 12,828,672 positions to 7,127,040 while preserving all 10,260 distinct accepted rows. They produced zero square dependencies. These experiments distinguish improvements in the number of sieve positions from improvements in complete factorization. [Coefficient arithmetic](math.md) · [Native SIQS changes](native.md) · [Standalone Rust families](family.md) · [Duplicate-row experiment](dedup.md) · [Measurements](summary.tsv)

## Reproduce a complete request

The Rust runner accepts one hexadecimal modulus per line. Build the runner and the A4 library using the linked instructions, then build the two signed providers. Set the tuning directory for the input width. The example below uses the 80-bit grid. On the archived release both worker settings return factors `b4835631e7` and `be270953d7`. [Runner construction](../order_geometry/build.py) · [A4 v2 library and source hashes](../pairproof/a4_build.py) · [Signed provider build commands](signed_native.md)

~~~sh
export A4PAIR_LIB=/path/to/liba4pair.dylib
export PAIRPROOF_REFERENCES=/path/to/signed-balanced/m3
export TIFA_TUNING_DIR=/path/to/trained/grid
echo 8615008ee74331b0ce01 | "$RUNNER" retained1
echo 8615008ee74331b0ce01 | "$RUNNER" retained2
~~~

The shared A4 v2 library uses prime-expected order and a per-test false-acceptance target of $2^{-128}$. The timed runner calls it on each recovered factor and accepts either its prime or probable-prime verdict. Separate PARI proofs supply the ground truth for the benchmark. A library-boundary check against the released runner exercises both worker caps and all scalar controls, including a deliberately supplied composite cofactor whose product is correct. [Boundary checks on the measured binary](a4-acceptance.json) · [Test driver](../cofactor_strategy/engine_check.py) · [A4 bridge](../pairproof/a4_bridge.c)

Across the three manifests, A4 v2 returned probable prime for all 1,080 distinct factors of 540 products. PARI independently proved each factor prime. The archive check replays the products and labels for 78,672 resident requests and 480 fresh-process requests, and reproduces the timing summaries. [Input generation](signed_panel.py) · [Archive checker](archive_check.py)

Run the summaries from this directory. The timing scripts accept the provider directories specified in their help. Temporary subset paths in a timing manifest identify the rows obtained by filtering the indicated panel on its group column. [Matched comparisons](compare_signed.py)

~~~sh
python3 -B report.py summary . summary.tsv
python3 -B signed_summary.py . signed_summary.tsv
python3 -B complete_comparison.py
python3 -B archive_check.py
~~~
