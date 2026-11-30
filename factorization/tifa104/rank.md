# When independent relations appear in TIFA's collected rows

The first four independent dependencies appeared after a median **93.06%** of the first matrix's rows. The first eight needed **96.25%**. TIFA reached its dense solver on 126 of the 132 balanced inputs, including all 36 products of 96–104 bits. Two inputs reached the solver a second time. The table uses the first matrix per input. The raw data also include the second matrices and identify the six inputs with no dense solve. [Per-input row counts](rank.tsv) · [Certified panel](../reference104/replication-inputs.tsv)

| Dense solves included | Required independent dependencies | 10th percentile of rows used | Median | 90th percentile |
|---|---:|---:|---:|---:|
| 72–104 bits, 126 inputs | 1 | 85.93% | 89.64% | 93.66% |
| 72–104 bits, 126 inputs | 4 | 90.68% | 93.06% | 95.88% |
| 72–104 bits, 126 inputs | 8 | 93.99% | 96.25% | 98.12% |
| 96–104 bits, 36 inputs | 4 | 92.54% | 94.83% | 96.60% |
| 96–104 bits, 36 inputs | 8 | 95.02% | 97.10% | 98.30% |

Divide the first row count meeting each threshold by that matrix's row count. The 10th and 90th percentiles use nearest ranks, and the median averages the two central ratios. The 126 first matrices averaged 167.63 rows. The four- and eight-dependency marks averaged 156.68 and 161.30 rows respectively. The collection already works in batches. These counts alone cannot determine how many batches an earlier solve saves or whether its dependencies give a proper factor.

The diagnostic copies the fully populated parity matrix immediately before the stock call to `find_dependencies`. For the first \(i\) rows its left nullity equals \(i-\operatorname{rank}_{\mathbb F_2}(M_{1:i})\). An incremental basis computed once with the highest column first and once with the lowest gave identical nullities at every prefix. The instrumented service returned both known prime factors of all 132 moduli without invoking the backup. [Instrumentation and independent pivot-order check](rank.py)

Run from the project root with a fresh output directory. The instrumented build uses the pinned source and flags of the existing scalar TIFA build. The output directory includes the complete pre-elimination matrices as `pre-gauss.txt`.

```sh
python3 -B factorization/tifa104/rank.py "$TIFA_BUILD" "$RANK_BUILD" \
  "$GMP" "$FLINT" "$MPFR" factorization/reference104/replication-inputs.tsv \
  > /tmp/tifa-rank.tsv
```
