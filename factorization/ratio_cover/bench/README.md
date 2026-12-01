# Word-sized factorization with ratio-conditioned Hart multipliers

**The strongest matched comparison found no clear gain over a prior greedy policy.** On 1,024 new balanced 40-bit products the four-bin rough-odd schedule took 0.316 µs for extraction and 1.704 µs including A4p, versus 0.332 and 1.719 µs for a pooled, prime-trained schedule using the published greedy construction. The paired extraction ratio was 1.050× (95% interval 0.988–1.116); the inclusive ratio was 1.009× (0.998–1.020). With both schedules using four public bins, rough-odd training and prime training took effectively the same time, 1.0005× inclusive (0.992–1.008). All menus had the same 32,768-example training budget, multiplier range, wheel and fallback. This control accounts for the apparent edge over fixed multipliers. [Matched protocol](training-law.md) · [Prior-art reconstruction](../oracle/prime-training.md) · [Paired intervals](paired.tsv)

For 512 newly generated, exact 40-bit products of two independent 20-bit primes, the four-bin schedule of first-position square tests took **0.283 µs** per factor pair and **1.379 µs** including reconstruction and two A4p checks. A native implementation of the Harich–Neumann two-multiplier Hart method took **0.800 µs** and **1.893 µs** on the same inputs. The corresponding speed ratios were **2.83×** (paired input-bootstrap 95% interval 2.39–3.41) for extraction and **1.37×** (1.31–1.45) for the full service. This result concerns a known factor-width distribution, preinitialized tables, a single host and scalar execution. The stress panels show the cost of getting the distribution wrong. [Paired comparisons](paired.tsv) · [All supplementary timings](supplement_summary.tsv)

| Exact product width | Inputs and factor widths | Method | Front-end splits | Mean extraction, µs | Mean with A4p, µs |
|---|---|---|---:|---:|---:|
| 40 | 512, 20 × 20 | Four N bins, 512 entries | 495 | 0.283 | 1.379 |
| 40 | same | Four bins and geometric skip | 495 | 0.301 | 1.399 |
| 40 | same | One menu trained on 2,048 pairs | 468 | 0.431 | 1.528 |
| 40 | same | Analytic coverage score | 480 | 0.516 | 1.618 |
| 40 | same | Harich–Neumann full | 512 | 0.800 | 1.893 |
| 40 | same | Harich–Neumann, 512 then fallback | 317 | 1.130 | 2.224 |
| 40 | same | Fermat with a mod-256 wheel | 265 | 1.311 | 2.411 |
| 40 | same | Direct scalar Edwards | — | 1.749 | 2.844 |

The analytic coverage score and the 2,048-pair menu also ran at 48, 56 and 60 bits. At 56 and 60 the 512 available probes leave most of the work to the existing fallback. The separate 32-bit sample produced 0.069 µs extraction and 1.166 µs inclusive for four bins, versus 0.151 and 1.245 µs for wheel Fermat on the same 256 products. Conventional FLINT factorization, FLINT SQUFOF and Hart one-line, and Smith's YAFU Lehman implementation were timed together with the earlier 2,048-pair menu on an additional 128 balanced products apiece at 32 and 40 bits.

## What the schedules exploit

For N = pq and k = ab, the exact integer s = ap + bq gives a square s² − 4kN = (ap − bq)². A single tested abscissa for k may capture multiple possible factor ratios. Set r = q/p, t = a/b. The difference between this sum and 2√(kN) is 2√(kN)·[cosh(log(t/r)/2) − 1]. If g is the distance from s to the preceding admissible abscissa mod the wheel, s is the first admissible abscissa precisely when this difference is less than g. The resulting log-ratio half-width is approximately 2√g/(kN)^(1/4).

For equal-width factors below U = 2^(w/2), q/p < U²/N. The analytic schedule scores all coprime split centers within an approximation to this interval, weighting by k^(−1/4) and the mean square root of the preceding wheel gap, conditional on N mod 64. It builds 512-entry schedules keyed by public leading bits and N mod 64. Scores approximate coverage and count overlapping intervals independently. The second approach counts marginal coverage of previously uncovered synthetic pairs; a saved schedule indexed by the two public bits after the leading bit specializes to four ratio ranges. The model needs neither factor of the number under test. The third approach skips impossible candidates under the factor-width assumption, with the certificate derived in the [oracle note](../oracle/geometry.md). It preserves all 495 front-end splits on the independent sample, but increased total time there.

