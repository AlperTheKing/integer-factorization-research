# Recovering a bounded multiplier from power residues

Suppose a positive integer has a representation $n=s b^k$ with $b>1$ and $1<s\le S$. Neither $s$ nor $k$ is supplied. The search proposes proper divisors. A successful proposal is checked by exact division before the full factorization and A4 validation. The identity also holds when $s$ and $b$ share factors. A verified proposal may be a different divisor from the multiplier used to construct $n$.

## When a single residue determines the multiplier

Let $\lambda(m)$ denote the exponent of the group of units modulo $m$. If $\gcd(b,m)=1$ and $\lambda(m)\mid kt$, then $n^t\equiv s^t\pmod m$. When $s^t<m$, the least nonnegative residue is the integer $s^t$. Its exact positive $t$-th root recovers $s$. This implication even permits $\gcd(s,m)>1$. Outside the stated size bound a modular wrap can hide $s$. Exact divisibility of every proposed value remains a sound check for a proper divisor.

The largest positive modulus in the divisibility ordering with $\lambda(m)\mid L$ is

$$
M(L)=
\begin{cases}
2,&L\text{ odd},\\
2^{v_2(L)+2}\displaystyle\prod_{\substack{p\ \mathrm{odd\ prime}\\p-1\mid L}}
p^{1+v_p(L)},&L\text{ even}.
\end{cases}
$$

