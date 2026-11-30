# A second residue wheel in interval BSGS

The two independently filtered lists have a direct precedent in Atkin's match-and-sort method for elliptic-curve point counting. Lercier's Proposition 29 writes the trace as a known residue plus a linear combination of two coprime moduli. Each coefficient is restricted by its own residue list. The algorithm then matches elements of the elliptic-curve group, handles the interval carry, and checks putative answers. Section 11.2.3 precomputes the distinct differences between consecutive allowed coefficients. Joux and Lercier also give the partial CRT candidates explicitly in their subsequent integer matching algorithm. [Lercier, §§11.2.2–11.2.3, pp. 177–180](https://perso.univ-rennes1.fr/reynald.lercier/file/Ler97a.pdf) · [Joux and Lercier, §2.1](https://doi.org/10.1090/S0025-5718-00-01200-X)

For semiprime factorization, Hittmeir's 2018 Theorem 7.1 filters baby exponents using the modular hyperbola, scans consecutive giants, and assumes a sufficiently large order when bounding the number of matches. His later Algorithm 6.1 joins two integer CRT lists and checks the discriminant. The closing discussion of §6 gives the multiplicative group identity for the shifted sum of two prime factors. McKee's rational difference-of-squares algorithm uses a different test, requiring prime-square divisibility when a prime divides a square. [Hittmeir, Theorem 7.1](https://arxiv.org/pdf/1608.08766#page=14) · [Hittmeir, §6](https://arxiv.org/html/2205.10074#S6) · [McKee, §§1–3](https://doi.org/10.1090/S0025-5718-99-01133-3)

## Exact interval

Let $N=pq$ with distinct odd primes, $A=\lceil 2\sqrt N\rceil$, and seek $z=p+q-A$ in the integer interval $[0,L)$, with $L>0$. Let $U$ and $V$ be allowed residues of the **offset** $z$ modulo $W$ and $Q$, respectively. The modular hyperbola gives these sets by subtracting $A$ from the allowed sums. The unit-based construction assumes $N$ coprime to both wheels.

The Rust tables also cover a prime factor of $N$ dividing a wheel. For modulus $m$ define $S_m(N)=\{x+y\bmod m:xy\equiv N\pmod m\}$. At even $m$ an odd product forces both residues to be odd. At odd $m$ the constructor enumerates every residue, including nonunits. For any unit scale $s$ the change of variables $(x,y)\mapsto(x/s,y/s)$ gives $s^{-1}S_m(N)=S_m(Ns^{-2})$. Thus the table at the scaled product tests whether $A+sj$ is admissible even if $N$ is a nonunit. Only the scale has to be invertible. [Native wheel construction](split.rs) · [Exhaustive scaled-wheel checks](split_native_check.md)

Take positive integers $M,Q$ with $W\mid M$ and $\gcd(M,Q)=1$. Each integer $z$ has one representation $z=iM+jQ$ with $0\le j<M$, because $j$ is the unique solution of $jQ\equiv z\pmod M$ in this range. The baby set is $J=\{0\le j<M\mid jQ\bmod W\in U\}$. The giant test is $iM\bmod Q\in V$. For nonempty $J$, a sufficient inclusive giant interval is

$$
\left\lceil\frac{-Q\max J}{M}\right\rceil
\le i \le
\left\lfloor\frac{L-1-Q\min J}{M}\right\rfloor.
$$

Each collision must still pass $0\le iM+jQ<L$. For arbitrary odd $N$, base 2 is a unit. On a semiprime the group match is $2^{jQ}\equiv 2^{N+1-A-iM}\pmod N$. Recover the factors through the integer discriminant and verify that both exceed one and multiply to $N$. Negative giant indices are necessary even on small inputs. For $N=7\cdot17$, $A=22$, $z=2$, $W=2$, $M=4$, $Q=3$, the unique solution is $j=2,i=-1$.

**Completeness in the window.** If the true $z$ lies in the window, reducing the actual pair $(p,q)$ gives both required wheel memberships. The unique integer representation places $j$ in the baby table and $i$ inside the stated giant interval. Since $N+1-(p+q)=(p-1)(q-1)=\varphi(N)$, Euler's theorem gives the required group equality. All matching baby indices are retained even if the order of 2 is small. The recovered discriminant at this candidate is $(p-q)^2$, so the exact check accepts. Conversely, an accepted sum $B=A+iM+jQ$ and square $D^2=B^2-4N$ of matching parity give the two integer factors $(B-D)/2$ and $(B+D)/2$. Testing both factors and their product excludes trivial or spurious matches. Consequently an in-window pair is found, and a factor returned on a distinct-prime semiprime has its true sum in that window. The Rust table uses linear probing and 32-bit tags. Equal group elements have the same hash and visit the same occupied cluster. Unrelated elements can share a tag and trigger extra discriminant checks; the exact square and product tests protect the output. The bound on entries and probes below excludes this extra work. [Search, tag matching and discriminant checks](split.rs) · [Differential oracle](split_oracle.py)

## Full-window cost

Write $\alpha=|U|/W$ and $\beta=|V|/Q$. There are exactly $\alpha M$ baby entries. Each full block of $Q$ consecutive giant indices contains exactly $|V|$ accepted indices. The envelope above has length at most $L/M+Q+1$, and an incomplete block adds at most $|V|$ probes. This gives the full-window upper bound

$$
\alpha M+\beta L/M+O(|V|+1)
$$

on baby entries plus giant probes. For positive densities the leading expression is minimized at $M=\sqrt{\beta L/\alpha}$, subject in practice to the divisibility and coprimality conditions. A one-sided sieve using the combined wheel $WQ$ has density $\alpha\beta$ by CRT and the **same** relaxed optimum $2\sqrt{L\alpha\beta}$ when its stride can be chosen near the minimizer. The split permits finer choices of stride and independent wheel setup. Comparing with a one-sided sieve using only $W$ measures the benefit of adding more residue information as well as changing the index layout.

The count omits group operations for table setup and sparse jumps, hash bucket traversal, early termination and exponent aliases. If $h=\operatorname{ord}_N(2)$, the baby keys have period $h/\gcd(h,Q)$ as functions of $j$. All equal keys must retain their indices unless injectivity has been established. Once exact interval bounds are checked, there are at most $\lceil L/h\rceil$ integer offsets giving a full group match, because they form one residue class modulo $h$. The existing one-wheel code already keeps all aliases. [Complete-service baseline](bsgs.md) · [Hash table and verification](bsgs.c)
