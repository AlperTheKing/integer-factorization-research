# Cost of differencing adjacent hyperbola counts

Write $S(N)=\sum_{ab\le N}a$ over positive integers. In $S(N)-S(N-1)$ every interior term cancels exactly. The remaining ordered boundary points give $\sigma_1(N)$, including after reduction modulo any chosen integer. Sladkey's successive-approximation algorithm addresses the unweighted summatory count. For the boundary alone, Hiary's continued-fraction construction already tests a short interval of possible divisors at once. The following argument quantifies the limit of covering a balanced interval using individual integer-line tests of this type. [Sladkey](https://arxiv.org/abs/1206.3369) · [Hiary, §2](https://arxiv.org/pdf/1408.2608)

## A short interval whose weighted boundary sum is cheap

Let $x=X+h$, with $X$ positive and $0\le h\le H$ for an integer $H\ge1$. By Dirichlet approximation choose integers $1\le b\le H$ and $a$ with $|a-bN/X^2|\le1/H$. Then
$$
a x+bN/x-(aX+bN/X)
=(a-bN/X^2)h+\frac{bNh^2}{X^2(X+h)}.
$$
If $NH^3/X^3\le1$, every point in the interval has trace within two units of its initial value. At a divisor the trace is an integer $c$. For each such integer the equation $a x^2-cx+bN=0$ lists at most two possible positions, or one by the linear equation when $a=0$. Keeping integer roots that divide $N$ and fall in the interval yields the exact weighted contribution of the interval. The continued fraction, bounded number of quadratics and root checks cost a polynomial number of operations in the bit length of $N$ on a balanced interval. At $X\asymp\sqrt N$ one can take $H\asymp N^{1/6}$, giving $O(N^{1/3})$ blocks to cover a fixed balanced band. A favorable slope with a small denominator permits larger individual blocks.

## Lower bound for adaptive covers by one trace per interval

Fix $0<d<D$. Cover every integer $x\in[d\sqrt N,D\sqrt N]$ by consecutive-integer intervals inside the band. For each interval choose its own nonzero integer pair $(a,b)$ and form the enclosing range of the real values $f(x)=ax+bN/x$ at **all integer positions** in that interval. If the cost counts one setup plus every integer in that range, the total cost is $\Omega_{d,D}(N^{1/3})$ for every sufficiently large $N$. Overlap, adaptively chosen endpoints and any input-dependent choice of coefficients are allowed.

First consider intervals of trace range at most one. Put $H=\lceil A N^{1/6}\rceil$ with $A$ a large fixed constant. A long interval containing at least $2H+1$ integers contains, for each of its positions $x$, a consecutive window $[z,z+2H]$ also containing $x$. Reversing the pair's sign permits $b\ge0$. If $b=0$, then $|a|\ge1$ and a long interval is impossible. For the remaining cases,
$$
f(z)+f(z+2H)-2f(z+H)
=\frac{2bNH^2}{z(z+H)(z+2H)}\le2 .
$$
Hence $b\ll_{d,D}\sqrt N/H^2$. The secant across the window gives $|a-bN/(z(z+2H))|\le1/(2H)$. Moving the slope to the point $x$ changes its value by $O_{d,D}(bH/\sqrt N)=O_{d,D}(1/H)$. Thus each integer in any long interval must satisfy
$$
  \|bN/x^2\|\ll_{d,D}1/H\qquad
  \text{for some }1\le b\le B,\quad B\ll_{d,D}\sqrt N/H^2 .
$$
Here $\|z\|$ denotes distance to the nearest integer. The slope $\lambda=N/x^2$ ranges over a fixed bounded interval. At fixed $b$ its admissible slopes lie in $O_{d,D}(b)$ intervals of total length $O_{d,D}(1/H)$. Since $|dx/d\lambda|\ll_{d,D}\sqrt N$, each $b$ covers at most $O_{d,D}(\sqrt N/H+b)$ **integer** positions. The $b$ term accounts for rounding all interval ends. Summing over $b$ bounds the entire union of long intervals by
$$
O_{d,D}\bigl(N/H^3+N/H^4\bigr).
$$
Choose $A$ large enough that less than half the band is covered for all sufficiently large $N$. Every remaining interval then covers at most $2H$ positions. At least a constant times $\sqrt N/H$ unit-range intervals are necessary.

Finally, the sampled sequence $f(x)$ has at most two monotone pieces. Partition each piece where $\lfloor f(x)\rfloor$ changes; each resulting consecutive interval has range at most one. If the original range has length $R$, at most $2(\lfloor R\rfloor+2)$ pieces are needed. The setup plus all enclosed integer traces costs at least $\max(1,R)$, so the subdivision changes the cost by at most an absolute constant factor. This proves the bound.

Only a complete divisor-blind cover with individual enclosed-trace enumeration is charged. A method which rules out most positions independently, batches many traces at less than one operation per trace, or computes a modular total without listing the nonzero terms is outside this bound. Early termination after encountering a divisor on selected inputs is also outside the full-cover claim. For ordinary balanced semiprimes, a general improvement via adjacent counting thus needs an additional operation beyond adaptive rational tangent blocks.

For concrete constants on the smaller-factor band $[\sqrt N/2,\sqrt N]$, write $T=\sqrt N$. Here $b\le T/H^2$ and $|a-bN/x^2|\le33/H$. Indeed, $|d(N/x^2)/dx|\le16/T$ and the window has diameter $2H$. For $H\ge66$, each $b$ admits at most $5b$ numerators on $1\le\lambda\le4$, and covers at most $330/H$ in slope length. Since $|dx/d\lambda|\le T/2$, the union over all $b$ has at most
$$
165T^2/H^3+\tfrac52(T^2/H^4+T/H^2)
$$
integer positions. Choosing $H=\lceil10T^{1/3}\rceil$ makes this less than $T/4$ for sufficiently large $N$. This explicit inequality also verifies that the rounding errors in integer positions are of lower order.

## Adding the usual known trace residue

The preceding bound extends to a search which enumerates the usual single trace class modulo $m^2$ for each possible divisor class modulo $m$. Assume $\gcd(N,m)=1$, fix a unit $\sigma\bmod m$, and consider the progression $x\equiv\sigma\bmod m$ in $[T/2,T]$. For $f(x)=ax+bN/x$ take nonzero pairs satisfying $a\sigma^2\equiv bN\bmod m$. At a divisor $x$ this makes $f(x)$ an integer in one known class modulo $m^2$ by expansion around $\sigma$. The charge per interval is one setup plus every integer in this one class inside the enclosing range. Each class and interval may select its own pair. [Original lattice congruence](https://arxiv.org/abs/2105.11105)

Partition at multiples of $m^2$ on each monotone branch. It suffices to consider enclosures of range $\le m^2$, at constant cost per piece relative to the original charge. In a long interval choose successive progression positions $z,z+mh,z+2mh$ whose span contains the specified point $x$. For $b\ge1$ the same secant and curvature bounds now give
$$ b\le T/h^2,\qquad |a-bN/x^2|\le 33m/h. $$
For fixed $b$ the numerator $a$ is fixed modulo $m$. If $h\ge66$, at most $3b/m+2$ such numerators occur because $b\le b\lambda\le4b$. Each covers an interval of slope length at most $66m/(bh)$, hence at most $33T/(bh)+1$ progression samples. Summing the product of the last two bounds for $1\le b\le T/h^2$ gives
$$
O\left(\frac{T^2}{mh^3}+\frac{T\log(2T)}{h}
       +\frac{T^2}{mh^4}+\frac{T}{h^2}\right)
$$
samples reachable by **any** long block of this kind in a fixed unit progression. If $b=0$ the lattice condition forces $m\mid a$; a block of range $m^2$ then contains at most two progression positions. Choose $h=\lceil A T^{1/3}\rceil$ for a sufficiently large fixed $A$. When $m=o(T^{1/3}/\log(2T))$, the union of long blocks covers less than half of the $T/(2m)+O(1)$ positions in each progression. Covering every unit class separately therefore costs
$$
\Omega\left(N^{1/3}\frac{\varphi(m)}m\right).
$$

The estimate applies before any further exclusion of divisor positions, and it charges the enclosure for each interval and residue separately. For example, the Harvey–Hittmeir baby-step/giant-step algorithm shares baby-step computations between many giant steps; this proof does not charge or bound that operation. A representation using a shorter known interval, genuinely independent residue information, or a global modular sum likewise has its own cost.

The standalone [Rust check](hyperbola_check.rs) compares short-interval candidate enumeration with exact division at every position of its test bands. It separately enumerates every unit-range witness in a set of small progressions using necessary endpoint bounds and verifies the slope bound against each actual witness. [Recorded output](hyperbola_check.txt)
