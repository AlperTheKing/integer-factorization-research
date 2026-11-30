# A dyadic lattice in the native SIQS search

The complete reference and candidate accept the modulus through the same general TIFA 0.5.2 dispatcher. At each confirmed split, the common Rust driver checks the exact product and calls A4 v2 on both factors. TIFA's internal dispatch and any retries are part of each search. Failure of the reference library fails the Rust call. [Complete driver](../cofactor_strategy/engine.rs) · [Library adapter](../parallel_ref.c) · [A4 configuration](../pairproof/a4_bridge.c)

## Coefficients and roots

Write $D=kN$, where $k$ is the actual native multiplier. The modified branch runs for $D\equiv1\pmod8$ with bit length from 70 through 136. Fix $e\in\{2,3,4\}$, half width $W$, and let $M$ be the odd squarefree product of $s$ split primes chosen by the native approximation algorithm with target $\sqrt{2D}/(2^eW)$. For a selected root $r\equiv1\pmod4$ satisfying $r^2\equiv D\pmod{2^{e+1}}$, the physical coordinate is

$$
u=2^e Mx+B,\qquad F(x)=M(2^ex)^2+2B(2^ex)+(B^2-D)/M.
$$

Every $B$ satisfies $B\equiv r\pmod{2^e}$ and $B^2\equiv D\pmod M$. Thus $u^2-D=MF(x)$ exactly, with $2^{e+1}\mid F(x)$. The ordinary native matrix can keep its prime factors of $M$ and its full signed $F$. The implementation forms the coefficients, roots and values from $N$. The upstream path remains available where its multiplier has a different residue. [Source integration](native_build.py) · [Base family](https://github.com/milanje/tifa/blob/v0.5.2/lib/utils/src/siqs_poly.c)

The smooth leading coefficient and the reuse of CRT terms follow the classical self-initializing quadratic sieve. [Alford and Pomerance, *Implementing the self initializing quadratic sieve*](https://math.dartmouth.edu/~carlp/implementing.pdf)

For each $q\mid M$ construct a CRT term $T_q$ from $2^{e-1}M/q$. Multiply by its modular inverse times a square root of $D$ modulo $q$ and choose the smaller absolute residue for the multiplier. Then $T_q$ agrees with a root modulo $q$ and vanishes modulo the other odd primes in $M$. Initially take the sum of terms and add $tM$ to match $r\pmod{2^e}$. Subsequent Gray-code sign changes add or subtract $2T_q$, a multiple of $2^e$. The stored prime-root progressions use the inverse of $2^eM$ at odd primes outside $M$. A change by $2T_q$ translates the roots by $-2T_q/(2^eM)$ in that prime field. TIFA continues to treat the primes of $M$ separately and computes their exact valuations from the norm. [Rust CRT alignment](native.rs) · [Independent small coefficients](math_check.py)

There are $2^s$ odd sign patterns. The choice $r\equiv1\pmod4$ fixes the overall sign among the two opposite dyadic classes, so the implementation visits all $2^s$ odd sign patterns. TIFA normally visits $2^{s-1}$ for its odd-coefficient polynomial. Consequently this change modifies the polynomial family and number of shifts per initialization. The step size, fixed divisor, residual smoothness and time to collect useful relations can all vary. The observed timings charge these changes together.

## Verification

In an untimed audit, the first training case at every width and factor-width shape ran all three families on one and two workers, for 72 successful complete calls. Both recovered factors matched the certified labels in all 72. Of these calls, 60 visited the modified family. At each actual full or Gray-code initialization in that branch the checker examined the dyadic congruence and every root at every odd factor-base prime outside $M$. Across 6,642 initialized polynomials the recorded run checked 4,226,242 such roots. The independent Python check also verified $B^2-D$ was divisible by $2^{e+1}M$ and that the input divided $D$. Worker scheduling can change the number of polynomials visited before a completed split. [Audit results](native_audit.tsv) · [Prime-root assertions](native_check.h) · [Audit driver](native_audit.py)

The build links the same complete native API, factor-base loader, GMP and object order into each experimental library. Level zero recompiles the three unmodified C translation units and verifies that each object is byte-identical to its corresponding member of the retained archive. All candidates link the same scalar Rust object. The retained input archive SHA-256 is b8a4d5f525b2ed5aaaaf38cc2f5a2f0349f34558d52c78e84048cf53d1e58d1c. The provider parameter selects the built directory. Both one- and two-worker results are complete searches of a single input.

~~~sh
rustc --edition=2021 --test native.rs -o /tmp/dyadic-align-test
/tmp/dyadic-align-test
python3 -B native_build.py "$TIFA_STOCK" "$TIFA_EXPANDED" "$TIFA_RETAINED" "$REFERENCES" /tmp/dyadic-native
python3 -B native_build.py "$TIFA_STOCK" "$TIFA_EXPANDED" "$TIFA_RETAINED" "$REFERENCES" /tmp/dyadic-audit --levels 2 3 4 --qa
python3 -B native_audit.py inputs.tsv "$RUNNER" /tmp/dyadic-audit "$A4PAIR_LIB" "$TUNING_GRID_DIR" "$EMPTY_GRID_DIR" /tmp/dyadic-audit.tsv
~~~

The stock build supplies its original compiler database. The expanded directory supplies its merged sieve source and the retained directory supplies the root-product/power8 archive and its SIQS source. The reference directory supplies the public bridge's link manifest. [Retained-library build](../../tifa104/root_product_study.md) · [Reference library build](../parallel_ref.py)
