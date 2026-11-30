# A coverage bound for ranking factor-sum residues

For every $2\le M\le 2^{104}$ and $N$ coprime to $M$, suppose $x$ is uniform among the units modulo $M$ and put $S=x+N/x\bmod M$. Even knowing the exact distribution of $S$, ranking the admissible sums by probability can reduce the mean number of probes by **at most 7.565×** against uniform ordering. Reaching 90% coverage takes at least one fifth as many whole classes as uniform ordering. The calculations charge equal cost per class and measure uniform ordering by expectation.

| Moduli | Maximum gain in mean probes, upper bound | 90% gain allowing a fraction of the last class, upper bound | 90% whole-class gain, upper bound |
|---|---:|---:|---:|
| All | 7.565× | 4.938× | 5× |
| Odd | 6.532× | 3.715× | 4× |

The result concerns the given residue model. Factor sums attached to primes in a finite interval may have a different distribution. Modulus construction, verification costs, other priors, and factorization timings are outside the bound.

Hittmeir studies the factor-sum sieve and counts admissible residues modulo prime powers in §7. McKee uses divisibility by prime squares in a Fermat-type factoring method. Embry’s non-peer-reviewed implementation report describes ordering CRT branches by residue multiplicity in §3.6. The calculation here quantifies the gain available to such ordering under the specified prior and modulus budget. [Hittmeir](https://arxiv.org/html/2205.10074) · [McKee](https://doi.org/10.1090/S0025-5718-99-01133-3) · [Embry, §3.6](https://github.com/andrewembrymath/ksieve/blob/main/whitepaper_v8.md#36-w-sort-crt-branch-ordering)

## From a second moment to coverage

For each admissible sum $s$ write $w_s$ for its number of preimages and $L$ for the number of admissible sums. Its probability under the unit model is $P(s)=w_s/\varphi(M)$ and under uniform ordering is $U(s)=1/L$. The second moment

$$
C=\mathbb E_P[(U/P)^2]
 =\frac{\varphi(M)}{L^2}\sum_s\frac{1}{w_s}
$$

multiplies over distinct prime-power components by the Chinese remainder theorem. We bound $C$ by an exact rational number $B$ below. For any omitted set $F$ with $P(F)=t\le 0.1$, Cauchy–Schwarz applied to $U/P-1$ and $1_F-t$ gives

$$
U(F)\le t+\sqrt{(C-1)t(1-t)}
      \le 0.1+0.3\sqrt{B-1}.
$$

Randomizing inclusion of the last class preserves this inequality by adding an independent uniform random variable. Consequently a 90% scan retains a fraction at least $0.9-0.3\sqrt{B-1}$ of the admissible classes. Uniform ordering takes $0.9L$ classes in the fractional model. Their ratio is at most $1/(1-\sqrt{(B-1)/9})$. If this is less than an integer $g$, a whole-class scan using $k$ classes satisfies $gk>0.9L$, so $gk\ge\lceil0.9L\rceil$.

## From the same moment to mean probes

Let $r(s)$ be the rank assigned to $s$ by any ordering of the $L$ classes. Then $(\mathbb E_U\sqrt r)^2=(\mathbb E_P[(U/P)\sqrt r])^2\le C\,\mathbb E_P r$. For $i\ge1$, squaring gives $(2i+1)\sqrt i\ge 2i\sqrt{i+1}$. Rearranging and summing telescopes:

$$
\sum_{i=1}^{L}\sqrt i
\ge \frac23\sum_{i=1}^{L}\left(i\sqrt{i+1}-(i-1)\sqrt i\right)
=\frac23L\sqrt{L+1}.
$$

Thus $\mathbb E_P r\ge 4(L+1)/(9C)$. A uniformly random ordering has expected rank $(L+1)/2$ for every target, so the ratio of its mean probes to those of any ordering is at most $9C/8$.

## Exact local multiplicities

Let $\ell^e\parallel M$ with $\ell$ odd. Counting preimages of $s$ is equivalent to counting solutions of $z^2=s^2-4N\pmod{\ell^e}$ via $z=2x-s$. The quadratic equation for $x$ has unit constant term, so every root is a unit. If $N$ is a nonsquare modulo $\ell$, each admissible sum has weight 2. The local moment then equals 1.

Suppose $N$ is a square modulo $\ell$. Two exceptional branches satisfy $s^2=4N\bmod\ell$. Off them, $(\ell-3)/2$ residues modulo $\ell$ have two preimages each, and all their $\ell^{e-1}$ lifts have weight 2. Within either exceptional branch the derivative $2s$ is a unit, so $s\mapsto s^2-4N$ bijects the lifts of that branch with the multiples of $\ell$ modulo $\ell^e$. A nonzero discriminant of valuation $2j$ gives roots exactly when its unit part is a square, in which case there are $2\ell^j$ roots.

| Source | Number of admissible sums | Weight |
|---|---:|---:|
| Ordinary unit discriminant | $\ell^{e-1}(\ell-3)/2$ | $2$ |
| Valuation $2j$ with $1\le j$ and $2j<e$ | $(\ell-1)\ell^{e-2j-1}$ | $2\ell^j$ |
| Zero discriminant modulo $\ell^e$ | $2$ | $\ell^{\lfloor e/2\rfloor}$ |

## Powers of two

For odd $x,N$ put $\lambda=v_2(x-N/x)=v_2(x^2-N)$, with infinity allowed, using 2-adic representatives. Another odd residue $y$ gives the same sum precisely when $(y-x)(y-N/x)=0\pmod{2^e}$. If $2\lambda<e$, the two distances to $x,N/x$ cannot both have valuation greater than $\lambda$. One must have valuation at least $e-\lambda$ and the other exactly $\lambda$. These are two disjoint residue classes modulo $2^{e-\lambda}$, giving weight $2^{\lambda+1}$. If $2\lambda\ge e$, the roots form the single class of $x$ modulo $2^{\lceil e/2\rceil}$, giving weight $2^{\lfloor e/2\rfloor}$.

For $N\equiv3,7\pmod8$ every odd $x$ gives $\lambda=1$, and for $N\equiv5\pmod8$ every odd $x$ gives $\lambda=2$. The weights are constant in each case. For $N\equiv1\pmod8$ and uniform odd $x$, $\Pr(\lambda\ge j)=\min(1,2^{3-j})$ for $j\ge1$. Indeed every odd square is 1 modulo 8. For $j\ge3$, an odd square modulo $2^j$ has four roots: the kernel of squaring consists of $\pm1$ and $\pm1+2^{j-1}$ because $(x-1)(x+1)$ has one factor of valuation exactly one. Its image has $2^{j-3}$ elements and is therefore precisely the set congruent to 1 modulo 8. For each possible fiber weight $w$, multiplying its probability among $x$ by $2^{e-1}/w$ gives the number of sums with that weight. The checker includes every exponent from 1 through 104.

## Finite bound for all moduli

For $\ell\ge67$ and $e\ge2$ all positive weights are at least 2, so $C_{\ell^e}\le\varphi(\ell^e)/(2L)\le(\ell-1)/(\ell-3)$ using the first row. For $e=1$ the local value in the square case is $(\ell-1)(\ell+5)/(\ell+1)^2$, also at most $(\ell-1)/(\ell-3)$. Thus every distinct prime $\ell\ge67$ contributes at most $33/32$ and costs at least six bits.

For each smaller prime, charge $b(\ell,e)=\lfloor8\log_2(\ell^e)\rfloor$ in eighths of a bit, and compute the local moment from its multiplicities. Skipping a prime costs zero and contributes 1. Rounding down enlarges the feasible assignments. Total cost, including a charge of 48 for every prime at least 67, is at most 832 for every $M$ in scope. Starting with $V_0(b)=1$ at every budget, process the primes less than 67 in order. At budget $b$, take the largest of the previous bound at $b$ and its values at $b-b(\ell,e)$ times $C_{\ell^e}$ over feasible $e$. Components of constant weight contribute 1, and every local second moment is at least 1. Finally maximize $V(832-48k)(33/32)^k$ over $0\le k\le17$. Exact rational arithmetic gives

$$
B_{\rm all}=\frac{13799953841804879036684121}{2052453432307254469301872}
  <6.723638<\frac{169}{25},
\qquad
B_{\rm odd}=\frac{2243338291892604400502437}{386374235557717780602880}
  <5.806129<\frac{97}{16}.
$$

The checker compares the predicted multiplicities with direct enumeration for every unit $N$ at every prime power at most 150. It also checks $N=1,3,5,7$ at $2^8$ through $2^{12}$, for 2,737 direct comparisons altogether. From the project root run `python3 -B factorization/hyper104/ranking_model.py`. [Exact verifier](ranking_model.py)
