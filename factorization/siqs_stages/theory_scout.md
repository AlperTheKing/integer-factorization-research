# Carry the common residual to the square root

TIFA 0.5.2 matches partial SIQS relations with the same residual integer. For each match its scalar collector calculates a modular inverse and multiplies the two numerators by it. The same square dependency can be extracted by multiplying its right-hand square root by the common residuals. This gives a testable change to the representation of a classical congruence of squares. Silverman describes MPQS dependencies, and Lenstra and Manasse give the large-prime cycle construction in which outside prime exponents become even. [Silverman, 1987](https://doi.org/10.1090/S0025-5718-1987-0866119-8) · [Lenstra and Manasse, 1994, §1](https://doi.org/10.1090/S0025-5718-1994-1250773-9)

## Exact identity

Suppose two relations satisfy $u_i^2\equiv r s_i\pmod N$. Include the known polynomial coefficient in each signed $s_i$. Write $Z=u_1u_2$ and $v=s_1s_2$. Then $Z^2\equiv r^2v\pmod N$. For an unpaired smooth row take $r=1$. The stock matrix uses the sign and factor-base exponents of $v$. For any dependency with $\prod_i v_i=Y^2>0$, set $X=\prod_i Z_i$ and $D=\prod_i r_i$. If each $r_i$ is a unit modulo $N$, then

$$
\gcd(X\pm DY,N)=\gcd(XD^{-1}\pm Y,N).
$$

Multiplication by the unit $D$ preserves the gcd with $N$ for either sign. The statement applies to composite residuals, repeated residuals and nonsquarefree moduli. An implementation can retain the original integer signs and use the same matrix and dependency order. With $N=77$, the polynomial values $10^2-77=23$ and $13^2-77=4\cdot23$ have common residual $23$. The new row has $Z=130$ and $v=4$. The gcds of $130-46$ and $130+46$ with $77$ give $7$ and $11$.

## Implementation and evidence

The single-worker branch checks that each matched residual is a unit, stores the unscaled numerator and one 32-bit residual per row, and collects selected residuals into exact 64-bit products in Rust. The native Montgomery or GMP extractor multiplies each packed word into $Y$. The collector discards the same nonunit and duplicate matches as stock. Before a retry that checks absolute integer numerators for duplicates it reconstructs the exact original GMP representatives and releases the extra array. Multithreaded collection uses stock normalization. The full driver keeps the original completion and A4 checks. [Scalar Rust packing](carry.rs) · [Build and integration](carry_build.py)

The native fixture covers a smooth row, an opposite-sign duplicate, a nonunit match, a composite unit residual, restoration of exact duplicate keys, and extraction using dense or sparse matrices at 50, 92 and 150 bits. Independently, all 667 qualifying single-row and two-row dependencies in a small enumeration gave the same gcds for both signs. Of those, 251 split the modulus. The enumeration covers 54 odd composites below 200, coordinates 1–64 and unit pairs drawn from $u^2-N$. Both complete binaries returned the expected factor lists on all 64 ordinary K/L inputs, with 352 A4 checks per arm and zero PARI fallbacks. [Native fixture](carry_fixture.c) · [Enumerator and complete-driver check](carry_check.py) · [Verification counts](carry_check.json)

The previous exact-division variant eagerly normalized every matched numerator and ran about 0.5% slower on two balanced panels. The present candidate still pays a unit check on each accepted match and pays for its additional products at extraction. In the archived ordinary K/L clocks the entire smoothness stage occupies 5.75% of complete elapsed time. Even a free replacement of the *whole* stage would improve speed by a factor of only 1.061 if other costs stayed fixed. A whole-request paired timing must cover ordinary inputs that never enter this path as well as those that do. [Earlier normalization comparison](../tifa104/cofactor_lift.md) · [Per-stage original measurements](internal_budget.tsv) · [Frozen whole-request protocol](comparison.md)