For odd $p$, the unit group modulo $p^a$ is cyclic of order $(p-1)p^{a-1}$. For $a\ge3$ the unit group modulo $2^a$ has cyclic components of orders 2 and $2^{a-2}$. Taking all the largest permitted prime powers proves the formula by the Chinese remainder theorem. Choosing a word-sized divisor of $M(L)$ preserves the congruence with a possibly smaller recovery range. Taking $t=2$ makes every $2k$ even, but raises the value to recover to $s^2$. For instance $M(7)=2$ and $M(14)=24$. [Carmichael, *Note on a New Number Theory Function* (1910)](https://doi.org/10.1090/S0002-9904-1910-01892-9) · [Scalar one-word search](residue.rs)

## Enumerating the small power image

For a trial degree $d\mid k$ define $H_d(m)=\{x^d\bmod m:\gcd(x,m)=1\}$. If $n$ is a unit, then $s$ is a unit and $s\bmod m$ belongs to $(n\bmod m)H_d(m)$, since $b^{k}$ is in the subgroup and its inverse is again in the subgroup. Conversely this coset comprises all unit residues $s$ for which the local equation is soluble. This criterion applies to any modulus, including those where the $d$-th powers take many values. If $\lambda(m)\mid 2d$ then the image consists of involutions and the identity. Composite moduli may have more than the two global residues $+1,-1$, so testing just those signs would lose solutions.

The Chinese remainder theorem assembles the whole image from its images at each prime power. For odd prime powers the image size is $\varphi(p^a)/\gcd(d,\varphi(p^a))$. For $2^a$ with $a\ge3$ multiply $2/\gcd(2,d)$ and $2^{a-2}/\gcd(2^{a-2},d)$. Each coset residue generates at most $\lceil S/m\rceil$ positive candidates within the bound. A second prime $q$ supplies a cheap exact filter: let $g=\gcd(d,q-1)$. For nonzero residues the map $x\mapsto x^{(q-1)/g}\bmod q$ has kernel $H_d(q)$. A candidate survives only if its image equals that of $n$. If a modulus or a filter shares a prime factor with $n$, the known prime divisor can be proposed immediately. The predicate is always a direct test on the input; a failed search gives no primality information. [Scalar search and fixed local factors](residue_image.rs)

The frozen search considers 42 wheels selected arithmetically from degrees 2 through 96. Each wheel contains at most 192 group elements and generates at most 400 in-range proposals before its three or fewer filters. A complete walk has at most 6,032 such proposals in addition to local shared-prime checks. The limit is $2^{20}-1$ where the work budget permits, otherwise $2^{17}-1$. A wheel for $d$ covers any $k$ divisible by $d$ over its entire selected range. The selection algorithm keeps the largest modulus found for each image cardinality as it considers successive primes. This is a bounded design heuristic. Finite group arithmetic certifies the coverage of its selected table; the table's optimality is open. Combined logical table storage for both scalar-residue passes and the image method is 211,934 bytes in the measured build. [Table construction and historical checks](residue_oracle.py) · [Source hash and memory accounting](residue_build.json)

For $d=7$ the chosen wheel uses $m=2\cdot49\cdot29\cdot43=122{,}206$. Its image has $1\cdot6\cdot4\cdot6=144$ elements, giving at most 288 candidates up to 131,071. The extra filters use 71, 113 and 127. For $d=53$ the modulus $2\cdot107\cdot743=159{,}002$ has image size 28, giving at most 196 candidates up to 1,048,575. These class counts are unconditional; no assumption about independent uniform residues is needed.

## Frequency of the guaranteed input shape

For any fixed $d\ge2$, the smallest possible multiplier is $s_d(n)=\prod_{p\mid n}p^{v_p(n)\bmod d}$. All representations $n=s b^d$ have $s_d(n)\mid s$ and $s/s_d(n)$ a $d$-th power. This identifies precisely which inputs have a multiplier in the promised range. The runtime search only sees the integer.

The promised shape becomes rare among uniform large integers. Write $X=2^w$ and $1\le S<X$. Counting all choices of $s\le S$ and $b\ge2$ bounds the number of exponent-$d$ representations below $X$ by $X^{1/d}\sum_{s\le S}s^{-1/d}\le \frac{d}{d-1}X^{1/d}S^{1-1/d}$. The last inequality follows by integrating the decreasing function $t^{-1/d}$ from zero to $S$. There are $X/2$ integers of width $w$. Separating $d=2$ from all $3\le d\le w$ and overcounting repeated representations gives a probability at most $4(S/X)^{1/2}+3w(S/X)^{2/3}$. At 192 bits with $S<2^{20}$ the upper bound is below $5.2\times10^{-26}$. Verified hits on unstructured inputs can still come from ordinary small prime divisors of the auxiliary moduli or from incidental divisibility of a candidate.

## Structural coverage on the four earlier panels

The four power-study panels each contained twelve measured products of the shape $s(sb)^k$ with 17-bit $s$. The following counts use the known labels solely to evaluate coverage after the fact. The single-residue column counts the sufficient conditions $s<M(k)$ or $s^2<M(2k)$ at the generating degree. The image column counts the existence of a selected degree dividing $k$ whose bound includes $s$. More hits are possible through incidental factors or other exponent representations. These are mathematical coverage counts and the inputs helped motivate the design. The separate prospective panels measure time and actual hits.

| $k$ | Inputs | Single-residue guarantee | Bounded-image guarantee |
|---:|---:|---:|---:|
| 7 | 16 | 0 | 16 |
| 26 | 6 | 0 | 6 |
| 27 | 10 | 0 | 10 |
| 52 | 6 | 0 | 6 |
| 53 | 8 | 0 | 8 |
| 54 | 2 | 2 | 2 |
| Total | 48 | 2 | 48 |

## Relationship to published work

Carmichael's formula supplies the universal-exponent identity. Bach and Sorenson use small-prime power residues to reject candidate exponents in perfect-power testing. The filter above compares the coset of a bounded, variable multiplier with the coset of the input. CRT-based enumeration and auxiliary residue sieves also occur in other Diophantine searches. There are established deterministic algorithms for finding all $r$-power divisors at a specified $r$, which solve a broader problem. The contribution tested here is the fixed bounded search, its exact finite coverage and its performance in the full factoring pipeline. The comparison supports no priority claim for the group identities or for recovering bounded multipliers in general. [Bach and Sorenson (1993)](https://doi.org/10.1007/BF01228507) · [Booker and Sutherland, *On a Question of Mordell* (2021)](https://doi.org/10.1073/pnas.2022377118) · [*A deterministic algorithm for finding r-power divisors* (2022)](https://doi.org/10.1007/s40993-022-00387-w)
