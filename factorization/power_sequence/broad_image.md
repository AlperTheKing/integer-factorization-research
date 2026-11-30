# Direct recovery of a multiplier through 28 bits

Let $n=s b^k$ with $b\ge2$, $2\le s\le 2^{28}-1$, and unknown $k$. The program receives just $n$. For each selected integer $e$, the tables describe a modulus $M\le2^{32}-1$ and the image $H=\{u^e:u\in(\mathbb Z/M\mathbb Z)^\times\}$. When $e\mid k$ and $\gcd(n,M)=1$, the congruence $n\equiv s(b^{k/e})^e\bmod M$ implies $s\bmod M\in nH$, since inversion preserves $H$. The routine enumerates positive integers in these cosets up to the fixed bound. For each auxiliary prime $q$, it also checks the necessary equality $s^{(q-1)/\gcd(q-1,e)}\equiv n^{(q-1)/\gcd(q-1,e)}\bmod q$. Surviving candidates must divide $n$ properly and exactly, and $n/s$ must have an exact integer $e$-th root. If a prime coordinate of the modulus or a filter divides the input, the program instead returns that prime after checking proper divisibility. Either path provides an actual factor. The root certificate applies to the coset path. [Rust search](broad_image.rs) · [Earlier 20-bit search](../power_decomposition/residue_theory.md)

## Two fixed schedules

For each degree from 2 through 128, start with the [known-degree CRT tables](valuation.md), using modulus one as the starting point for the missing degree 109. The generator considers adjoining up to four distinct odd prime coordinates at most 4,093. A prime $q$ multiplies the image size by $(q-1)/\gcd(q-1,e)$. Restrict the combined modulus to 32 unsigned bits and the image to 3,072 classes. Keep an extension minimizing $V_e=|H|\lceil(2^{28}-1)/M\rceil$, a uniform upper bound on the number of enumerated positions for that wheel. The intermediate search retains one sub-bound modulus per image size. The resulting table is a finite construction; optimality over moduli is open. [Table generator](broad_image_build.py)

Each chosen degree gets a scheduling charge of $12+V_e$. Greedily select the affordable wheel with the smallest charge per newly covered exponent among $2,\ldots,128$. A degree covers all multiples of that degree. Ties choose the smaller charge and then the smaller degree. The two budgets, 1,536 and 32,768, depend only on these finite group cardinalities. The charge of 12 represents per-wheel work as a design assumption. The solver never receives a distribution label or exponent.

| Mode | Wheels | Exponents covered at 28 bits | Maximum enumerated positions | Maximum input reductions for wheel and filter residues |
|---|---:|---:|---:|---:|
| Modest | 34 | 55 of 127 | 1,054 | 17 |
| Full | 86 | 108 of 127 | 31,444 | 51 |

The compiled schedules and all their covered degrees are listed in the [build receipt](broad_image_build.json). For every covered $k$ and every input satisfying the displayed representation, either an earlier wheel returns a proper divisor, or a wheel with $e\mid k$ recovers a proper divisor. In the unit case the true $s$ belongs to the enumerated coset, passes all filters and gives the exact root $b^{k/e}$. In the nonunit case a shared prime is a proper divisor because $n=s b^k$ and the prime divides at least one of $s,b$. Both $s$ and $b^k$ exceed one, so the product is strictly larger than that prime. Coverage fractions count degrees, not probabilities for arbitrary factorizations. For a prime multiplier near $2^{28}$ and a prime base above the bound, with both coprime to the small moduli, the multiplier is the unique possible bounded divisor. On these inputs a successful wheel requires $e\mid k$. This gives an independent test of the exact predicted hit and miss sets.

The position bounds count candidate iterations before the auxiliary filters. Every candidate surviving the filters may incur its own exact divisibility check, and a divisor candidate may also incur quotient and root extraction. Each wheel can additionally test its finitely many small prime coordinates. The code packs least common multiples of wheel and filter moduli into 64-bit words, reuses each large-input remainder lazily and then reduces its result on a machine word. Static arrays of power images, modulus prime factors and auxiliary character values occupy **557,790 bytes** in total across the two schedules. This logical figure excludes wheel descriptors, compiler padding, the per-request remainder cache, executable code and shared GMP. Library setup, resident memory and complete solver times are measured separately. A failure preserves the previous output, so the caller can pursue another method. [Implementation](broad_image.rs) · [Independent checker](broad_image_check.py)

Bach and Sorenson studied modular screens for integer power recognition. Multiplicative subgroups, their cosets and the Chinese remainder theorem supply the identities used here. A prescribed power-divisor search and a bounded, unknown multiplier are related computational questions. This experiment evaluates a specific table construction and its incremental contribution to a complete factorization. [Bach and Sorenson (1993)](https://doi.org/10.1007/BF01228507) · [A deterministic algorithm for finding r-power divisors (2022)](https://doi.org/10.1007/s40993-022-00387-w)

## Reproduction

The scalar builder uses the pinned valuation-table source hash and the same 64-bit GMP arithmetic as the other arms. If the original table file is absent, the builder generates it and verifies it against the earlier receipt. Run from this directory.

~~~sh
python3 -B broad_image_build.py
python3 -B broad_image_check.py
~~~
