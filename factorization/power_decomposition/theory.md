# Maximal perfect-power decomposition before factorization

For a positive integer $n>1$, let $E(n)$ be the largest positive exponent for which $n=a^{E(n)}$ with integer $a>1$. Unique factorization gives $E(n)=\gcd_{p\mid n}v_p(n)$. The corresponding base $a$ is unique and has $E(a)=1$. If the factorization of $a$ contains $p^h$, its contribution to $n$ is $p^{hE(n)}$. The empty factorization of 1 is handled separately with the convention $(a,E)=(1,1)$. The power stage certifies an identity in the integers independently of the A4 verdicts on the resulting factors.

## Exact exclusions and stopping

A prime exponent $e$ can occur only if $2^e\le n$. Each known positive valuation $v_p(n)$ restricts $e$ to its prime divisors. When all primes below $L$ have been ruled out as factors, any possible base also has size at least $L$, so only exponents satisfying $L^e\le n$ remain. For an exact extraction $n=x^e$, the new exponent is $E(n)/e$. If an earlier prime $f$ failed on $n$, it cannot divide $E(x)$. It therefore suffices to strip each prime degree as long as it succeeds and advance monotonically until the remaining upper bound is exhausted.

Let $q$ be a prime with $e\mid q-1$. For $q\nmid n$, the multiplicative group modulo $q$ is cyclic, so $n$ is locally an $e$-th power exactly when $n^{(q-1)/e}=1\pmod q$. Failure proves that the integer has no $e$-th root. A zero residue passes this local test and may instead supply an exact positive valuation. On a complete period modulo $q$, the passing fraction including zero is $(1+(q-1)/e)/q$. For any fixed $e$ the fractions multiply across *distinct* witness primes on a complete period of their product, by the Chinese remainder theorem. These are counts of candidates that require further testing. A surviving candidate still requires an exact integer root or another exact argument. [Bach and Sorenson, *Sieve Algorithms for Perfect Power Testing* (1993)](https://doi.org/10.1007/BF01228507)

The same group calculation can retain information through successful root extractions. Suppose $n\bmod q$ has order $t$, and let $v_f(t)=h>0$ and $v_f(q-1)=m$ for a prime $f$. If $n=a^E$ and $a\bmod q$ has order $s$, then $t=s/\gcd(s,E)$. The inequality $h>0$ gives $v_f(E)=v_f(s)-h\le m-h$. Once $j$ factors of $f$ have been extracted, this original witness leaves at most $m-h-j$ further factors of $f$. A witness with $h=0$ gives no such bound. This is a possible way to reuse a small-modulus lookup across repeated roots. The implementation cost of that reuse requires a separate measurement.

## What the population can establish

Let $C(X)$ count perfect powers between 2 and $X$ inclusive. For each degree $k$, there are $\lfloor X^{1/k}\rfloor-1$ possible integer bases. An integer with maximal exponent $E$ occurs at precisely the degrees dividing $E$. Möbius inversion therefore counts it once when $E>1$ and zero times when $E=1$, giving

$$
C(X)=-\sum_{k=2}^{\lfloor \log_2 X\rfloor} \mu(k)\bigl(\lfloor X^{1/k}\rfloor-1\bigr).
$$

The count for uniform $b$-bit inputs is $C(2^b-1)-C(2^{b-1}-1)$. Integer roots and integer arithmetic give the following values. Products of two distinct primes always have $E=1$. An experiment that generates powers measures a different input distribution. [Nyblom, *A counting function for the sequence of perfect powers* (2006)](https://austms.org.au/wp-content/uploads/2025/01/Nov06-335.pdf)

| Bits | Exact count of powers | Fraction of all integers at this width |
|---:|---:|---:|
| 64 | 1,258,512,688 | $1.364482\times 10^{-10}$ |
| 96 | 82,442,998,065,776 | $2.081154\times 10^{-15}$ |
| 128 | 5,402,927,688,655,375,233 | $3.175555\times 10^{-20}$ |

Use matched complete times to interpret the prevalence of powers. If preprocessing adds an average of $c>0$ time on ordinary numbers and saves an average of $s>0$ on powers, its expected time is lower when the power fraction exceeds $c/(c+s)$, provided the two conditional input distributions stay fixed. Frequency alone cannot supply the time spent factoring either class. Repeating the primitive-base computation inside the reference backend may change $c$.

## Prior algorithms and controls

Bach and Sorenson studied modular nonresidue sieves, exact valuations from trial division and approximate root computations. Bernstein subsequently proved maximal-exponent classification in $b^{1+o(1)}$ bit operations. Bernstein, Lenstra and Pila reduced this to $b(\log b)^{O(1)}$ by refining candidate roots and the input to a coprime basis. These results concern recognition and decomposition of powers. The residual task is to factor the primitive base. Residue screening and valuation gcds therefore have established prior art. [Bach and Sorenson](https://doi.org/10.1007/BF01228507) · [Bernstein (1998)](https://doi.org/10.1090/S0025-5718-98-00952-1) · [Bernstein, Lenstra and Pila (2007)](https://doi.org/10.1090/S0025-5718-06-01837-0)

GMP's `mpz_perfect_power_p` reports the existence of a power. The manual describes using small-prime multiplicities to restrict the degrees. FLINT's `fmpz_is_perfect_power` can return a proper divisor of the maximal exponent on multi-limb inputs. An exact classification baseline repeats it on the returned root. The pinned FLINT full factoring backend already recognizes and recursively handles powers after its primality check in `fmpz_factor_no_trial`. PARI's `Z_isanypower` returns the maximal exponent and an optional root directly. Its 2.19.1 source collects small-prime valuations and uses dedicated square and 3/5/7 tests before the larger exponent searches. [GMP 6.3 manual, §15.5.4](https://gmplib.org/gmp-man-6.3.0.pdf) · [Pinned FLINT power routine](https://github.com/flintlib/flint/blob/7ba1360cd9a71a7a3e226c267dd713ab30e1d410/src/fmpz/is_perfect_power.c) · [Pinned FLINT factoring recursion](https://github.com/flintlib/flint/blob/7ba1360cd9a71a7a3e226c267dd713ab30e1d410/src/fmpz_factor/factor_no_trial.c) · [PARI integer power functions](https://pari.math.u-bordeaux.fr/dochtml/html-stable/usersch5.html) · [PARI 2.19.1 source distribution](https://pari.math.u-bordeaux.fr/pub/pari/unix/pari-2.19.1.tar.gz)
