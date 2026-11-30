# Early factor search and terminal sieve on ordinary integers

We timed complete factorizations of uniformly drawn integers, including even inputs, primes and powers. For each original integer the solver returns all prime factors and their multiplicities. A4 v2 tests every distinct final factor and the service checks the reconstructed product. PARI independently proved the expected primes before timing. Each service received the original integer alone. The principal one-worker timings used one host and no explicit core pinning. Three disjoint populations comprised 240 inputs, with 8,640 timed calls and 45,520 A4 checks. The resident-process throughput tests used subsets of these inputs. [Population](fresh_ordinary.py) · [Measurement protocol](protocol.md) · [Audited results](service_audit.json)

## Independent confirmation

A second 96-input experiment crossed both choices inside the same binary and tested all four combinations. On 64 fresh 176–224-bit integers, stock TIFA averaged 29.99 ms and the original early search with paired TIFA sieve led at 27.93 ms (1.074×). On 32 fresh 160–240-bit integers, stock TIFA averaged 190.12 ms and the original early search with full msiqs led at 154.34 ms (1.232×). The joint GMP-ECM and msiqs policy took 41.01 and 202.87 ms. All 2,304 requests matched their independently verified labels. [Paired results, intervals, input sensitivity and memory](cross_results.md)

## Finite elliptic-curve search and independent solvers

The primary population U/V contained 64 integers of 176, 192, 208 and 224 bits. The transfer population W/X contained 32 integers of 160, 200, 232 and 240 bits. All 4,224 calls across eleven configurations and four interleaved rotations completed within the 12-second limit, with 22,220 A4 checks and zero PARI fallbacks. The following values are averages of per-input median request times on one software worker. Each process warmed on 3 before receiving its timed input. The full table includes startup and warm-up, CPU time and peak memory. [Per-input data](service_medians.tsv) · [All configurations](service_summary.tsv) · [Paired, width-stratified intervals and leave-one-out analysis](service_ratios.tsv)

| Complete method | U/V mean ms | W/X mean ms | U/V peak MiB | W/X peak MiB |
|---|---:|---:|---:|---:|
| Stock TIFA | 83.29 | 22.26 | 131.3 | 29.5 |
| Paired TIFA, original finite prepass | 82.13 | 21.47 | 131.4 | 29.6 |
| Paired TIFA, original p−1 followed by GMP-ECM | 57.98 | 33.10 | 51.9 | 30.0 |
| Original prepass, full msiqs with the existing q9 option | 66.88 | 21.98 | 25.4 | 14.8 |
| Complete Rust Yamaquasi Auto | 267.51 | 118.17 | 41.0 | 32.5 |
| Paired TIFA, p−1 alone in the prepass | 162.57 | 1,001.52 | 130.6 | 139.1 |
| Paired TIFA, finite prepass disabled | 521.79 | 2,126.80 | 139.5 | 175.7 |

Replacing the native ECM schedule while retaining its nominal curve counts and stage bounds gave a stock-TIFA-to-candidate ratio of 1.436 on U/V (paired 95% interval 0.705–3.083). One 224-bit even input accounted for 2,295.8 ms of savings. Its 223-bit cofactor exhausted 93 stock curves before reaching the sieve. GMP-ECM found a 71-bit prime on its 72nd curve. Removing that input reversed the ratio to 0.805. On W/X the same ratio was 0.673 (0.501–0.759). The msiqs terminal gave ratios of 1.245 (1.063–1.301) and 1.013 (0.966–1.035). These intervals measure input-sampling uncertainty at these widths. GMP-ECM and msiqs are existing algorithms and industrial implementations. The complete comparison measures their integration choices on a single host. [Which inputs changed the ranking](early_attribution.md) · [Observed early passes and sieve entries](route_results.md) · [Early arithmetic and curve budget](native.md) · [Independent complete solver](yama.md) · [Terminal alternatives](cross_native.md)

## Order coverage and saturation

For a stride of 65, the two signed degrees in each comparison cover every order up to 2,112 in the dense 1,088-comparison grid. Promoting the group element and pairing the large prime divisors of these degrees reduces the table to 201 comparisons. For that particular fixed table, the minimum positive promotion exponent covering every integer degree through 2,112 is 1,314,147,421,179,264,672,000 (71 bits). There is an exact certificate for the minimum. If promoted comparisons saturate the modulus, replay the appropriate original comparisons to recover any originally available proper split. A minimum exponent for a fixed table optimizes a divisibility condition. Kernel and full-service measurements evaluate its cost. Prime relocation and matching have precedents in stage-two ECM and p−1. [Proof, literature and counterexamples to omission of recovery](primitive_math.md) · [Exact minimum certificate](primitive_math_degree.json) · [Rust implementation](primitive.rs) · [Differential tests](primitive_check.json)

