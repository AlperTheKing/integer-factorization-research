# Prime-local certificates for all signed offsets

On the 132 balanced 72–104-bit semiprimes in the published panel, congruences alone exclude every integer equation $t^d-s^d=kN$ for $d=3,5,7$ and $1\le |k|\le4096$. There are 4,583,040 distinct positive-multiplier candidates per degree after the gap reduction. The last necessary prime in the ascending sieve was 89 for cubes, 59 for fifth powers, and 61 for seventh powers. In each case the final prime excluded the one remaining candidate. For negative multipliers swap $t$ and $s$. [Prime-by-prime exclusions](odd_offsets_check.tsv) · [Rust verifier](odd_offsets_check.rs) · [Input panel](../tifa104/root_product-inputs.tsv)

For positive $k$, set $g=t-s>0$. Since $d$ is odd, the real minimum of $(s+g)^d-s^d$ over $s$ occurs at $s=-g/2$, with value $g^d/2^{d-1}$. Each certified $N=pq$, $p<q$, satisfies $p^2>4\cdot4096q$. This implies $p^3>4kN$ and therefore $p^d>2^{d-1}kN$ for every $d\ge3$, since $p\ge2$. Thus $g<p$. The identity $g\mid kN$ and coprimality give $g\mid k$. Put $m=k/g$. The verifier visits all 34,720 positive pairs $gm\le4096$ per input and degree, including nonunits among $t,s$. The supplied factors verify the known input class and the gap bound. The congruence sieve uses only $N,d,g,m$. [Related all-offset integer argument](odd_geometry.py)

At a prime $r\nmid g$, set $a=s/g\pmod r$. A solution requires

$$
mN\,g^{1-d}\in\{(a+1)^d-a^d:\ a\in\mathbb F_r\}\pmod r .
$$

If $r\mid g$, expand $\big((s+g)^d-s^d\big)/g$ over the integers before reduction. Only the term $ds^{d-1}$ remains modulo $r$, so $mN$ must lie in that second image. This includes the case $r\mid d$. Each exclusion identifies a local impossibility for all integer $s$, of either sign. The earlier verifier used composite moduli, a different polynomial in $|t+s|$, and exact inversion for its survivors. The local certificate above used ascending primes and excluded all 13,749,120 tuples before any integer-root search. [Earlier verifier](odd_offsets.rs)

The table records the first excluding prime, aggregated by degree. Its SHA-256 is `12e75979cc7306b6a25608a7f4d94aa5888a461f55e8f4b5b71a794fae1997cf`. A separate test forms the integer binomial polynomial directly, checks both possible images against every residue at primes through 43, and verifies constructed signed solutions and gaps divisible by each prime through 1021.

~~~sh
rustc --edition=2021 -O -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp \
  odd_offsets_check.rs -o /tmp/odd_offsets_local
/tmp/odd_offsets_local < ../tifa104/root_product-inputs.tsv > /tmp/odd_offsets_local.tsv
cmp /tmp/odd_offsets_local.tsv odd_offsets_check.tsv
rustc --edition=2021 -O --test odd_offsets_check.rs -o /tmp/odd_offsets_local_tests
/tmp/odd_offsets_local_tests --test-threads=1
~~~
