# Native candidate trace at 200 bits

`capture.py` rebuilds two temporary executables for the eight existing products in `../../measure/gate_inputs.tsv`. It pins the archive, counter file, and source hashes. Each executable accepts an index in 0–7. For each index the untouched and observed builds must return the same labelled divisor and the same ten native counters. These counters must also match the previous stock run. The observer checks all stored factor-base exponents and exterior labels against the signed quadratic norm and the square argument before handing each row to the native relation collector.

```
python3 -B capture.py /absolute/path/to/neon-factor/src --out /tmp/vo208-trace-check
```

`meta.tsv` records the product `n`, multiplier `k`, half-width `m`, full width `w`, largest base prime `pmax`, large-prime cutoffs `l1,l2`, number of base slots `f`, returned divisor and the counters. `bases.tsv.gz` contains `(idx,index,p,weight)` for each native base slot, including index zero for the sign. The weight is the original sieve score.

`rows-i.tsv.gz` contains one row per visited polynomial, including the polynomial on which native factor extraction succeeded. `ordinal` is its zero-based index. `family,sibling` are the native traversal indices. At physical offset `pos`, write `x=pos-m`, `U=2*a*x+b` and `Q=2*a*x²+2*b*x+c`. The exact signed identity is `U²-k*n=2*a*Q`, with `b²-2*a*c=k*n`.

| Field | Recorded quantities |
|---|---|
| `candidates` | Every physical offset passed to the native evaluator from the high-bit scanner, before its gate |
| `survivors` | Offsets admitted to the evaluator's second pass |
| `visited` | Admitted offsets the second pass actually began processing |
| `classified` | `pos:residual` when native paid stripping arrived at the large-prime decision, including full rows with residual 1 |
| `stored` | `pos:lp1:lp2` for each actual native relation, with 1 in each unused exterior slot |

The lists are comma-separated, with `-` for an empty list. `classified` reflects the native operational residual, including the early large-prime shortcut. Mathematical residuals after complete division by the entire factor base can differ. The archive carries polynomial coefficients for independent reconstruction of both residues and parities. Coordinates absent from `candidates` were outside the evaluator input. Later stages did no work on them. Full-domain opportunities must be counted using a separately stated selection rule.

The second capture recompiled the source with exact per-stored-row sign, exponent and argument auditing and reproduced every table byte for byte. The eight inputs are the pre-existing gate fixtures. This is work and correctness evidence from a fixed labelled archive.
