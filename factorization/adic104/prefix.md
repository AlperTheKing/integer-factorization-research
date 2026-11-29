# Measured costs through an omniscient stopping polynomial

On 132 balanced synthetic semiprimes between 72 and 104 bits, full classical MPQS took 233.742 µs. This is the equally weighted mean of the six-run median on each input. Three diagnostics use the same multiplier, factor base, polynomial family and sieve interval. For each input, an external oracle supplies the earliest polynomial where the repository's all-eligible relation pairing and elimination routine obtained a nontrivial gcd. Each diagnostic returns an empty factor pointer. [Frozen protocol](prefix_protocol.md) · [Frozen stopping indices and fingerprints](../results/adic104-prefix-targets.tsv)

| Work actually executed | Mean wall time, µs | Full solver time / measured time |
| --- | ---: | ---: |
| Full classical factorization and output checks | 233.742 | 1.000× |
| Native per-input setup | 11.703 | 19.972× |
| Setup and generation of the oracle prefix | 19.046 | 12.272× |
| Setup, generation and unmodified sieve on the oracle prefix | 83.668 | 2.794× |

The two prefix replays each visited 5,490 polynomials and 21,275,904 positions. Every input matched its historical trace in prefix length, number of positions, selected multiplier and the ordered fingerprint of every polynomial's A, B, displacement and interval length. Every input needed one native setup attempt. All 132 complete classical factorizations matched the independent labels. The diagnostic code retains native polynomial-exhaustion retries when required. [Raw samples and replay checks](../results/adic104-prefix-raw.tsv) · [Timing summary and paired bootstrap intervals](../results/adic104-prefix-summary.tsv)

A tenfold speedup over this reference allows 23.374 µs on average. Generating and painting this prescribed prefix already cost 83.668 µs with free stopping decisions and zero relation-processing cost. Generating its polynomials without painting cost 19.046 µs, leaving 4.328 µs for any replacement collection, solving and verification at that target. This arithmetic is specific to these inputs, this polynomial order, this relation policy and this machine. An earlier stopping policy, a different family, or substantially cheaper painting can change the comparison. The setup-only diagnostic measured no construction of polynomials or relations. All measured calls used a self-warmed dedicated context. [Diagnostic implementation](prefix_build.py) · [Timing harness](prefix.c)

## Reproduction

Build the stock/classically scored objects and the independent oracle trace as in the sibling benchmark and oracle notes. The last step checks the existing replay's input, polynomial, position and completion counts before freezing the target fingerprints.

```sh
python3 factorization/adic104/prefix_targets.py \
  factorization/results/adic104-bench-inputs.tsv factorization/results/adic104-oracle.tsv \
  "$ORACLE_TRACE" factorization/results/adic104-prefix-targets.tsv
python3 factorization/adic104/prefix_build.py "$YAFU_SRC" "$PREFIX_OUT" \
  "$CLASSICAL_DIR" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
"$PREFIX_OUT/prefix" < factorization/results/adic104-prefix-targets.tsv \
  > factorization/results/adic104-prefix-raw.tsv
python3 factorization/adic104/prefix_report.py factorization/results/adic104-prefix-raw.tsv \
  factorization/results/adic104-prefix-summary.tsv
```
