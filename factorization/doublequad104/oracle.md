# Unrestricted norm parity in the fixed pencil

With all integer factorizations supplied, every one of the 48 individual field-star matrices below has rank 6,769 on 6,769 rows. The primary and replication panels together contain 24 distinct public, synthetic semiprimes. Consequently no subset of rows from any one fixed star in these boxes yields a nonempty dependency, even with unrestricted large-prime admission. A genuine square in a field has square rational norm, so failure of this necessary condition excludes field-square recovery on these rows. [Polynomial construction](pencil.md) · [Independent site and star proof](star.md)

| Panel | Product widths | Inputs | Slope stride | Rows per input | Nonzero dependencies |
|---|---:|---:|---:|---:|---:|
| First 12 rows, seed 106003 | 72–83 | 12 | 1 | 6,769 | 0 |
| Same inputs | 72–83 | 12 | 6 | 6,769 | 0 |
| Same inputs | 72–83 | 12 | 30 | 6,769 | 0 |
| Second seed 106019 | 72–104 | 12 | 1 | 6,769 | 0 |

The replication used product widths 72, 75, 78, 81, 84, 87, 90, 93, 96, 99, 102 and 104. We selected the lowest published id for each width before computing the replication ranks. The underlying numbers were already public. On the first panel the original two-field pair also gave full rank on its 967 rows at each input. On the second panel the same pair result held for each width. [Stride one](oracle-1-summary.tsv) · [Stride six](oracle-6-summary.tsv) · [Stride thirty](oracle-30-summary.tsv) · [Second seed](replication.tsv)

For all 967 primitive positions on each input, the diagnostic reconstructs every numerator $Aa^2+Bab+Cb^2$ and leading coefficient $A$. It completely factors their absolute values with FLINT, proves primality of each reported factor and checks that every factorization multiplies back to its supplied integer. A SHA-256 digest commits the ordered factorizations for replay. If a needed denominator, resultant condition or modular point fails its unit check, the unrestricted runner stops explicitly. All checks passed on the reported panels. [Factorization helper](../lp104/graph_factor.c) · [Factor table checks](../lp104/graph.py) · [Exact elimination](oracle.py)

For each field the parity vector of the signed rational norm $F/A$ equals the sign bit together with the symmetric difference of the odd-exponent primes of $|F|$ and $|A|$. The row for one edge contains both endpoint vectors in their own field columns. Using $g$ as center yields exactly seven rows per site. Gaussian elimination over $\mathbb F_2$ keeps the row histories. A null vector is necessary for all field products to be squares. Any cycle local to one site outside the retained star contributes only an explicit square and a global sign after evaluation. This makes the star sufficient for ruling out useful gcds in the full clique at each site. The rank claim concerns one stride and one modulus at a time. Pooling several strides for the same modulus in a single additional experiment, increasing the box, changing the polynomials or using divisibility information outside square dependencies would require new analysis.

Run from the project root into an existing output directory. The helper takes FLINT/GMP/MPFR include and linked-library paths as required by the local installation.

```sh
cc -O2 -I"$FLINT_PREFIX/include" -I"$GMP_PREFIX/include" -I"$MPFR_PREFIX/include" \
  factorization/lp104/graph_factor.c -L"$FLINT_PREFIX/lib" -lflint -o /tmp/word-factor
for stride in 1 6 30; do
  python3 -B factorization/doublequad104/oracle.py factorization/rust104/replication_inputs.tsv \
    /tmp/word-factor "$OUT" --stride "$stride"
done
python3 -B factorization/doublequad104/oracle.py factorization/rust104/replication_inputs.tsv \
  /tmp/word-factor "$OUT" --replication
```
