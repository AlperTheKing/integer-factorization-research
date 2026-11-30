# An independent certificate for every odd prime

All 396 native SIQS matrices have full row rank modulo every odd prime after deleting exact duplicates and the rational identity. The 65,788 physical rows yielded 65,766 distinct signed rational generators. For each matrix one square minor in integer atom coordinates had determinant ±2ᵉ. A separate verifier reconstructed and evaluated every signed minor, including its sign, using Python's standard library. Its singleton-column expansions reduced all 396 determinants to the empty determinant, without dense elimination. This is a fixed-row obstruction to extracting a new rational odd root. [Recorded congruences](odd-rows.tsv.gz) · [Selected columns and determinants](odd-minors.jsonl.gz) · [Implementation](odd_smith.py)

| Panel | Inputs | Distinct generators | Smallest e | Largest e |
|---|---:|---:|---:|---:|
| Expanded 0.5.1 | 132 | 21,911 | 100 | 238 |
| Separate 0.5.1 panel | 132 | 21,913 | 100 | 240 |
| Combined candidate 0.5.2 | 132 | 21,942 | 100 | 238 |

For each recorded pair put $h_i=u_i^2/v_i$. If a positive integer $b$ has prime multiplicities with gcd one, call it primitive. The verifier checks this by excluding every possible prime perfect-power exponent using exact integer roots. For each selected primitive base $b$, it checks that, after removing all whole powers of $b$ from $u_i$ and $|v_i|$, the two remaining integers are both coprime to $b$. Thus for each prime $p$ dividing $b$, the column of $p$-valuations equals the listed integer column multiplied by the multiplicity of $p$ in $b$. Bézout's identity shows that the listed column is an integer combination of actual prime-valuation columns. Distinct selected bases are pairwise coprime. Invertibility of their square matrix at every odd prime therefore certifies full rank of the original valuation matrix at every odd prime. The sign of $h_i$ imposes no condition on odd rational powers.

Generation uses pairwise gcds on integer residuals, exact perfect-power decomposition, modular pivot selection and an exact FLINT determinant. Replay takes the declared bases directly from the certificate and uses an independent exact determinant algorithm. It reads the original rows again and checks the congruences, unit conditions, identity and duplicate counts. Run from this directory.

```sh
python3 -B odd_smith.py --verify odd-minors.jsonl.gz odd-rows.tsv.gz
python3 -B odd_smith.py --flint /path/to/libflint.dylib \
    --certificate /tmp/new-odd-minors.jsonl.gz odd-rows.tsv.gz
```

## Independent representative check

We selected the first input of widths 72, 88 and 104 in every panel before evaluating any representatives. For these nine inputs, the verifier enumerated the bounded integer and rational lifts independently, deduplicating reduced signed rational values. It removed every prime dividing any actual denominator from the candidate numerators. For the remaining numerator parts $c_i$, a product and remainder tree computed $\gcd(c_i,\prod_{j\ne i}c_j)$ at every leaf. Removing all prime powers supported in this gcd leaves a divisor private to row $i$. When that divisor's prime multiplicities have power-of-two gcd, the associated coordinate equations force row $i$'s coefficient to vanish modulo every odd prime. The procedure repeats after deleting the certified rows. [Selected inputs and counts](odd-smith-selected.tsv)

| Family on the nine inputs | Distinct rows | Certified privately on first pass | Certified privately over all passes |
|---|---:|---:|---:|
| Native | 1,545 | 1,543 | 1,545 |
| Integer shifts | 8,770 | 8,765 | 8,770 |
| Rational lifts, including the shifts | 27,310 | 27,293 | 27,310 |

The three families overlap. In the independent full native and rational ledgers the row counts agree for each selected input and family. The full-panel sparse implementation also strips some small primes absent from actual denominators, so its counts of rows resolved with private witnesses can differ.

```sh
python3 -B odd_smith.py --flint /path/to/libflint.dylib \
    --representatives odd-rows.tsv.gz
```

## Remaining rows in the full three-panel study

The first full-panel audit removed small numerator primes as well as every denominator prime before testing whether a numerator had private support. It certified all rows privately on 374 of the 396 inputs. On the other 22 inputs, we regenerated every native and enlarged rational, cancelled each to lowest terms, and removed exactly the prime support of the denominators in that family. A private prime retained by the first audit remains private under this change. Its valuation in the reduced numerator is unchanged because it divides none of the denominators. Admitting additional private primes can only decrease the gcd of the private prime multiplicities. The private witnesses from the first 374 inputs therefore remain valid. [Original elimination ledger](odd-rank.tsv) · [Independent results on the 22 inputs](odd-smith-exceptions.tsv)

| Family | Distinct rows on 396 inputs | Privately certified with original reduced denominator support excluded | Remaining |
|---|---:|---:|---:|
| Native | 65,766 | 65,762 | 4 |
| Enlarged rational family | 1,130,882 | 1,130,875 | 7 |

Each remaining row was alone in its input's remaining system. Its reduced numerator is greater than one, coprime to its own denominator and has prime multiplicities with gcd **one or two**. For every odd prime ℓ, at least one of these numerator valuations is nonzero modulo ℓ, so the last row's coefficient must vanish as well. When the denominator constraint refers to the **remaining rows**, all 65,766 native and all 1,130,882 enlarged rational rows consequently admit private-numerator elimination. The seven enlarged exceptions in the table apply when the original denominator support stays excluded throughout. [Exact signed remaining values and contents](odd-smith-residual.tsv)

```sh
python3 -B odd_smith.py --flint /path/to/libflint.dylib \
    --exceptions odd-rank.tsv --survivors /tmp/rechecked-residual.tsv odd-rows.tsv.gz
```
