# What a jump to a distant reduced form could find

On the fresh 132-input panel, 1,024 uniform draws from the entire principal continued-fraction cycle can improve mean complete time by **at most 1.165×** under the free-stage model below. For draws weighted by the logarithm of each complete quotient, the corresponding upper limit is **3.689×**. These bounds address two particular sampling distributions. A strategy that can direct its jumps towards a favorable state has a different hit distribution. [Per-input counts](cycle-counts.tsv) · [Verified lower bounds on cycle lengths](convergent.md)

## Counting candidate states across an entire cycle

Use $D=4N$, $a_0=\lfloor\sqrt D\rfloor$, $S=p+q$ and $\delta=q-p$. Each reduced complete quotient $\alpha=(\sqrt D+P)/Q$ on the principal cycle is greater than 1 and its conjugate is strictly between $-1$ and 0. Hence $0<\sqrt D-P<Q$ and $Q<\sqrt D+P$. The integers in the first interval form a complete system of residues for $P\bmod Q$, from $a_0-Q+1$ through $a_0$. The actual principal sequence has $P\ge0$. The first periodic state follows the integer part. Distinct states in a minimal period have distinct $(P,Q)$, since these determine the complete quotient and its successor. For $D=4N$ the period is even as the odd-period terminal convergent would have norm $-1$, impossible modulo four.

A hit requires $P\equiv\pm S\bmod Q$. Since $Q\mid D-P^2$, this implies $Q\mid \delta^2$. There are at most two possible $P$ for each positive divisor $Q$ of $\delta^2$. Thus the entire cycle has at most $2\tau(\delta^2)$ hit states, independent of how many columns a single state can supply. We refine the count by imposing the second reducedness inequality and requiring at least one of $A=Q,-Q$ to pass the local irreducibility and representation filters for $C=\delta^2/A$. Every mixed hit survives. Some surviving states can belong to another cycle. All factor labels are used only in this count. [Residue and norm criterion](convergent.md) · [Local filters](projective.md)

Across the 132 inputs there were 100,072 reduced candidate states before the local filters and 17,510 after them. The per-input upper bounds ranged from zero to 1,192 with median 34. A separate enumeration agreed on all totals. Complete walks on 363 smaller semiprimes checked that all 562 actual hit states were included. [Counter and complete-period checks](cycle_bound.py)

On input 40 of seed 107041 the exclusion is global and particularly simple. Here $N=341881670547776896760123$ and $q-p=2r$ with $r=363365810749$ prime, $r\equiv1\bmod4$. The odd diagonal of a primitive target must divide $r^2$ up to sign and lie in the class 1 modulo 4. Only $1,r,r^2$ qualify. Irreducibility leaves $r$, and $r$ is a quadratic nonresidue at the smaller input prime. Thus this canonical pencil has no mixed unimodular pair at any coefficient height on that input.

## Uniform and logarithmically weighted draws

For input $i$ let $U_i$ be its count after filtering. The length of its minimal period is at least $L=1{,}048{,}577$ since its terminal state did not occur in the first $L-1$ steps. A uniform index draw hits with probability at most $U_i/L$.

In the second distribution, draw a point on a circle whose successive cell lengths are $\log_2\alpha_j$ and examine the state of its enclosing cell. Because $\alpha_j\alpha_{j+1}=a_j\alpha_{j+1}+1>2$, the circumference exceeds half the number of states. Each candidate cell has length below $b_j=\operatorname{bitlength}(\lfloor(a_0+P_j)/Q_j\rfloor)$, since $\alpha_j$ is irrational. Therefore the single-draw hit probability is bounded by $2\sum_{j\ \mathrm{candidate}} b_j/L$. Defining the tested state and its associated interval is essential to this second result.

Let $v_i$ be the applicable numerator in either single-draw bound and let $T_i$ be the median complete classical MPQS time for that input. Even with arbitrarily correlated draws having the stated marginals, $k$ of them can hit with probability at most $\min(1,kv_i/L)$. Give the draws and all successful factorizations zero cost. On each miss charge exactly $T_i$ for the unchanged fallback. The speedup ceiling is $\sum_i T_i/\sum_i T_i\max(0,1-kv_i/L)$. The threshold calculation uses integer arithmetic and twice the median time in nanoseconds. The rounded ceilings below are rounded upwards. [Matched six-pass reference data](../reference104/replication-cases.tsv)

| Free draws per input | Uniform index | Logarithmic cell |
|---:|---:|---:|
| 1 | 1.00015× | 1.00532× |
| 16 | 1.00227× | 1.09248× |
| 256 | 1.03754× | 2.03737× |
| 1,024 | 1.16412× | 3.68858× |
| First count at which the bound permits 10× | 150,055 | 6,641 |

The thresholds are necessary counts for these upper bounds to allow 10×. They give no guarantee that any of those draws actually hits. The quantities concern balanced 72–104-bit inputs, these two sampling distributions, this split criterion, and the measured fallback. Computing many deliberate jumps, reusing partial work after a miss, or having a criterion for choosing a nonuniformly favorable distant state requires its own analysis.

Run from this directory.

~~~sh
python3 -B cycle_bound.py --small
python3 -B cycle_bound.py | diff cycle-counts.tsv -
python3 -B cycle_bound.py --summary
~~~