The 201-row short-exponent implementation averaged 24.03 µs per archived terminal operand, against 56.77 µs for the original dense grid and 8.63 µs for TIFA’s Montgomery p−1 at equal nominal bounds. All 55 inputs were misses for all three kernels. Equal nominal bounds permit different local-order coverage. The longer promotion split an additional test case with an order outside the guaranteed interval. [Kernel results and verified counterexample](micro_results.md) · [Complete kernel table](cover_clock_summary.tsv) · [Paired kernel intervals](cover_clock_ratios.tsv)

The order-search probes found zero fixed-base factors on the 55 eligible archived terminal operands. The operand-stride versus disabled full-solver ratios were 1.000 on U/V and 1.001 on W/X. A constructed example distinguishes the strides but comes from a family with a direct square-root solution. Concentrating on 20–40-bit factors that survived the existing early search could save at most 0.27% of the measured total time on the archived population, even if solving those particular cases became free. [Historical cost profile](profile.md) · [Group orders and expected split counts](math.md) · [Controlled stride experiment](stride.md)

There is also a finite compression bound for TIFA's actual stage-two roster. At the native p−1 bounds 315/15,750, a divisibility witness exists for every deleted row of a minimum 1,255-row subset of the original 1,320. It preserves which prime orders are covered. Repeated prime factors can have different valuations in the product gcd after deletion. Generating the table alone does not establish a complete factorization speedup. [Proof for the native wheel](wheel_support.md) · [Roster counts](wheel_counts.tsv) · [Independent arithmetic witness](wheel_audit.json)

## A separate 48-input test of the mathematical search

On 48 additional uniform integers of 176, 200, 224 and 240 bits, the prespecified dense operand-stride search averaged 126.25 ms end to end. Its promoted primitive cover averaged 125.90 ms, a ratio of 1.003× (paired 95% interval 0.997–1.007). The search-disabled reference took 126.02 ms. Full msiqs behind the original prepass averaged 100.77 ms, with 27.81 MiB peak RSS versus 186.22 MiB for the disabled reference. The paired interval for their time ratio was 0.947–1.330. Every one of the 2,112 requests completed and matched the expected factors, with 11,396 A4 checks. The roster for this full-solver trial was fixed before the two 201-row variants were available. Their separate stage measurements appear above. [Holdout design](cover_holdout_protocol.md) · [Complete results](cover_holdout_summary.tsv) · [Paired intervals](cover_holdout_ratios.tsv)

## Throughput of independent integers

On a fixed 32-number subset of U/V, TIFA’s original early search with the paired sieve processed 7.18 inputs/s with one resident process and 11.23 with two. The GMP-ECM early search gave 12.84 and 17.07 inputs/s, and the original early search with an msiqs terminal gave 9.04 and 14.34. This subset includes the 223-bit residual responsible for the early-search reversal. The stage-disabled and operand-stride variants both gave about 7.18 and 11.2 inputs/s. Each process ran one worker and took a fixed round-robin queue. Wave time includes startup and validation in the coordinator. All 40 waves and 1,280 outputs passed, with 6,720 A4 checks. [Queue size, timing and memory](throughput_summary.tsv) · [Paired block results](throughput_ratios.tsv)

On a separate 32-number queue from AA/AB the native early search with paired TIFA sieve went from 38.91 to 58.21 inputs/s and the same early search with an msiqs terminal from 37.31 to 58.56. Peak sums for the latter two-process run were 30.39 MiB, compared with 53.25 MiB for paired TIFA. [Independent queue results](cross_results.md#independent-input-throughput)

## Running the experiments

The upstream artifacts, exact compiler commands and library hashes are recorded in the native, Yamaquasi, stride and crossed-driver build receipts. The host uses the same installed GMP across applicable services. Rust additions use scalar arithmetic. The underlying libraries include native C implementations. Restoring archived build paths or rebuilding and generating new manifests is required on another host. The archived manifests describe the original binaries.

The experiment scripts accept `freeze` and `run` for the U/V/W/X service and the independently generated crossed service. Run their analysis scripts after collecting every rotation. The Y/Z roster was fixed separately. Labels for the new populations used a 256 MiB PARI stack after the initial 16 MiB allocation proved insufficient. Every original draw was retained. [Crossed holdout protocol](cross_protocol.md) · [Y/Z protocol](cover_holdout_protocol.md) · [Stage comparison protocol](cover_protocol.md)

An empirical calculation on the independent 96-input factorial panel gave a cost-free selector all four complete timings on each integer. Even this hindsight choice could improve on the best fixed implementation by only 1.063× on AA/AB and 1.047× on AC/AD. Larger gains on these measured inputs require a different arithmetic path or switching within a solve. [Routing headroom](cross_ceiling.tsv)
