# A small Dirichlet-character witness and a proposed factor extraction

The Lean FRO and the Mathlib Initiative certified the formal proof of the Riemann hypothesis released by Levent Alpöge on 20 November 2026. Independent checks also verified the stated zero-location theorem for Dirichlet $L$-functions. This permits the use of existing theorems whose analytic hypothesis is precisely Dirichlet GRH. Each algorithmic consequence still has its own hypotheses. [Lean and Mathlib statement](https://leanprover-community.github.io/blog/posts/riemann-hypothesis/) · [Independent verification](https://math.mit.edu/~drew/grh/)

For $N=pq$ with distinct odd primes, the Jacobi symbol $\chi(a)=(a/N)$ on the units is the product of the two local Legendre symbols. Its kernel is a proper subgroup. Lamzouri, Li and Soundararajan, Theorem 1.1(2), show under GRH that if $N\ge3000$ has no prime divisor below $(\log N)^2$, every proper subgroup of the unit group omits a prime $\ell\le(\log N)^2$. Here and below $\log$ is natural. In particular, a prime of Jacobi symbol $-1$ exists in this range for the large balanced products in this experiment. This locates a base at which the two local quadratic characters disagree. The observable value is their product. [Theorem and stated hypotheses](https://www.math.ksu.edu/about/personal/xiannan/papers/QuaResL1ver2Sound.pdf)

## What the Euler half-power can recover

One possible extraction computes $x=a^{(N-1)/2}\bmod N$ and takes $\gcd(x-1,N)$ and $\gcd(x+1,N)$. For a unit $a$, put $g=\gcd(p-1,q-1)$. A necessary and sufficient condition for either gcd to contain $p$ is

$$
\operatorname{ord}_p(a)\mid g .
$$

Indeed $x=\pm1\bmod p$ is equivalent to $a^{N-1}=1\bmod p$, and the order divides $p-1$. Since $pq-1\equiv q-1\bmod p-1$, the claimed criterion follows. The condition at $q$ is symmetric. If $g=2$ and $2\le a<p-1$ with $p<q$, neither local residue of $a$ can be $+1$ or $-1$. Both gcds are therefore 1 for **every** such base, even if the local characters differ. This argument applies to 60 of the 132 panel inputs for all bases in the tested interval.

For example $N=77$, $a=2$ has Jacobi symbol $-1$ and $2^{38}\equiv25\bmod77$. The gcds of 24 and 26 with 77 are both 1. On the positive control $N=21,a=2$ the same rule returns the factor 3. These two outcomes delimit the particular conversion tested here.

## Exhaustion of the small-base interval

On the 132 published 72–104-bit inputs, selecting the least positive base $a\ge2$ with Jacobi symbol $-1$ using $N$ alone gave bases 2 through 19. The counts for $a=2,3,5,7,11,13,19$ were 62, 31, 27, 4, 5, 2 and 1. All 132 had opposite local signs and both half-power gcds equal to 1. For a complete window check let $b$ be the bit length and search through $\lceil49b^2/100\rceil$. This includes the theoretical bound because $\log N < b\log 2 < 0.7b$.

Across 506,680 input–base pairs, 250,588 had Jacobi symbol $-1$. Both gcds were 1 on every pair. The checker uses the public factor labels for the exhaustive order criterion, after the independent input-only choice of witness. A separate arbitrary-precision calculation directly evaluated the half-power and both gcds modulo $N$ at every base. This result tests the specified conversion. It gives no general lower bound for factorization and no timing ratio. [Rust checker, test cases and CLI](characters.rs) · [Certified inputs](../reference104/replication-inputs.tsv)

~~~sh
rustc --edition=2021 -O -D warnings factorization/character104/characters.rs -o /tmp/characters
/tmp/characters
/tmp/characters --window
rustc --edition=2021 -O --test factorization/character104/characters.rs -o /tmp/character-tests
/tmp/character-tests --test-threads=1
~~~
