# Verifying factors with A4 v2 while comparing two sieve changes

Each factoring method receives a generated integer N. After it returns two integers, the shared driver checks that they are distinct proper factors and that their product is exactly N. It calls A4 v2 on each factor with the prime-first order and a 2⁻¹²⁸ error target. A verdict of 1 records a proven prime and 2 records a probable prime. Any composite or error verdict fails the request. The harness compares the answers to prime labels independently proved by PARI. The independent prime proofs happen during input generation. [Verification code](../wider_sign/verify.c) · [Pinned prime-first build](../pairproof/a4_build.py) · [Timer and rejection tests](split_runner-check.json)

The Rust driver records total request latency, time inside the factoring backend and time inside the two A4 calls. The total includes product checks, hexadecimal input and output conversion and other per-request work. The clocks are nested within the same call. The common verifier and input-specific setup count for every method. [Split timer](split_runner_build.py) · [Measurement protocol](protocol.md)

## Measured request times

All 3,120 timed factorizations returned the labelled pair. A4 v2 gave the probable-prime verdict in all 6,240 factor checks. The 80 distinct balanced products range from 144 to 192 bits and have 72–96-bit prime factors. Each entry is the mean of the per-product median latencies in milliseconds. Each product had three measurements per method and worker setting. [Inputs](inputs.tsv) · [Full requests and nested timings](calls.tsv.gz) · [Results by width](summary.tsv)

| Factoring method | One worker, ms | Two workers, ms |
|---|---:|---:|
| Signed quarter-moment msiqs | 72.264 | 41.024 |
| Same method with residual reuse | 72.157 | 40.580 |
| Flat threshold through block scanner | 73.166 | 41.610 |
| Geometry-dependent threshold | 77.971 | 45.562 |
| Signed TIFA | 78.415 | 44.285 |
| Upstream msiqs | 76.219 | 40.586* |
| FLINT general factorization | 202.367 | — |

\* Upstream's public two-worker option has two sieve threads and a coordinating thread. The signed mainline variants use one calling worker and one background thread. The near tie between upstream and residual reuse at this setting is descriptive. Signed TIFA had the lowest latency at 144 and 156 bits with either worker setting. [Scheduler accounting](../mainline_moment/thread_pool.md)

Residual reuse divided the original time by **1.0015** on one worker (paired 95% interval **0.9975–1.0052**) and by **1.0109** on two (**1.0060–1.0161**). The different threshold increased time by 6.6% and 9.5%, respectively, relative to its flat scanner. Neither modification cleared a 5% improvement over its matched control. For the original signed method the two final A4 calls together took 81.00 µs on the one-worker path and 80.42 µs on the two-worker path, 0.11% and 0.20% of the respective mean request times. The separately measured verifier comparison found 66.66 µs for prime-first A4, 107.01 µs for SQFT3 and 195.57 µs for 64-round Miller–Rabin on the same factor pairs. [Paired factoring intervals](ratios.tsv) · [Standalone verifier measurements](a4_pair_summary.tsv)

One-worker median block peak RSS was 6.59 MiB for original signed msiqs, 6.69 MiB with residual reuse, 6.64 MiB for the flat scanner and 6.66 MiB for the geometry gate. Processes ran sequentially on the same arm64 macOS host without exclusive CPU reservation. The system-wide utilization counter produced readings in 156 of the 195 blocks, with a median of 7.68% and a maximum of 32.89%. Intervals resample inputs and describe this panel on this host. [Resource records](blocks.tsv) · [Measurement pins](measurement-pins.json)

## Why change the sieve

The quadratic sieve seeks values of a polynomial that divide into sufficiently small primes. Classical variations omit some small-prime hits when building the sieve, adjust the reporting threshold, and accept partial factorizations with one large prime. Two partials with the same large prime can contribute a usable relation. This creates a tradeoff between the expense of testing candidate positions and the number of relations that can be used to find a dependency. [Pomerance, Smith and Tuler](https://math.dartmouth.edu/~carlp/pipeline.pdf) · [Alford and Pomerance](https://math.dartmouth.edu/~carlp/implementing.pdf) · [FLINT's implementation](https://flintlib.org/doc/algorithms/number-theory/quadratic-sieve.html)

Two changes were evaluated on the signed quarter-moment msiqs implementation. Residual reuse preserves the selected positions and stores the signed norm's magnitude after the small primes are removed, so the evaluator can reuse that work. In 44,050 serial evaluations the original and reused paths gave identical ordered traces. The position-dependent gate changes which positions reach the exact filter using the first polynomial of each family. A flat variant runs the same block scanner with a constant threshold. The two changes have different matched controls. [Residual reuse](cache.md) · [Position-dependent gate](geometry.rs) · [Exact sieve counters](profile.md)

An exploratory count on a separate panel explains why recovering more candidates need not accelerate factoring. Exhaustive division at 6,029,312 positions found 57 fully smooth values. The native filters already captured 54. A midpoint norm adjustment together with a correction for powers of two increased the admissible count from 237 to 266 and the fully smooth count from 54 to 55. Every admissible partial had a distinct large-prime label within its input's first 16 polynomials. Later polynomials can supply matching labels. The complete timing panel uses a separately specified 32-block gate. [All positions and selectors](theory.md)

## Reproduction

Start with the pinned GMP/A4, signed Rust quarter-moment msiqs and TIFA providers and the resident reference driver. The recorded driver and native factoring-provider builds target the arm64 macOS study host. The small Rust scoring function targets a generic CPU with loop and SLP vectorization disabled. GMP supplies the arithmetic for both matched variants. [A4 build](../pairproof/a4_build.py) · [Rust multiplier build](../mainline_moment/README.md) · [TIFA provider](../wider_sign/moment_build.py) · [Driver dependencies](../wider_sign/runner.md)

From this directory run the following with an unused scratch directory for a new timing run. The panel generator checks an existing manifest byte for byte. Durations depend on the host.

```sh
python3 -B panel.py
python3 -B split_runner_build.py --check
python3 -B cache_build.py --qa
python3 -B cache_check.py
python3 -B geometry_build.py
python3 -B geometry_check.py
python3 -B benchmark.py /tmp/sieve-norm-confirmation
python3 -B analyze.py
python3 -B a4_pair_compare.py prepare
python3 -B a4_pair_compare.py run
python3 -B a4_pair_analyze.py
```

The separate verifier report includes the default A4 work order, the paired intervals and the status checks. [A4, SQFT3 and Miller–Rabin comparison](a4_pair.md)
