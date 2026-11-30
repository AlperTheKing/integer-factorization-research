# Exact family-root initialization by reciprocal inversion

The reference root builder divides each family coefficient by each odd factor-base prime and inverts dA separately at those primes. The same first roots and Gray-code shifts can be expressed using the residues pᵢ⁻¹ modulo ℓ, where pᵢ runs over the q primes chosen for A. This permits a fixed-modulus simultaneous inversion per chosen prime and reusing its output across families. It changes only the calculation of root and correction tables. [Native first roots and Gray corrections](https://github.com/danaj/msiqs/blob/9aae19efead320e4848464997c29c5fea3baaef4/siqs.c#L3580-L3647)

## Reciprocal identity and finite-word evaluation

Let p and ℓ be distinct positive primes and 1≤v<p the inverse of ℓ modulo p. Set

$$u=\frac{1+(p-v)\ell}{p}.$$

The numerator is divisible by p, and p·u≡1 modulo ℓ. Also 1≤u<ℓ since 1+(p−1)ℓ<pℓ for ℓ>1. Thus u is exactly the least positive representative of p⁻¹ modulo ℓ. The same proof holds for any two coprime integers above one.

For a fixed p, input the residues of all desired ℓ≠p into a prefix-product batch inversion in the field modulo p. With m≥1 entries, one field inversion and 3(m−1) modular multiplications suffice, using m prefix words. The residue ℓ=p must be omitted because the total product would vanish. Other selected primes may be included when building a reusable whole row. If all requested ℓ and p are 32-bit words and p is odd, take w=p⁻¹ modulo 2³² once. The low word of (1+(p−v)ℓ)w is the ordinary integer u because the exact quotient is smaller than 2³². Wrapping unsigned multiplication therefore avoids a hardware division after each batch inversion. A 64-bit implementation that uses ordinary division can hold the entire 32-bit-by-32-bit numerator. Zero-length lists need no inversion.

Simultaneous inversion using one product inverse is classical Montgomery arithmetic. The transposition here uses the elementary Bézout identity above to convert a fixed-p batch into varying-ℓ inverses. [Montgomery, *Speeding the Pollard and Elliptic Curve Methods of Factorization*, 1987](https://doi.org/10.1090/S0025-5718-1987-0866113-7) · [FLINT simultaneous-inversion operation count](https://flintlib.org/doc/algorithms/arithmetic/batch-inversion.html)

## Roots and corrections

Write A=∏pᵢ for distinct odd primes with nonzero square roots of K=kN modulo pᵢ, and d=1 or 2. The native generator forms Hᵢ=(A/pᵢ)γᵢ. Use the representative γᵢ actually chosen to construct Hᵢ. The native code folds its positive inverse-root representative into [1,pᵢ/2]. The same algebra works with signed representatives if their signs agree with the Hᵢ and Gray update convention. The first B is ΣHᵢ+δA, with δ=1 only when adding A makes B odd in d=2 mode. The later Gray steps leave this fixed offset intact.

At each unselected odd ℓ, dA is a unit, so uᵢ=pᵢ⁻¹ modulo ℓ gives three identities:

$$
(dA)^{-1}=d^{-1}\prod_i u_i,\quad B/(dA)=d^{-1}(\delta+\sum_i\gamma_i u_i),
\quad 2H_i/(dA)=(2/d)\gamma_i u_i\pmod\ell.
$$

Let s be the native choice of square root of K modulo ℓ and M the half-interval. The stored first roots are M−B/(dA)±s/(dA) reduced modulo ℓ and sorted. An odd prime dividing the multiplier has s=0 and therefore a repeated root in the two native array slots. Subsequent subtraction of 2Hᵢ from B adds the correction to both roots; addition subtracts it. Re-reducing and sorting after each step gives the original arrays. The last chosen prime is present in the product and first-center sum even though Gray code never flips its bit. When d=2, multiplication by d⁻¹ modulo an odd ℓ can use (x+(x mod 2)ℓ)/2 for 0≤x<ℓ; widen the addition if necessary. Canonical representatives and signed remainders must be normalized before this step.

Prime 2 and the selected primes retain special formulas. For d=2, K≡1 mod 8 and odd B give both residues modulo 2; for d=1 the root is M+C modulo 2, where C=(B²−K)/(dA). At p=pⱼ|A, the unique root is M−C/(2B) mod p. Let P=dA/p. For a change of Hᵢ with i≠j, the positive correction for subtracting 2Hᵢ from B is 2(Hᵢ/p)/P. On the diagonal write B=±Hⱼ+pT. Substitution into −C/(2B) gives −T/P∓((Hⱼ²−K)/p)/(2HⱼP) mod p. Flipping +Hⱼ to −Hⱼ adds ((Hⱼ²−K)/p)/(HⱼP). These agree with both special-case corrections in the native routine, including signed K. No inverse of p modulo itself enters.

## Scope and work

On an ordinary ell, this calculation replaces a multiprecision A reduction and an inverse, plus multiprecision B and Hᵢ reductions, by a product and dot products using q word residues. A freshly built atlas of all q inverse rows costs q batch inversions plus O(qF) word operations and can pay more than the original inversion loop. Lazy reuse can reduce construction across subsequent A choices. In the three serial q=6 QA cases, 565, 687 and 813 families needed 214, 257 and 270 distinct selected primes, respectively. Full four-byte rows against 4,677, 5,424 and 6,293 factor-base entries would occupy roughly 3.82, 5.32 and 6.48 MiB per input before auxiliary storage. Repeating the arithmetic once per family, using a bounded cache, or constructing immutable rows on demand has different setup and memory costs. [Native family choices](native-families.json.gz)

A row depends on the exact ordered factor base and p. Owned workspaces for different inputs or retries can use different orderings. Sharing within an input requires immutable published rows and race-free initialization; a per-worker cache trades duplicate arithmetic and memory for simpler ownership. All workers still need mutable private current roots and Gray-code state. The root formulas do not constrain the upstream scheduler or the sequence in which workers obtain polynomial families.

The independent checker enumerated every eligible subset of one to three primes drawn from 3 through 19 for each nonzero K from −24 to 24, with shifts 0 and 13 and both permitted parity modes. All 21,644 computed root sets across 3,104 Gray polynomials matched a full scan of the corresponding residue field. The checks cover 664 ramified ordinary columns, both δ values for d=2, and selected-prime diagonal flips. The reciprocal was additionally checked on 6,431 small coprime word pairs and 42 pairs including values close to 2³². These are exact arithmetic and small-domain checks; elapsed-time comparisons require a separate build with the same selected families. [Executable checker](root_math.py) · [Coverage counts](root_math.json)