Smith's Lehman implementation, Hart's one-line method, Harich's ratio-matched smooth multipliers, Neumann's greedy multiplier chains and this repository's previous m(k)/k^(1/4) rule precede this experiment. The parts compared here are the precise public-input conditioning, training distribution, wheel and measured service costs. The timings do not establish a new asymptotic factorization bound. [Hart, 2012](https://wrap.warwick.ac.uk/id/eprint/54707/1/WRAP_Hart_S1446788712000146a.pdf) · [Harich's smooth-multiplier code](https://github.com/ThiloHarich/factoring/blob/master/src/main/java/factoring/hart/HartSmoothMultiplier.java) · [Harich–Neumann two-multiplier method](https://github.com/TilmanNeumann/java-math-library/blob/master/src/main/java/de/tilman_neumann/jml/factor/hart/HartFast2Mult.java) · [Neumann’s greedy chain generator](https://github.com/TilmanNeumann/java-math-library/blob/master/src/test/java/de/tilman_neumann/jml/factor/hart/HartMultiplierChainGenerator.java) · [Earlier analytic score](../../hyper104/coverage.md)

## Measurement and scope

The generator rejects uniformly drawn odd candidates until both factors are primes of prescribed bit lengths and their product has the prescribed bit length. Within a panel all N are distinct. The solver reads only N. The two prime labels are verified by trial division in the audit, separate from timing. A rejected pretest invokes native YAFU scalar Edwards, then native FLINT on failures. Every reported timing includes this fallback when needed. All inclusive results additionally check both factors through the repository's A4p shared-library interface and verify their product exactly. Measurements are means of per-input medians across three passes, with method order rotated. The intervals resample the input pairs with replacement and recompute the ratios of means. System-wide idleness and core pinning were unverified. Different host scheduling, compiler choices or JIT performance may shift these wall times. The intervals measure variation across sampled inputs on this host; they exclude between-host and between-run uncertainty. The optimized Hart control implements the authors' arithmetic and policy in native Rust; upstream JVM timings remain unmeasured.

On the postselected comparison panel, the fastest applicable conventional 40-bit control across balanced inputs was generally full two-multiplier Hart. Four-bin factorization lost all four deliberately unbalanced classes. On the same 40-bit public width, 12+28-bit products benefit markedly from cube-root trial division; the full Hart method led on 15+25, 18+22 and 19+21 compared to the four-bin method. The fallback ensures valid output even when the factor-width promise fails. [Per-class results](supplement_summary.tsv) · [Public N location bins](location_bins.tsv)

For the independent 512 balanced products, processing a batch with one and two prewarmed workers took 0.735 and 0.404 ms for the four-bin menu (1.82× throughput). Full two-multiplier Hart took 1.027 and 0.567 ms (1.81×). Timing includes request transport, reconstruction and A4p. The worker measurements distribute independent products, and provide no evidence of parallel acceleration for one input. [Balanced throughput](location_throughput.tsv) · [Mixed-width throughput](throughput.tsv)

The corrected analytic table builder takes about 210 ms, reserves 4,219,904 bytes of rows and jump entries including the three comparator menus, and peaked at 29.3 MB of process RSS. The initial builder took 237 ms and left 1,073,767,424 bytes reserved, recycling the oversized temporary ranking as each final menu. Its measured peak RSS was 1.10 GB. The compact builder produces the identical hash of all ordered multipliers and roots. All 20,736 rerun factor pairs and success paths matched the original. On this repeat, four-bin extraction and inclusion took 0.284/1.378 µs versus 0.742/1.837 for full two-multiplier Hart, giving 2.61× extraction and 1.33× inclusive. The matched training-law run never initializes the analytic tables. The original raw studies are retained. Set LEGACY_ROWS=1 to rebuild the initial layout. [Table reservations and peak process memory](layout.tsv) · [Compact rerun timings](dense_location.tsv.gz) The width-only trained menus took about 84 µs to parse and initialize along with the supplemental wheel tables. Their packed multiplier/root rows and primary lookup table occupy 73,728 bytes; the benchmark also keeps a 65,536-byte Fermat lookup. Four shape bins at 32 and 40 bits require 65,536 bytes of multiplier/root rows, accompanied by a 1,048,576-byte optional skip table in the measured binary. Building these plus shared lookup tables cost about 1.42 ms in total. Two-multiplier Hart initialized its roots, trial and congruence tables in about 3.13 ms and occupied 33,575,696 bytes of table payload. Allocation overhead and executable code are separate; the first query pays initialization for every table it uses. Fallback libraries and offline generation of the saved training menus are distinct costs. [Analytic setup runs](setup.tsv) · [Specialist setup](specialist_setup.tsv) · [Shape-table setup](location_setup.tsv)

## Reproduction

Run from this directory with native FLINT, GMP, A4p and scalar YAFU objects provisioned as in the [shared native benchmark](../../divisor_moments/octahedral/wide/). The build scripts accept the paths as environment variables and compile generic Rust with both autovectorizers disabled. The supplemental build expects the pinned Smith LehmanClean source hash. Pass OUTPUT to choose the path of each binary. The host ran Darwin arm64 with rustc 1.100.1, FLINT 3.7.0, YAFU revision aa04cda61605377f0bc1ea12c167d45aa9ebe0d0, A4 bridge revision c2f7a3f89502dad6950535a50326cb00618bf7d9 and GMP 6.3.0. The native comparator code and A4p retain their compiled implementations.

```sh
sh build.sh
/tmp/ratio-cover-bench check
/tmp/ratio-cover-bench bench primary_inputs.tsv
sh build_supplement.sh
/tmp/ratio-cover-supplement small fresh_inputs.tsv
SPECIALIST=1 OUTPUT=/tmp/ratio-cover-specialist sh build_supplement.sh
/tmp/ratio-cover-specialist specialist specialist_inputs.tsv
LOCATION=1 OUTPUT=/tmp/ratio-cover-location sh build_supplement.sh
/tmp/ratio-cover-location specialist location_inputs.tsv
python3 throughput.py /tmp/ratio-cover-location location
TRAINING_LAW=1 OUTPUT=/tmp/ratio-cover-law sh build_supplement.sh
/tmp/ratio-cover-law law law_inputs.tsv
python3 audit.py
```

The primary single-query kernel passed 106,368 checks against integer-root and divisor reference evaluations. Together the timing archives contain 152,448 completed factor-pair measurements. The stored archives contain every returned factor, process-order slot, extraction duration and inclusive duration. [Primary protocol](protocol.md) · [Supplement](supplement.md) · [Specialist controls](specialist.md) · [Four-bin protocol](location.md) · [Independent oracle](../oracle/)
