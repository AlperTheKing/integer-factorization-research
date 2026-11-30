# Frequency of bounded multipliers times a perfect power

Draw an integer uniformly from $L=2^{w-1}$ through $U=2^w-1$, inclusive. Let $E$ mean that it has **some** representation $n=s b^k$ with $1\le s\le B=2^{28}-1$ and $b,k\ge2$. This includes composite or repeated multipliers, arbitrary bases and exact powers with $s=1$. The following upper bounds use integer arithmetic throughout the count. Displayed probabilities are rounded upward.

| Width $w$ | $\Pr(E)$ at most | Probability of a representation with a prime $p\ge5$ dividing $k$, at most |
|---:|---:|---:|
| 192 | $2.51\times10^{-25}$ | $1.07\times10^{-40}$ |
| 196 | $6.26\times10^{-26}$ | $1.17\times10^{-41}$ |
| 200 | $1.57\times10^{-26}$ | $1.27\times10^{-42}$ |
| 204 | $3.91\times10^{-27}$ | $1.38\times10^{-43}$ |

**Counting argument.** If a prime $p$ divides $k$, put $z=b^{k/p}$. Then $n=s z^p$ with $z\ge2$. Conversely a representation for a prime degree is already allowed. Thus the union over all $k\ge2$ equals the union over the eligible prime degrees. For the last column use only $p\ge5$. Powers with degree 8 or 9, for example, qualify for that column only if some representation has an eligible prime degree.

Partition $1\le s\le\min(B,\lfloor U/4\rfloor)$ into disjoint integer blocks $[a,h]$. For each block and prime $p\le\lfloor\log_2(U/a)\rfloor$, any feasible $z$ must be in the inclusive interval with endpoints

$$
z_0=\max\!\left(2,1+\left\lfloor\sqrt[p]{\lfloor(L-1)/h\rfloor}\right\rfloor\right),\qquad
z_1=\left\lfloor\sqrt[p]{\lfloor U/a\rfloor}\right\rfloor .
$$

Indeed $s z^p\ge L$ implies $h z^p\ge L$, and $s z^p\le U$ implies $a z^p\le U$. There are at most $(h-a+1)\max(0,z_1-z_0+1)$ feasible pairs for this block and prime. Sum these bounds and divide by the population size $2^{w-1}$. Distinct pairs can represent the same integer and some counted pairs can fall outside the required interval. Both effects increase the bound. The calculation subdivides each dyadic interval into at most 32 blocks using step $\max(1,\lfloor 2^j/32\rfloor)$ on the interval beginning at $2^j$. At 192 bits the two resulting integer count bounds before division are 784847234919778236166781731526345 and 335408820343973154. Binary integer roots and integer upward rounding give the table. The independent small checks find representations by factoring each possible quotient and taking the gcd of its prime multiplicities. They reproduce the prime-degree union exactly for 80 combinations of width, multiplier bound and exponent restriction. [Count and exhaustive verification](density.py)

**Implication for capped work.** Let $T_0,T_1$ be nonnegative baseline and candidate request costs, including any randomness of either solver. For an explicit per-request accounting cap $C>0$, write $S_i=\min(T_i,C)$. Then

$$
\mathbb E\left[\mathbf 1_E\,(S_0-S_1)_+\right]\le C\Pr(E).
$$

This follows pointwise from $0\le(S_0-S_1)_+\le C$. If the only positive savings occur on $E$, the same upper bound holds for expected total positive capped savings. An uncapped time-weighted conclusion requires further information about the runtime on the rare event. Gcds expose small factors on many inputs outside $E$. Such splits and fallback scheduling contribute separately to any gain observed on uniformly sampled integers.
