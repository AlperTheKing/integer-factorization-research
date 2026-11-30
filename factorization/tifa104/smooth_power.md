# Three modular squarings in the SIQS smooth-part test

TIFA screens batches of eight one-limb odd candidate parts on one software thread. It reduces the product of the factor-base primes and performs six Montgomery squarings to expose high prime multiplicities. This experiment reduces the count to three by changing the product TIFA builds once per SIQS context. Christine Swart proposed weighting small primes for this purpose, as Bernstein records in §3 of *How to find smooth parts of integers*. The experiment tests its value in the expanded scalar TIFA package. [Bernstein, §§2–3](https://cr.yp.to/factorization/smoothparts-20040510.pdf#page=5) · [Expanded package](fast_library.md)

## Exact product and residual

Let $S$ be TIFA's factor base. For the odd part $v$ of a nonzero candidate with $v<2^{64}$, set

$$
 Z=2\prod_{\substack{p\in S\\p\ {\rm odd}}}p^{a_p},\qquad
 a_p=\max\left(1,\left\lceil\frac{\lfloor\log_p(2^{64}-1)\rfloor}{8}\right\rceil\right).
$$

Then $\gcd(v,Z^8)$ equals the largest divisor of $v$ supported on $S$. For every odd $p\in S$ we have $8a_p\geq \nu_p(v)$, whereas primes outside $S$ have zero valuation in $Z$. The exact residual is $v/\gcd(v,Z^8)$. TIFA includes 2 in every base and removes the candidate's entire power of 2. Montgomery scaling introduces only units modulo the odd part, preserving both the gcd and the zero test.

Each $a_p$ is the smallest positive exponent that handles every such $v$ with one eighth power. A further copy of $p$ is needed whenever $p^{8k+1}<2^{64}$ for another integer $k\ge1$. The successive odd-prime cutoffs come from the integer roots 138, 13, 5 and 3. The Rust routine adds four extra copies of 3, three of 5, two of primes 7 through 13 and one of primes 17 through 137, whenever those primes belong to the base. The native GMP bridge multiplies groups of these factors into a separately allocated integer. [Rust implementation and integer cutoff test](smooth_power.rs) · [Build and native integration](smooth_power_build.py)

The specialization applies to SIQS contexts whose modulus has at most 104 bits. Inside those contexts the one-limb paths, both packed and scalar, use three squarings. The two-limb and general-GMP fallbacks retain the original sufficient exponent whenever the odd part requires it. Adding prime powers to $Z$ preserves its support, so these fallbacks give the same residual. SIQS contexts above 104 bits use the native screening functions and original product. The longer product can add work to each remainder calculation.

## Verification

The independent oracle repeatedly trial-divides each absolute candidate by every factor-base prime. A C diagnostic compares the smoothness decision and, for partial relations, the entire residual against the weighted native test. It exercises the block routine, the scalar routine using a supplied remainder and the scalar routine calculating its own remainder. The 80- and 120-bit archives contain actual reduced polynomial values. The constructed cases include powers of factor-base and foreign primes, mixed factors, negative values, pseudorandom integers, and both sides of the 64-, 127- and 128-bit transitions. [Reference computation](smooth_power_check.py) · [Native diagnostic](smooth_power_test.c) · [Input archive](cofactor-low8.txt.gz)

| Source | Contexts | Candidates | Odd part below 2⁶⁴ | Smooth over its base | Sum of original / weighted product sizes in 64-bit limbs |
|---|---:|---:|---:|---:|---:|
| 80-bit SIQS archive | 8 | 6,658 | 6,658 | 400 | 141 / 153 |
| 120-bit SIQS archive | 8 | 27,407 | 104 | 740 | 543 / 559 |
| Constructed boundaries | 1 | 5,021 | 2,359 | 1,999 | 1 / 2 |

The candidate passed all 117,258 branch checks on the 39,086 inputs with each pinned release, 0.5.1 and 0.5.2. The diagnostic deliberately exercises the weighted implementation on wider archived inputs to test the fallback arithmetic. In the factoring service, a 120-bit SIQS context takes the native path. An additional Rust test independently recovered the exact minimum exponent by checked multiplication for every odd prime through 1,000.

## Reproduction

Use the matching configured stock build, expanded package, balanced synthetic-panel driver and GMP, FLINT and MPFR prefixes. The scalar compiler flags and existing archive are inherited from the matched release.

~~~sh
python3 -B smooth_power_build.py "$STOCK" "$EXPANDED" "$DRIVER" "$GMP" "$FLINT" "$MPFR" "$OUT"
python3 -B smooth_power_build.py --qa "$STOCK" "$EXPANDED" "$DRIVER" "$GMP" "$FLINT" "$MPFR" "$CHECK"
python3 -B smooth_power_check.py "$CHECK/oracle"
~~~

The balanced 0.5.2 benchmark executable had SHA-256 40e018b9403794d1dc0d280358dc9e20243b9be1fe542b801cb9067248e2f988. The candidate archive had SHA-256 46b2496709b29d8a0ec34dbaf154603cb0e28f0f1b2ad3ea68c53ee8f8950ce8.
