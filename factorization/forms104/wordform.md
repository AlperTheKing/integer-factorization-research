# Fixed-width composition of positive definite binary quadratic forms

The two scalar engines accept primitive, reduced forms with negative discriminant satisfying |D| ≤ 2¹¹². A reduced form has |b| ≤ a ≤ c and 3a² ≤ |D|. The implementation stores a and b in 64-bit integers and c in an unsigned 128-bit integer. Both arithmetic engines use fixed-size stack data, and support aliasing the output with either input. [Source](wordform.c) · [Interface](wordform.h)

## Direct composition

Let a₁ ≤ a₂ be the leading coefficients after removing the common composition divisor s, let b be the second middle coefficient, and put c equal to its trailing coefficient times s. Classical composition finds 0 ≤ k < a₁ from two Bézout identities, with a cheaper one-identity specialization for squaring. The coefficient triple is (a₁a₂, b+2a₂k, (k(b+a₂k)+c)/a₁). To stay within signed 128-bit arithmetic, divide b+a₂k by a₁ first. With quotient q and remainder e the last coefficient is kq+(ke+c)/a₁. Both products fit, since k<a₁≤a₂<2⁵⁶, |b|<2⁵⁶ and c=s c_original ≤ |D|/(3a₂). The exact Gauss reduction steps use c ← c−q(b−qa), b ← b−2qa. A floating-point quotient estimate for large coefficients is corrected by integer comparisons before use. [FLINT comparison implementation](https://github.com/flintlib/flint/blob/7ba1360cd9a71a7a3e226c267dd713ab30e1d410/src/qfb/nucomp.c)

## Composition after changing to a short basis

The optional WORDFORM_SHORT engine uses partial Euclidean reduction, an established principle in NUCOMP. For the concordant composite, put r=a₁u+kv. In coordinates (u,v) the value of the form is

```
F(u,v) = (a₂r² + brv + cv²)/a₁.
```

The Euclidean algorithm on a₁,k returns successive pairs (r,v), (r′,v′). Stop at the first r ≤ R. Then |v| ≤ a₁/R and ε=(rv′−r′v)/a₁ is ±1. Multiplying the second basis vector by ε gives determinant +1. Its cross coefficient B and the new leading coefficient A satisfy

```
A = F(u,v)
B = (2εAv′ − 2a₂r − bv)/v.
```

The second equality follows by expanding the polarization of F and substituting rv′−r′v=εa₁. It avoids evaluating the possibly long second basis vector's norm. Center B modulo 2A and recover C=(B²+|D|)/(4A). The final canonical reduction uses the same procedure as direct composition. [Jacobson and van der Poorten on NUCOMP](https://pages.cpsc.ucalgary.ca/~jacobs/PDF/nucomp.pdf)

Write R*=(ca₁²/a₂)^(1/4). The implementation takes a nearby power of two from the bit lengths. It uses direct composition if k=0 or R≥a₁. Otherwise 2^(−5/4)<R/R*≤2^(3/4), so A ≤ (2^(3/2)+2^(5/2))√(a₂c)+|b|. As 4a₂c=|D|+b² and b²≤|D|/3, A<2⁵⁹ throughout the declared domain. The individual terms forming a₁A are bounded by the same sum of absolute values times a₁<2⁵⁶. Centering the cross coefficient then makes its square fit in 128 bits. The correction and final reduction preserve the original discriminant exactly.

## Results

Both engines agreed coefficient for coefficient with FLINT on all 253,032 ordered compositions and 13,160 individual squares of reduced primitive forms for |D|≤2,048. The larger fixtures added 57,600 chain operations on 600 discriminants up to |D|=2¹¹² and 6,000 operations on 2,000 discriminants with deliberately large common factors. All 329,792 checks passed per engine, including builds with AddressSanitizer and UndefinedBehaviorSanitizer. [Differential tests](wordform_check.c)

Each of 192 certified synthetic balanced products supplied a discriminant, −N when N≡3 mod 4 and −4N otherwise. Each timed chain had 96 squares and 32 general compositions. Setup, output checking and a warm-up preceded the six rotated observations used per input and method. The end form of every chain matched FLINT. Times below are means of per-input medians in microseconds. These measure arithmetic on warm input forms. Setup, recovery and fallback enter the separate complete factorization comparison. [Raw observations](../results/forms104-wordform.tsv) · [Recomputed summary](../results/forms104-wordform-summary.tsv)

| Chain | First 96 inputs | Other 96 inputs | All 192 |
|---|---:|---:|---:|
| FLINT NUCOMP/NUDUPL and reduction | 36.573 | 33.836 | 35.205 |
| Word direct composition and reduction | 27.269 | 25.549 | 26.409 |
| Word short-basis composition and reduction | 20.705 | 19.189 | 19.947 |

From this directory use the same FLINT_PREFIX, GMP_PREFIX and MPFR_PREFIX as the complete service.

```sh
out=/tmp/asal-wordform
sh wordform_build.sh "$out"
"$out/wordform-check"
"$out/wordform-short-check"
"$out/wordform-bench" < ../results/forms104-service-inputs.tsv > "$out/timing.tsv"
python3 -B wordform_report.py ../results/forms104-service-inputs.tsv "$out/timing.tsv"
```
