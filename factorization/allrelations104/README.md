# Earliest factor-producing relations in classical MPQS

The working two-large-prime variant factored 132 new balanced semiprimes between 72 and 104 bits. Its best new configuration took 261.13 µs per input. With the extension disabled, the same native build took 254.88 µs. All 8,448 timed calls returned both verified prime factors. The independently compiled classical control took 269.05 µs. The comparison within the same build makes the cost of the extension visible. [Service, resource accounting and raw data](service.md)

The offline experiment shows why the method looked promising. Across two disjoint 33-input panels, accepting up to two external primes per relation advanced the first factor-producing polynomial on every input. The total fell from 2,721 polynomials to 1,601. The number of admitted rows through those first positions increased from 95,433 to 290,144. Each external prime had to be below 2²⁰. A complete factorization and CRT rank checks independently identified the same stopping position for all 429 input/policy combinations. [Exact square reconstruction](oracle.md) · [Primary CRT checks](../results/allrelations104-crt.tsv) · [Replication CRT checks](../results/allrelations104-crt-replication.tsv)

## Cost through the exact stopping polynomial

For each input we gave the native code the exact stopping polynomial, removed all candidate testing and relation processing, and timed setup, polynomial generation and the ordinary sieve through that polynomial. The reference is complete classical factorization of the same input with both factors checked. Times in the table are means of six-run per-input medians. Each cell is a separate measured execution. [Frozen measurement procedure](prefix_protocol.md)

| Public seed | Allowed external primes per row | Complete reference, µs | Setup and polynomial generation, µs | Through ordinary sieve, µs | Reference / through sieve, 95% paired interval |
|---|---:|---:|---:|---:|---:|
| 105211 | 1 | 224.04 | 18.89 | 83.18 | 2.69× [2.60, 2.81] |
| 105211 | 2 | 224.56 | 15.64 | 52.99 | 4.24× [4.13, 4.36] |
| 105223 | 1 | 238.36 | 19.19 | 86.07 | 2.77× [2.71, 2.85] |
| 105223 | 2 | 240.15 | 16.19 | 55.72 | 4.31× [4.22, 4.41] |

At a tenfold target the two-prime runs have budgets of 22.46 and 24.02 µs. After input setup and polynomial generation those budgets leave 6.82 and 7.82 µs for the entire remaining calculation. The ordinary sieve alone added 37.35 and 39.53 µs. These numbers apply to the measured classical polynomial order and full-interval sieve on this machine. An implementation that avoids painting these intervals would need a different measurement. [Primary observations and intervals](../results/allrelations104-prefix-summary.tsv) · [Replication observations and intervals](../results/allrelations104-prefix-replication-summary.tsv)

