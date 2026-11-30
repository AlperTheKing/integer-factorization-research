# Matching one- and two-large-prime SIQS with smaller factor bases

The five reduced arms use the same Rust signed quarter-moment multiplier, scalar sieve and strict worker-cap implementation as the full-size controls. Reducing the number of factor-base columns can lower the number of relations a solver needs while making individual smooth or partially smooth relations less frequent. Comparing 1LP and 2LP at each fixed size measures how much the extra graph edges repay this change.

| Arm | Factor-base count | LP count | Individual endpoint bound |
|---|---:|---:|---|
| `one` / `two` | F | 1 / 2 | floor(KP) |
| `one_threequarters` / `two_threequarters` | floor(3F/4) | 1 / 2 | floor(KP) |
| `one_half` / `two_half` | floor(F/2) | 1 / 2 | floor(KP) |
| `two_half_k2` | floor(F/2) | 2 | floor(2KP) |

Here F is the already-rounded native full factor-base count and P is the actual terminal prime in the selected factor base. All five variants apply the count change immediately after the original signed multiplier selection on the full factor base. The ordinary polynomial prime count q, half sieve interval M, signed discriminant and scoring cascade therefore match for each modulus. The native solver recalculates its target as the reduced count plus one plus the original relation surplus. Its BIDS limit and omitted-small-prime selection follow the reduced count. A fixed q and M still allow the actual family choices to change with the eligible factor base. The ordinary native formulas then give R=L for 1LP and R=LP for 2LP, where the latter expression is the product of the endpoint bound and P. Both use max(nominal bound,2R) as their coarse sieve bound. [Policy transform](reduced_policy.h)

| Modulus bits | Full / three-quarters / half | q | M | Range of L in the half-size 2K arm, relative to the full-size L |
|---:|---:|---:|---:|---:|
| 144 | 851 / 638 / 425 | 7 | 12,032 | 82.95%–96.79% |
| 168 | 1,926 / 1,444 / 963 | 8 | 14,080 | 88.41%–93.04% |
| 192 | 3,610 / 2,707 / 1,805 | 9 | 20,992 | 89.60%–94.14% |

The last column describes the 36 fresh measured inputs. The 2K arm approximately restores L because P generally falls by more than half when the prime count halves. For every measured input and warm-up, the setup ledger records the individual values of P, L, R, k, q, M, relation target and both coarse bounds at each policy. [All 294 setup records](reduced-parameters.tsv)

## Builds and verification

The full-size timed controls retain their original release binaries under `/private/tmp/qs-twolp/{one,two}`. Each reduced production mount under `/private/tmp/qs-twolp-reduced/<arm>` exports the same GMP `parallel_factor(n,p,q,cap)` entry, with one constant arm identifier. The five mounts use byte-identical copies of the shared compiled SIQS core and Rust scorer. Only the factor setup reads the per-call policy. Worker threads receive the resolved master parameters. [Source transformation and pinned compiler options](reduced_build.py) · [Production SHA-256 hashes](reduced-build.json)

The companion core exports `reduced_setup(hex,mode,integer,real)`. It initializes the signed polynomial parameter state, constructs the actual native factor base and finalizes the exact bounds. It skips the subsequent sieve. On every one of the 42 fresh formal or warm-up cases, seven setup calls matched the original Rust selector for k, and the terminal prime matched an independent enumeration of primes with nonnegative quadratic character. Exact factor-base counts, q/M, bounds, targets and BIDS mode also passed on all 294 calls. Seven end-to-end smoke cases exercised all five reduced release wrappers, both worker caps, and three input widths on earlier independently labeled inputs. Each returned the known factor pair, with A4 v2 status 2 on both endpoints. [Setup checker](reduced_parameters.py) · [End-to-end check](reduced-check.json)

To reproduce these checks after preparing the full-size signed Rust quarter solver, A4 and the common Rust runner, run the following commands from this directory.

```sh
python3 -B reduced_build.py
python3 -B reduced_parameters.py
python3 -B reduced_check.py
```
