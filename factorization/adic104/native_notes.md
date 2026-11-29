# Prime powers in the scalar MPQS sieve

The chosen input multiplier gives kN ≡ 1 modulo 8. The QS polynomial at sieve index i is Q(i) = ((A(i − disp) + B)² − kN)/A. The odd regular factor-base primes do not divide A or kN. The ordinary sieve already credits one rounded log weight for these primes. Modes 1–4 add the same weight once at each higher power pᵉ dividing Q(i), for p ≤ 31 and pᵉ ≤ 4096. Multiplier primes and the separate pool of possible factors of A retain their native treatment.

An odd square root of kN modulo p lifts uniquely along its branch. Both implementations precompute a root through the largest power M = pᴱ for each regular prime. Once per distinct A they compute its inverse modulo M. The two roots of the index polynomial are disp + (±√kN − B)/A mod M. The conventional direct implementation visits both progressions for every power. The compressed implementation visits each progression modulo p² once. If r is the root modulo M, write r = s + p²c with 0 ≤ s < p². At i = s + p²t, the extra score is the rounded weight times 1 + min(vₚ(t−c), E−2). A cyclic lookup of at most 243 entries supplies this weight. These algorithms implement the same capped valuation.

The native dyadic sieve gives three or four weights at exact valuations 3 or 4, then six weights uniformly at valuations ≥5. Modes 3–6 change that final floor to five and add one weight per dividing power 2⁶ through 2¹⁰. The direct method marks the four roots separately at each level. For the compressed method, along each progression modulo 64 the quotient ((A(i−disp)+B)²−kN)/64 advances linearly modulo 16. Its value modulo 16 determines the remaining capped valuation. This works because A is odd. The final byte increments saturate at 255, retaining the native evaluator's high-bit survivor indication. The production filter still applies the original exact relation decomposition.

## Reproducing the native byte audit

Build fresh instrumented objects outside the pinned upstream directory, passing the already built stock scalar archive and the same library prefixes as the benchmark.

```sh
python3 factorization/adic104/native_build.py "$YAFU_SRC" "$AUDIT_DIR" \
  "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX" --audit \
  --stock "$CLASSICAL_DIR/stock/libasal_kmpqs.a"
"$AUDIT_DIR/native_check" < factorization/results/adic104-bench-inputs.tsv
```

The audit evaluates Q(i) as an exact GMP integer at every native index using second differences. It tests the native dyadic base adjustment independently, all six score arrays, and every score array again with a synthetic near-overflow initial byte. The ordinary path reuses its production plan and cached inverses. The check validates output factors against known labels. Every polynomial, including the last polynomial of a successful run, appears in the ledger totals. Threshold tightening alternates between zero and two bits according to input id.
