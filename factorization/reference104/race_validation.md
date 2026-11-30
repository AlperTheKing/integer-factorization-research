# Exact factor-pair verification cost

The frozen two-panel confirmation contains 288 synthetic products, with 24 instances of each width and factor-size combination. This replay supplies a known divisor to the same native `race_verify` function that the Rust solver calls when a worker produces a candidate. The function parses two hex strings, checks divisibility, computes the complement, proves both factors prime using FLINT, and writes the complementary factor in hex.

The resident scalar Rust probe performs 24 warmup calls on 12 disjoint products. It then shuffles the 288 study inputs in each of five rounds with seed 719911. The supplied divisor alternates between the smaller and larger factor on every successive round for each product. The initial side alternates across sample indices, giving 720 calls per orientation. All 1,440 calls succeeded and returned the expected complementary factors. The timer starts immediately before the native call and stops at its return. The Rust result comparison lies outside the timed interval. No search for a factor takes place.

For each input, take the median duration across its five calls. The validation column is the arithmetic mean of these 288 medians or the indicated subset. The solver column applies the same per-input aggregation to the four earlier `prior_switch` calls per input. This solver runs the original two-worker race at 96 and 112 bits and the retained two-worker general solver at 128 bits. All three widths call `race_verify`.

| Scope | Products | Standalone validator, µs | Full solver, µs | Full / validation |
|---|---:|---:|---:|---:|
| All | 288 | 69.730 | 427.243 | 6.127 |
| 96 bits | 96 | 1.628 | 134.037 | 82.309 |
| 112 bits | 96 | 60.232 | 324.187 | 5.382 |
| 128 bits | 96 | 147.329 | 823.506 | 5.590 |
| Larger factor ≤64 bits | 96 | 0.957 | 780.551 | 815.960 |
| Larger factor >64 bits | 192 | 104.116 | 250.590 | 2.407 |
| Larger factor ≤80 bits | 168 | 1.617 | 478.298 | 295.83 |
| Larger factor >80 bits | 120 | 165.088 | 355.767 | 2.155 |
| 128 bits, 20-bit smaller factor | 24 | 266.019 | 291.240 | 1.095 |
| Balanced factors, all widths | 72 | 1.011 | 977.797 | 967.171 |

The last column estimates how much the complete solver could gain if search took zero time and it still incurred the measured validation latency. Both timings come from separate runs. Clock resolution, cache state and machine load can affect the estimates. A different exact verification algorithm can change that cost. The summary also includes `retained2`, which uses the same FLINT proofs and compares the factor product with the input in its native wrapper.

The larger-factor sizes on either side of the observed jump are 80 and 86 bits. The linked FLINT implementation uses the fixed-base Sorenson–Webster bound 3,317,044,064,679,887,385,961,981 in `src/ulong_extras/ll_is_prime.c`. On this panel its 70-, 76- and 80-bit primes fall within that fast deterministic branch. All 86-bit and larger primes need the general proof path. This explains why the one-word boundary alone is too coarse for this data.

The freeze file records the hashes of the original input panel and native library, the probe source and executable, and the scheduled replay. For the full solver comparison the confirmation raw call archive has SHA-256 `b8508a518793f20fa41cf882c713d9ca7fd824a53d52f57f8019cf4d36b9027a`. To repeat the measurement in the original build environment, run `python3 race_validation.py run`. Use `python3 race_validation.py summarize` to summarize the existing replay. Both commands accept `--native`, `--study` and `--out` to select the associated directories. The archive and all detailed group values appear in `race_validation-calls.tsv.gz` and `race_validation-summary.tsv`.
