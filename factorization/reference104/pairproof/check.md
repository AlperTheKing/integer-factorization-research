# Independent checks of exact cofactor proofs

The differential checker passes the same unsigned integer to the new proof function, PARI's exact `isprime`, FLINT and the official TIFA 0.5.2 prover. It also calls the public TIFA certificate checker on every two-word certificate produced. For the FLINT oracle, an unconditional compositeness result from BPSW ends the call. Every surviving two-word input then receives FLINT's exact primality test. PARI acts as an independent oracle because the new proof uses FLINT for arithmetic and fallback. [PARI isprime](https://pari.math.u-bordeaux.fr/dochtml/html-stable/Arithmetic_functions.html#isprime) · [FLINT primality functions](https://flintlib.org/doc/fmpz/index.html) · [TIFA release](https://github.com/milanje/tifa/releases/tag/v0.5.2)

The TIFA timing control calls the published scalar `is_prime_u64` on one-word inputs and `tifa_prove_prime` on two-word inputs, including allocation and destruction of each certificate. Its three outcomes distinguish an exact proof, a definite composite and an inconclusive attempt. An inconclusive attempt triggers exact FLINT verification. The separate audit deliberately uses a reserved nonzero options field to produce a genuine inconclusive TIFA status and checks recovery on inputs with both possible answers. The archive SHA-256 pin is checked before linking. [Control implementation](check_tifa.c) · [Build](check_tifa_build.py) · [TIFA proof interface](https://github.com/milanje/tifa/blob/v0.5.2/lib/algo/include/prime_cert.h)

## Why the discriminant check is sound

Let $F>2$ be the product of the prime powers established by the witnesses. On the $n-1$ side, for each prime power $q^e$ credited, the Fermat congruence and the gcd witness force the order of the base modulo **every** prime divisor $p$ of $n$ to contain $q^e$. Thus every $p$ is $1$ modulo $F$. Different bases can establish different prime powers on this side.

On the $n+1$ side the trace $P$ and discriminant $P^2-4$ must be common to every credited prime power. The Jacobi condition makes the discriminant coprime to $n$. At each $p\mid n$, a root $u$ of $X^2-PX+1$ belongs to a cyclic group of size $p-1$ or $p+1$. Since $u$ is a unit, $u^j+u^{-j}=2$ is equivalent to $(u^j-1)^2=0$ in the residue field, hence to $u^j=1$. The Lucas end condition and gcds therefore force $F$ to divide the local order, so that each $p$ is $+1$ or $-1$ modulo $F$. Replacing the trace could change which sign applies. The implementation restarts the credited set for each new trace. [Brillhart, Lehmer and Selfridge](https://doi.org/10.1090/S0025-5718-1975-0384673-1)

On the minus side any composite would split as $n=(aF+1)(bF+1)$ with $a,b\geq1$. Then $m=(n-1)/F=Ft+d$ where $t=ab$, $d=a+b$ and $d^2-4t=(a-b)^2$. On the plus side $n=-1\bmod F$, so a split has one factor in each sign class, $n=(aF+1)(bF-1)$. This includes prime powers. Now $m=(n+1)/F=Ft+d$ with $d=b-a$, so $d^2+4t=(a+b)^2$.

Both factors are at least $F-1$, bounding $a,b$ by $B=1+\lfloor(n+1)/(F(F-1))\rfloor$. The candidate enumerates $d=m\bmod F$ in the interval $[0,2B]$ on the minus side and $[-B,B]$ on the plus side. If $B>4F$, it takes the inconclusive route. If a nonnegative square occurs, it defers the decision even if some additional conditions might have ruled this split out. A real composite represented above cannot be excluded. The short cut $(F-1)^2>n$ is sufficient on both sides. The signed integer products are safe over the route $n<2^{112}$, since the loop can be entered only when $F\leq1+\sqrt n$ and $B\leq4F$. The Rust test binary enables overflow checking as well.

## Results

The final library agreed with all exact reference decisions on **6,864 distinct integers**, including 1,448 primes and 5,416 nonprimes. The stock TIFA run classified 4,971 inputs on its word path and 1,501 two-word composites on its native proof path. It produced independently checked certificates for 392 two-word primes. Every forced inconclusive case, 13 in all, recovered its correct decision. The private-function checks retained all 511,845 constructed valid splits, including 4,841 of 82–112 bits, and gave zero incorrect decisions in 8,180 unscreened side calls. An inconclusive side call is permitted. The minus side alone certified 1,020 primes and rejected 3,067 composites. The plus side certified 1,015 primes and rejected 2,795 composites. [Decisions and corpus](check-corpus.tsv.gz) · [Hashes and counts](check-result.json) · [Stock build](check-stock-build.json)

The embedded A4 adapter has a different contract. On each of the 384 fresh timed products we recorded its actual verdict for the modulus and for each prime factor. All 384 moduli were classified composite. Of the 768 prime factors, 96 received a proven-prime verdict and 672 received a probable-prime verdict. All 384 larger factors were in the latter group. The separate 12 warmups and 34 small or boundary fixtures brought the audit to 1,222 calls. Every reference label was independently checked with PARI and guarded FLINT. Repeated successful random checks on a sample do not establish the advertised per-composite error bound. [Recorded A4 verdicts](check-a4-calls.tsv.gz) · [Counts and binary pins](check-a4-result.json) · [A4 audit](check_a4.py)

## Coverage and reproduction

The corpus includes a complete interval of small integers, pseudoprimes to consecutive prime bases, squares and higher prime powers, Carmichael numbers, smooth neighbours, random primes, integer limb boundaries, and both the prime factors and the composite products from the earlier confirmation panel. All cases are synthetic or published mathematical fixtures. The twelve- and thirteen-prime-base bounds are strict, so the least strong pseudoprimes at those thresholds are included explicitly. [Sorenson and Webster](https://arxiv.org/abs/1509.00864) · [Corpus generator and checker](check.py)

The private-function fixture separately exercises the exclusion criterion on constructed products of the two required forms and calls both proof sides directly on every odd input from 13 to 8191. Direct calls reach witness code even when the public screening stage normally decides that integer immediately. Trial division supplies the truth labels in this small range. The corpus addresses correctness and has a deliberately different distribution from the timed inputs. [Rust fixture](check_split.rs)

From this directory, use the reference build from the race study, the exact-proof build, installed PARI and FLINT shared libraries, and a fresh output directory.

~~~sh
python3 -B check_tifa_build.py "$PARALLEL_REF" "$STOCK_PROOF"
python3 -B check.py "$PROOF/libpairproof.dylib" "$STOCK_PROOF/libstockproof.dylib" \
    "$PARI_LIB" "$FLINT_LIB" ../race_join-inputs.tsv "$CHECK_DIR"
python3 -B check_a4.py "$A4_LIB" "$PARI_LIB" "$FLINT_LIB" "$STUDY_DIR/inputs.tsv" "$CHECK_DIR"
~~~
