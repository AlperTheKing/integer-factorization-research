# Certifying a prime cofactor with a bounded order test

The scalar Rust entry point accepts the two 64-bit limbs of any unsigned 128-bit integer. The result is an exact Boolean primality decision. The special path handles candidates below $2^{112}$ on which FLINT's one-word or two-word preliminary test was inconclusive. That screen can certify small primes using deterministic Miller–Rabin bounds and can reject composites. An inconclusive order certificate goes through a Lucas compositeness test, then `fmpz_is_prime` on every survivor. The Lucas prefilter rejects the 113-bit Carmichael number 6571508287729366583324133671777689, which passes the base-2 screen. No per-input state or proved-prime cache persists across calls. [Rust decision and divisor exclusion](proof.rs) · [FLINT arithmetic and bounded word splitting](proof_bridge.c)

## Constructing the certificate

First try the multiplicative group using $m=n-1$, then the norm-one group using $m=n+1$. Strip all 309 primes through 2039 from $m$. For a residual of at most 64 bits, use FLINT's exact word-prime test, square detection, bounded Pollard–Brent splitting and bounded SQUFOF splitting. Unresolved composite parts earn zero credit. For a larger residual, try the exact preliminary test or one further level of the same two-sided certificate. The second recursion level uses only the preliminary test. The proven distinct primes $q$ of $m$ each have an exactly measured power $q^{v_q(m)}$. Try the largest powers first, stopping as soon as the divisor exclusion below succeeds.

On the minus side, require $a^m=1\pmod n$ and $\gcd(a^{m/q}-1,n)=1$. For every prime $p\mid n$ the order of $a$ modulo $p$ divides $m$ and contains its full power of $q$. Thus $q^{v_q(m)}$ divides $p-1$. The witnesses for different $q$ can use different bases $a$.

On the plus side choose one trace $t$ with Jacobi symbol $(t^2-4\mid n)=-1$. Let $u$ denote the class of $X$ in the quadratic algebra with defining polynomial $X^2-tX+1$. Its norm is one. The Lucas function $V_e=u^e+u^{-e}$ provides the tests $V_m=2\pmod n$ and $\gcd(V_{m/q}-2,n)=1$. Modulo each prime $p\mid n$, the discriminant is nonzero, so the quadratic algebra is a field or a product of fields. There $V_e=2$ forces $u^e=1$, since $(u^e-1)^2=0$ and there are no nonzero nilpotents. Conversely the gcd excludes $u^{m/q}=1$ at every such $p$. If the quadratic polynomial splits modulo $p$, the norm-one group has order $p-1$. If it is irreducible, the group has order $p+1$. Using the same trace for every $q$ makes that sign common to all selected powers. The product $F$ of those powers consequently divides $p-1$ or $p+1$.

On each side the bases are bounded by 12. Failure to find enough witnesses is inconclusive. A proper gcd is evidence of compositeness. A failed full-exponent test for a minus-side base, or a plus-side trace with the prescribed Jacobi symbol, also certifies compositeness in the screened range. These are classical order methods. [Brillhart, Lehmer and Selfridge, 1975](https://doi.org/10.1090/S0025-5718-1975-0384673-1) · [PARI's classical partial-factor proof criteria](https://pari.math.u-bordeaux.fr/dochtml/ref-stable/Basic_number_theory.html)

## Excluding the remaining products

Assume $F>2$. Put $s=+1$ on the minus side and $s=-1$ on the plus side, so $n\equiv s\pmod F$. For a composite $n$ there must be positive integers $a,b$ with

$$n=(aF+1)(bF+s).$$

On the minus side every prime divisor is $1\pmod F$. On the plus side every prime divisor has residue $+1$ or $-1$. Taking any prime factor and its complementary divisor gives opposite signs because their product is $-1\pmod F$. Either argument allows multiplicities.

If $(F-1)^2>n$, both proposed factors exceed $\sqrt n$ at their common lower bound, so the decomposition is impossible. Otherwise put $M=(n-s)/F$ and $d=b+sa$. Then $d\equiv M\pmod F$ and $ab=(M-d)/F>0$. The coefficient bound

$$a,b\le H=\left\lfloor (n+1)/(F(F-1))\right\rfloor+1$$

follows because either factor is at most $n/(F-1)$. For $s=+1$, enumerate $d$ in $[0,2H]$ at the prescribed residue and check whether $d^2-4ab$ can be a square. For $s=-1$, enumerate $d$ in $[-H,H]$ and check $d^2+4ab$. These quantities equal $(a-b)^2$ and $(a+b)^2$ on an actual split. If no enumerated candidate can be a square, compositeness is impossible. A candidate square leaves the result inconclusive. The code bounds work by requiring $H\le4F$, which allows at most nine lifts. On this range the discriminant fits in signed 128 bits. In detail, for $F\le 2^{40}$ the lift bound gives $|d|\le 8F\le2^{43}$. For $F>2^{40}$, $n<2^{112}$ implies $H<2^{33}+2$. Also $ab$ as computed from a surviving lift is smaller than $2^{112}$. The formula uses no floating-point rounding.

The algebraic exclusion takes place before exponentiation to select the candidate factors. A successful primality result still requires every selected order witness. The result is a bounded implementation of classical order and divisor constraints. The experiment does not establish a new asymptotic primality theorem.

## Verification and reproducibility

An independent diagnostic enumerated 614,499 explicit products of the required form, using $F=3,\ldots,75$ and three larger values up to $2^{54}-33$, coefficients up to 64 and both signs, within the special path's 112-bit limit. The actual exclusion function retained every split. On the earlier 288-product panel, the screen decided all 288 smaller primes and 168 larger primes. Of the remaining 120 larger primes, the minus side certified 17 and the plus side another 14. The fallback proved the other 89. The same factors were checked with FLINT's full interface. [Diagnostic and exact product enumeration](proof_check.py) · [Original labeled panel](../race_join-inputs.tsv)

Build in a fresh output directory with a current 64-bit FLINT exposing `n_ll_is_prime`, GMP and Rust. The build records the shared library, source and dependency hashes. The diagnostic links the same bridge object and runs the original Rust functions, adding a separate reporting main to a temporary executable.

~~~sh
python3 -B proof_build.py "$FLINT_PREFIX" "$GMP_PREFIX" "$BUILD"
python3 -B proof_check.py "$BUILD" ../race_join-inputs.tsv
~~~
