# Fast geometric evaluation for signed Pollard stage two

On the 66 ordinary held-out 72–104-bit semiprimes, at stage-one bound 1,024 and span 2,048, the signed factor-sum grid took **2,129.871 µs** per complete factorization with geometric evaluation, versus **6,788.347 µs** with a general-purpose FLINT product/evaluation tree. Both split the same 22 products before fallback. The classical signed prime wheel took 3,763.021 µs with geometric evaluation and split 24 products, including all 22 grid hits. Direct MPQS took **242.461 µs** in the same binary. These comparisons include stage-one work, evaluation, proper-divisor checks, factor output and fallback. [Matched raw timings](../results/collision104-shift-chirp.tsv) · [Class, method and seed summaries](../results/collision104-shift-chirp-summary.tsv)

## Identical row gcds

Let z = 2ᴱ modulo N for E = lcm(1,…,B). Compute z by raising successively to each maximal prime power ≤ B and invert the resulting unit once. The existing stage-one endpoint checks use z+z⁻¹. At a giant center h let x = z^(hS), where S = N+1−⌈2√N⌉ for the factor-sum grid or S = 30H/4 for the wheel. A conventional trace difference for baby index j is

$$x+x^{-1}-(z^j+z^{-j})=x^{-1}(x-z^j)(x-z^{-j}).$$

Build one polynomial F with both signed baby values as roots for every eligible j. For j = 0 the root 1 occurs twice. This multiplicity preserves each trace product up to a unit even at repeated prime factors of N. The grid uses j = 0,…,H. The wheel uses 1 ≤ j ≤ S/2 with gcd(j,30)=1. Evaluate the resulting polynomial at the H centers x, accumulating gcds in the same 128-row blocks as the FLINT comparator. A saturated row reuses the common trace replay, including opposite signs at two primes and the geometric square check. [Signed kernel](shift_chirp.c) · [Endpoint and saturation recovery](shift.c)

## Geometric structure

For Fₘ(X) = ∏(X−qʲ), 0 ≤ j < m, let Dᵢ=qⁱ−1 and Uₖ = ∏ Dᵢ for k < i ≤ m. If U₀ is invertible, the coefficient of X^(m−k) is

$$(-1)^k q^{k(k-1)/2}U_{m-k}U_k/U_0.$$

This is the finite Gaussian binomial identity. The implementation generates all suffix products and powers in linear time and uses one inversion for the coefficients. If U₀ is a nonunit it builds Fₘ by the identity F₂ₘ(X) = Fₘ(X)·q^(m²)Fₘ(X/qᵐ). A nonunit in this setup only selects the division-free implementation. Both paths produce the same polynomial over the complete modulus.

The grid scales F₂H to the first 2H signed exponents and appends the last exponent and the second copy of zero. The wheel consists of eight progressions with common ratio z³⁰, each of length H/4. It builds a single polynomial for that progression, scales it separately for the eight starting residues, and multiplies the eight monic factors. For giant ratio v = zˢ, geometric evaluation at v,…,vᴴ uses the identity ij = C(i+j,2)−C(i,2)−C(j,2). One packed integer convolution handles all rows, up to invertible powers of v. The underlying geometric polynomial evaluation and modular gcd approach are published methods. [Montgomery and Silverman, *An FFT Extension to the P−1 Factoring Algorithm*](https://cr.yp.to/bib/1990/montgomery.pdf) · [Harvey on geometric evaluation](https://arxiv.org/abs/2010.05450)

There are no input-independent tables added by the new backend. At H=2,048 its peak explicitly allocated per-input arrays occupy 737,392 bytes for the wheel and 852,368 bytes for the grid. These counts include the baby coefficient and suffix arrays and the packed convolution workspace. Process stack and internal GMP multiplication and inversion scratch are additional. The backend exposes its array count for every supported span. [Memory interface](shift_chirp.h) · [Whole benchmark process peak](../results/collision104-shift-chirp-memory.txt)

## Checks

Across 2,817 end-to-end cases the resulting decision, stage and number of represented trace comparisons matched the FLINT control. The run covered 55 sign or row recoveries, 21 exact-square recoveries, repeated prime factors and 16 two-limb cases. A separate GMP check evaluated ordinary signed products directly at 184 individual rows, including at H=8,192. It verified the exact unit scale of each returned row value in 24 unit-denominator cases and 22 nonunit-denominator cases. Optimized and ASan/UBSan outputs were identical. [Independent checker](shift_chirp_check.c) · [Counts](../results/collision104-shift-chirp-check.txt)

Use the library prefixes and native arithmetic object from the matched service build. Compile shift_chirp_check.c once alongside shift.c. The checker includes the new backend to inspect individual polynomial values.

```sh
cc -std=gnu11 -DSHIFT_CHIRP -O3 -Wall -Wextra -Werror \
  -I"$GMP_PREFIX/include" -I"$MPFR_PREFIX/include" -I"$FLINT_PREFIX/include" -I"$YAFU_SRC/arith/limb" \
  shift.c shift_chirp_check.c "$FORMS_BUILD/ecm/limb2.o" -L"$FLINT_PREFIX/lib" -L"$GMP_PREFIX/lib" \
  -lflint -lgmp -lm -o /tmp/shift-chirp-check
/tmp/shift-chirp-check
```

For the sanitizer build replace -O3 with -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all.
