# Previously observed exterior-root opportunities on frozen traces

Each archived polynomial family has a common positive leading parameter `A`. At entry, collect the eight smallest distinct primes `ell` above `pmax` that previously occurred as native stored exterior labels and satisfy `gcd(ell,2A)=1`. Primality of the native labels is checked by a finite Eratosthenes sieve up to the fixture's exterior cutoff. Use the lesser of `U` and `−U` modulo `ell` as canonical root and check `U²=kN (mod ell)`. No observations from the current family affect its anchor set.

For each sibling and anchor, enumerate physical positions in `[0,W)` congruent to `M+(±U−B)/(2A) mod ell`. Here `W` is smaller than every eligible anchor prime, so each residue has at most one position. Deduplicate both signs and then all positions. A position hit by two distinct exterior primes cannot have exact stripped residual equal to either one. For each remaining position, form `v=|Q|/ell`, take a GCD with the square-free product of all stock base primes, then remove its entire supported part by repeated GCD and exact division. This gives an exact smoothness decision. For any novel row, trial division recovers every exponent and the signed identity `X²−kN = (−1)^sign ell ∏p^e` checks the result. Every record is computed offline at positions from the original fixed trace, through its first returned factor.

```
python3 -B opportunities.py 0 1 2 3 4 5 6 7 --gmp-prefix /opt/homebrew/opt/gmp
```

`counts-i.tsv` records probes, distinct coordinates, overlap with the native high-bit list, visited and stored offsets, and complete factor-base support with the known `ell` removed. `families-i.tsv.gz` records the frozen anchors and the number of distinct labels available before each family. `extra-i.tsv.gz` holds exactly the smooth rows absent from the native stored coordinates; the `x` column is the nonnegative square argument `|2A(pos−M)+B|`, `sign` records a negative norm, and `factors` gives the prime powers for `2A|Q|/ell`. The four stage flags show whether the native implementation selected, admitted, investigated, and classified the coordinate. All tests are single-process offline counts. Their execution time measures analysis overhead, so it supplies no native speed ratio.

## Fixed-panel result

Across 622 families and 158,481 polynomials, 1,400,335 anchor hits gave 1,400,237 distinct physical positions. The original high-bit list contained 139 of them. Exact stripping identified 86 single-anchor relations. Stock had already stored 62. Of the 24 additional rows, 21 had missed the high-bit list and three had reached it but failed its subsequent gate. The extra counts by input were 0, 3, 2, 7, 1, 3, 5, and 3. This is one new row per 58,343 distinct positions examined across the panel. Dependency ordering and eventual factor extraction must be checked separately to determine whether the new rows brought a productive split forward.

`counts.tsv` contains the eight inputs and total, and `SHA256SUMS` fingerprints the generator, support kernel and resulting tables. The 0–2 discovery indices yielded 5 extras; the 3–7 confirmation indices yielded 19. Timing on the host for the independent offline count was 1.19 seconds for index 0 and 8.15 seconds for the remaining seven together, including compilation, trace decoding and publication of the outputs in each invocation.
