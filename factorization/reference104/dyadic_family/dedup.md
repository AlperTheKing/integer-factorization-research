# Removing duplicate coordinates from the dyadic polynomial family

On the 144 held-out inputs the packed sieve painted 7,127,040 positions versus 12,828,672 for the original nine power-of-two levels. All 10,260 first-accepted signed rows and their order matched. An equal-budget extension located 16,098 distinct eligible rows. The resulting full and paired relations still had zero square dependencies across all 144 matrices. [Fixed comparison](dedup_protocol.md) · [Per-input counts and row-stream hashes](dedup-check.tsv)

| Holdout quantity | Original nine levels | Packed levels | Packed plus new positions |
|---|---:|---:|---:|
| Physical positions painted | 12,828,672 | 7,127,040 | 12,828,672 |
| Distinct eligible numerators | 10,260 | 10,260 | 16,098 |
| Eligible rows repeated before insertion | 13,006 | 0 | 0 |
| Rows with a square residual | 239 | 239 | 382 |
| Matched equal residual pairs | 39 | 39 | 100 |
| Square dependencies | 0 | 0 | 0 |

## Which positions can be omitted

Use $A=2^e$, $S=2A$, $u=Sx+B$, $F=(u^2-D)/(4A)$ and $-W\le x<W$. Here $D=kN=1\pmod8$ and $0<B\le A$ is the representative of the two opposite square roots modulo $S$. The absolute numerators in the frame are exactly the positive $t\le SW$ in either of the classes $t=\pm B\pmod S$. Since the mismatch score is unimodal in the exponent, adding the next level extends one end of a contiguous set of previously visited exponents.

When the new level lies below that set, every $t$ that also fits the next higher congruence lies in the higher level's already searched window. The higher congruence is equivalent to $2\mid F(x)$. In the new level $A$ is even and $B$ odd, so the fresh coordinates have parity $x=1-C\pmod2$. Only this stride-two lane is painted. When the new level is above the visited set, the immediately lower level contains all compatible $t\le AW$. Discarding those magnitudes leaves the two tails $[-W,-W/2)$ and $[W/2,W)$. These claims use the even half-widths and symmetric half-open coordinate convention of the implementation.

Every duplicate has the same odd part of $|F|$, the same odd-prime valuations, the same log score and the same residual gate. Consequently a row eligible at a later occurrence was already eligible at its first occurrence. The original collector discards later equal absolute numerators. Packing the score array, marking roots in the packed lanes and evaluating $F$ by its stride-specific second difference preserves all first insertions in physical order. The number of positions after $m$ successive exponent levels is $(m+1)W$, compared with $2mW$ originally. At nine levels this removes four ninths of the positions. [Lane generation and root transformation](dedup_lanes.rs)

## Spending the same coordinate budget

The extension adds the saved eight half-widths around the two real zeros of the polynomial with the smallest $A$. It keeps the odd-$F$ lane outside the original interval. Its numerator magnitude exceeds $2AW$ and cannot have appeared at that smallest level. The odd $F$ implies $v_2(u^2-D)=e+2$, so the numerator cannot belong to any higher level either. The real zeros determine only the window placements. Every row is still checked using integer arithmetic.

The separate verifier compiles instrumented versions of the original and packed scalar kernels. It compares every first insertion as a complete text record containing the signed numerator, signed polynomial value, residual and factor-column indices. All 252 inputs including the training and warm-up cases matched byte for byte, with 17,829 signed original rows and 28,140 rows after refill. [Verifier](dedup_check.py) · [Common collector](family.rs)

~~~sh
python3 -B dedup_build.py /tmp/libqs-dyadic-dedup.dylib
python3 -B dedup_build.py /tmp/qs-dyadic-dedup
python3 -B dedup_check.py inputs.tsv /tmp/qs-dyadic-check.tsv
cmp /tmp/qs-dyadic-check.tsv dedup-check.tsv
~~~

The dedicated library exposes the same cross_probe ABI as the original, with stage names negdedup and negrefill. Both use the original scalar arithmetic and full fallback service interface.
