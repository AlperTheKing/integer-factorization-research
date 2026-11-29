# First-attempt MPQS traces for four classical multiplier ranks

We ran four independent copies of the same scalar Kleinjung MPQS trajectory per public input, with each copy using a different multiplier. The two public panels use seeds 105211 and 105223, IDs 0–32, covering each width from 72 through 104 bits once per seed. All four ranks were available for all 66 inputs. Each trajectory stops after a native split, first-attempt exhaustion, or 128 completed polynomials. In the 264 trajectories, 201 reached a native split and 63 reached the cap. None exhausted their first attempt before those events. [Per-panel and per-rank certificates](trace_checks.tsv) · [Public inputs](../results/adic104-bench-inputs.tsv)

For each input, rank eligible multiplier-table entries using the existing classical log score. In descending-score order ties retain the upstream table order. For the scoring prime set $3\le p\le97$, split primes add $2\log(p)/(p-1)$ and once-ramified primes add $\log(p)/p$ to $-\tfrac12\log k$. All candidates for the input share $kn\equiv1\pmod8$. Each chosen multiplier keeps its corresponding stock complexity value and upstream parameter row. The row and interval can therefore differ across ranks. Score normalization in the compiled kernel adds a common constant. The generator supplies this exact ranking to the native timing implementation as well. [Shared ranking](trace_build.py) · [Original classical scorer](../lp104/multiplier_build.py)

The observer recorded 20,919 polynomials containing 80,401,664 physical positions. The native evaluator selected 146,908 positions, including 97,888 negative polynomial values. Its decomposition stage retained 142,342 relations. For every selected position the separate Python checker reconstructed the signed norm exactly and divided out the entire actual factor base. Every retained cofactor matched. A separate Legendre-symbol computation confirmed the selected $k$ at every rank. For rank 1 the full polynomial headers and all ordered retained-index/cofactor records matched the earlier native trace byte-for-byte through the 4,353 polynomials in the two observed prefixes. Every reported split matched the certified prime pair. [Arithmetic and trajectory checks](trace_check.py) · [Prior reference](../adic104/oracle.md)

## Stream format

The file `SEED-rRANK.txt` contains an `I seed id bits n_hex` header for each input. Each `P length disp A B k evaluated pmax fb...` is immediately followed by `D ordinal C ordinary_count` and `S index...`. The complete factor base is ordered as ordinary primes, the leading-coefficient pool, and multiplier primes. With $x=i-\mathrm{disp}$, $Q(x)=Ax^2+2Bx+C$ and $AC=B^2-kn$. Polynomial ordinals start at one and physical indices start at zero. `S` records all evaluator survivors, while each `K index residual` records a native-retained row. The grouping and row order are the native program's.

The final `Z status polynomials k` includes the two hexadecimal prime factors only for `solved`. The other possible terminal states are `cap`, `exhausted`, `unavailable`, and a numeric native error prefixed with `error_`. The checker rejects internal errors. A terminal status applies only to its indicated rank. A later multiplier cannot inherit the first multiplier's native factor base, position count or stopping index.

The optional `SEED-rRANK-u4.txt` streams contain the unrestricted external prime decompositions of all positions in the first four polynomials of each trajectory. They cover 3,787,776 positions. FLINT's multiprecision path handled 9,114 residuals wider than 64 bits. Their `Z 2` is the inherited arithmetic stream delimiter. Use the corresponding native file for the actual status. [Unrestricted cofactor rules and word-size checks](../allrelations104/trace.md)

## Reproduce

Run from the repository root with a clean pinned YAFU checkout and GMP. For the optional unrestricted streams, supply the executable built from the unrestricted collector. For the final byte-level comparison, use the earlier 33-input traces of the two seeds, or supply the full earlier native census trace for each argument.

```sh
python3 -B factorization/multimult104/trace_build.py "$YAFU_SRC" "$BUILD" "$GMP_PREFIX"
python3 -B factorization/multimult104/trace_export.py "$BUILD/trace" "$TRACE_DIR" --unrestricted "$UNRESTRICTED"
python3 -B factorization/multimult104/trace_check.py "$TRACE_DIR" "$OLD_PRIMARY" "$OLD_REPLICATION" "$TRACE_DIR/checks.tsv"
cmp "$TRACE_DIR/checks.tsv" factorization/multimult104/trace_checks.tsv
```
