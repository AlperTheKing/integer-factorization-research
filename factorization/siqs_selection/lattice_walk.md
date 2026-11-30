# Incremental quotients for neighbouring lattice points

Fix a positive discriminant $D$, a modulus $r>1$ and a root $u^2\equiv D\pmod r$. For each small height $y$, the candidate search needs the two points $x\equiv uy\pmod r$ bracketing $y\sqrt D$ and their exact signed quotients $(x^2-Dy^2)/r$. The other orientation uses $-u$. Pollard describes restricting a sieve to a lattice for a fixed special prime. Here the congruence comes from an already observed partial relation. The recurrence below evaluates this particular set of neighbouring points. [Pollard, *The lattice sieve*](https://doi.org/10.1007/BFb0091538)

Let $a$ be the largest integer at most $\sqrt D$ that is congruent to $u$ modulo $r$, and put $c=(a^2-D)/r$. At the lower point $(x,y)$ maintain $q=(x^2-Dy^2)/r$ and $e=(xa-Dy)/r$. Both are integral because $x\equiv ay\pmod r$. The initial state at $y=1$ is $(x,q,e)=(a,c,c)$.

1. For height $y+1$ provisionally set $x'=x+a$, $q'=q+2e+c$, and $e'=e+c$. Expansion of the two defining quadratics proves these identities.
2. If $x'+r\le\lfloor(y+1)\sqrt D\rfloor$, increase $q'$ by $2x'+r$, then increase $x'$ by $r$ and $e'$ by $a$. The deficit of the provisional point is the sum of two deficits in $[0,r)$, so at most one such step is required.
3. The lower and upper points now have quotients $q'$ and $q'+2x'+r$. At an exact square boundary the lower point is the one on the boundary.

The floor values are shared by every anchor in a stream. Only initialization of each orientation uses a wide exact quotient. Subsequent heights use word additions, comparisons and doubling. For a point within $r$ of $y\sqrt D$, the quotient magnitude is bounded by $2y\sqrt D+r$. The implementation also bounds intermediate values before selecting word arithmetic. The result covers the generated points before filtering by primitivity, removing duplicates or checking smoothness. [Scalar Rust and checked range](lattice_walk.rs)

On 5,455 anchors from eight positive-discriminant streams, both orientations and four heights gave 87,280 points. Every coordinate matched direct floor reduction and every returned quotient was verified by multiplying it back by $r$. A further 28,256 points from 1,766 small synthetic cases include square discriminants, repeated roots and lower neighbours below zero. [Fixture and compiler settings](lattice_walk_check.py) · [Verification record](lattice_walk_check.json)

Eight interleaved blocks on the archived anchors gave 2.46 ns per generated point for direct floor reduction with a wide exact quotient and 1.14 ns for the recurrence (ratio 2.15). Both versions precompute the stream's four target floors and derive the upper quotient from the lower one. They generated the same checksum. The time covers only the two orientations and their quotient coordinates. [Kernel timings](lattice_walk_times.tsv)

Primitivity has a cheap exact test on this domain. Writing the lower point as $x=ay+kr$ gives $\gcd(x,y)=\gcd(kr,y)=\gcd(k,y)$ whenever $\gcd(r,y)=1$. At consecutive heights $k$ increases by precisely the correction bit in step 2. This identity also applies to the upper point with $k+1$.