Two-large-prime partial relations and graph cycles were introduced by Lenstra and Manasse. The measurements here concern their use on small balanced inputs and the cost of selecting relations from the original quadratic sieve intervals. [Lenstra and Manasse, *Factoring with two large primes*](https://infoscience.epfl.ch/server/api/core/bitstreams/490ebcc2-36fb-4a5a-80fa-6a8e6f0831fe/content)

## Removing every bound on the number and size of primes

A second oracle supplied the complete prime factorization of every consecutive polynomial value through the earlier two-prime witness. Across 5,995,467 values the first unrestricted dependency gave a nontrivial factor on all 66 inputs. The total first productive polynomial fell from 1,601 to 1,299. No input admitted a productive dependency in the first four polynomials. Sixteen did within eight. A separate CRT sign check examined the full eligible prefix before and at each claimed stopping position. [Primary witnesses](../results/allrelations104-unrestricted.tsv) · [Replication witnesses](../results/allrelations104-unrestricted-replication.tsv) · [CRT verifier](unrestricted_verify.py)

| Public seed | Inputs | First productive polynomials, total | Complete reference, µs | Setup and generation, µs | Through ordinary sieve, µs | Reference / through sieve, 95% paired interval |
|---|---:|---:|---:|---:|---:|---:|
| 105211 | 33 | 648 | 214.98 | 14.54 | 43.54 | 4.94× [4.74, 5.13] |
| 105223 | 33 | 651 | 241.65 | 16.13 | 48.69 | 4.96× [4.80, 5.11] |

The tenfold budgets for the unrestricted runs were 21.50 and 24.17 µs. With the same polynomial generation, they leave 6.96 and 8.04 µs for finding candidates, recovering their relations, solving the matrix and checking both factors. Just painting the required intervals added 29.01 and 32.56 µs. Keeping this polynomial order and setup would require eliminating roughly three quarters of the painting time even if all subsequent work were free. The exact dependency claim covers signed integer-square products in the specified lattice order. Changing the order or collecting congruences from another source changes the set of available dependencies. [Primary timings](../results/allrelations104-unrestricted-cost-summary.tsv) · [Replication timings](../results/allrelations104-unrestricted-rep-cost-summary.tsv)

## Reproduction

Generate the public geometry and relation streams as described in the oracle report. Use the classical prefix binary from the earlier native prefix study. The primary native trace supplied to the CRT verifier includes the selected positions on the `S` lines and the retained positions on the `K` lines. The replication uses the five score-independent policies. [Trace builder](trace.md) · [Bounded relation replay](oracle.md) · [Native prefix build](../adic104/prefix.md)

```sh
src=factorization/allrelations104
data=factorization/results
python3 -B "$src/prefix_cost.py" "$data/adic104-bench-inputs.tsv" "$TRACE_DIR/legacy.txt" "$TRACE_DIR/primary.tsv" "$PREFIX_OUT/prefix" "$TRACE_DIR/cost.tsv" "$TRACE_DIR/cost-summary.tsv" one two
python3 -B "$src/prefix_cost.py" "$data/adic104-bench-inputs.tsv" "$TRACE_DIR/replication-geometry.txt" "$TRACE_DIR/replication.tsv" "$PREFIX_OUT/prefix" "$TRACE_DIR/cost-rep.tsv" "$TRACE_DIR/cost-rep-summary.tsv" one two
python3 -B "$src/prefix_verify.py" "$data/adic104-bench-inputs.tsv" "$TRACE_DIR/expanded.txt" "$TRACE_DIR/native.txt" "$TRACE_DIR/primary.tsv" "$TRACE_DIR/crt.tsv"
python3 -B "$src/prefix_verify.py" "$data/adic104-bench-inputs.tsv" "$TRACE_DIR/expanded-replication.txt" "$TRACE_DIR/replication-geometry.txt" "$TRACE_DIR/replication.tsv" "$TRACE_DIR/crt-rep.tsv" --replication
```

After generating both unrestricted streams, the same timing driver accepts the unrestricted witness ledgers. The sign checker uses the full residual stream and the known public prime pair. [Generation and witness recovery](oracle.md) · [Native collection and independent integer checks](trace.md)

```sh
python3 -B "$src/unrestricted_verify.py" "$data/adic104-bench-inputs.tsv" "$TRACE_DIR/unrestricted-primary.txt" "$data/allrelations104-unrestricted.tsv" "$TRACE_DIR/unrestricted-crt.tsv"
python3 -B "$src/unrestricted_verify.py" "$data/adic104-bench-inputs.tsv" "$TRACE_DIR/unrestricted-replication.txt" "$data/allrelations104-unrestricted-replication.tsv" "$TRACE_DIR/unrestricted-crt-rep.tsv"
python3 -B "$src/prefix_cost.py" "$data/adic104-bench-inputs.tsv" "$TRACE_DIR/legacy.txt" "$data/allrelations104-unrestricted.tsv" "$PREFIX_OUT/prefix" "$TRACE_DIR/unrestricted-cost.tsv" "$TRACE_DIR/unrestricted-cost-summary.tsv" unrestricted
python3 -B "$src/prefix_cost.py" "$data/adic104-bench-inputs.tsv" "$TRACE_DIR/replication-geometry.txt" "$data/allrelations104-unrestricted-replication.tsv" "$PREFIX_OUT/prefix" "$TRACE_DIR/unrestricted-cost-rep.tsv" "$TRACE_DIR/unrestricted-cost-rep-summary.tsv" unrestricted
```
