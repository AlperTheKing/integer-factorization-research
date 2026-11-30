# Searching unimodular pairs from the modulus alone

For an odd semiprime $N=pq$ with $1<p<q\le4p$, one column of every factor-producing unimodular pair in the canonical quadratic pencil is a convergent of $2\sqrt N$. For each such column the possible sums $p+q$ occupy at most two explicit arithmetic progressions. We searched all these progressions up to denominator $2^{32}$ on 24 public semiprimes, with no bound on the companion column. None of the 2,925 tested sums yielded a factor. A second exact search used a bound on the product of the two denominators.

## A complete search for bounded smaller-norm denominator

Use the principal coordinates in which the discriminant is $D(x,y)=x^2-4Ny^2$. Put $M=4N$, $\alpha=\sqrt M$, and write $A=D(x,y)$, $C=D(u,z)$ and $P=xu-Myz$. When $|xz-uy|=1$ we have $P^2-AC=M$. A mixed pair has $|P|=S=p+q$ and $AC=(q-p)^2$. These formulas follow by normalizing the two integer factors $(P\pm\sqrt{AC})/2$ of $N$. [Principal coordinates and the equal-field condition](projective.md)

Choose the column with smaller absolute norm, breaking a tie either way. Then $0<|A|\le q-p\le3\sqrt N/2$. Its denominator is nonzero since a primitive zero-denominator column has square norm 1. By changing signs of columns and reflecting both numerators, arrange $x\ge0$, $y\ge1$. Since $x^2/y^2\ge 4N-3\sqrt N/2>N$ for $N\ge15$,
$$
\left|\alpha-\frac{x}{y}\right|
=\frac{|A|}{y^2(\alpha+x/y)}
<\frac{1}{2y^2}.
$$
The determinant condition makes $x/y$ reduced. Legendre's criterion implies that it occurs among the ordinary convergents of $\sqrt{4N}$. Consecutive convergents straddle this irrational, making their two norms have opposite signs. A useful companion must therefore be sought among the other unimodular neighbors. [Legendre's criterion and proof, Proposition 1.6](https://www.imo.universite-paris-saclay.fr/~arnaud.durand/files/topics_mnt.pdf)

For a convergent $v=(x,y)$ take $w_0=(x',y')$ from the preceding convergent, using $(1,0)$ for the initial one. Every integer companion with determinant of absolute value one is $w=\pm w_0+t v$. Therefore the possible positive sums $S$ satisfy
$$
 S\equiv\pm (xx'-Myy')\pmod{|A|},\quad
 \sqrt{M+A^2}\le S\le5\sqrt N/2,\quad S\equiv N+1\pmod4.
$$
The lower bound enforces $|A|\le q-p$. The upper bound follows from $q/p\le4$. For each progression value, test $S^2-M$ by integer square root. A square gives the factor $(S-\sqrt{S^2-M})/2$. Conversely, each such sum in its progression produces an integral companion, and $AC=S^2-M$. Discarding positive square $A$ excludes reducible quadratics on both sides. Thus the finite search covers all mixed irreducible pairs whose smaller-absolute-norm column has denominator at most the declared bound. The two signs and different convergents may visit the same sum.

The Rust kernel uses the ordinary quadratic-surd recurrence. Starting with $P_0=0$, $Q_0=1$, $a_0=\lfloor\sqrt M\rfloor$, compute $P_{i+1}=a_iQ_i-P_i$, $Q_{i+1}=(M-P_{i+1}^2)/Q_i$ and $a_{i+1}=\lfloor(a_0+P_{i+1})/Q_{i+1}\rfloor$. The current norm is $(-1)^{i+1}Q_{i+1}$ and the cross term with its preceding column is $(-1)^iP_{i+1}$. These identities hold for the first column $(a_0,1)$. The convergent recurrence and $P^2-AC=M$ propagate both to the next column. The program tracks the denominator to test the bound without constructing the potentially large numerator or any companion.

There are $O(1+\log D)$ convergents through a denominator bound $D$ because the denominators grow at least as fast as the Fibonacci sequence after the initial terms. Per eligible column with norm $A$, there are at most $2(1+(5\sqrt N/2-\sqrt{4N+A^2})/|A|)$ progression visits. This bound can be large for small $|A|$. Solving the terminal equation uses the usual Fermat square test. Lehman's multiplier search also tests a difference of squares, with a varying multiplier. The result here establishes coverage within the specified projective family and bounds the work of its particular sum selection. [Lehman, *Factoring large integers*](https://doi.org/10.1090/S0025-5718-1974-0340163-2)

## One candidate per denominator product

A second enumeration covers the case $k=yz\le K$ for positive denominators, without expanding a tree of rational slopes. Both denominators can be chosen positive by column signs. Interchange columns and, if necessary, reflect their numerators so that $xz-uy=1$ and $T=xz+uy>0$. These operations preserve $P$ or its absolute value. The sum cannot vanish because the two integers $xz,uy$ differ by one. Then $T$ is odd and
$$
T^2=16Nk^2+4kP+1.
$$
In a mixed pair, $|P|=S$ lies strictly above $\alpha$ and at most $5\alpha/4$. For $P>0$, comparing squares places $T$ strictly between $2\alpha k+1$ and $2\alpha k+2$. For $P<0$ it lies strictly between $2\alpha k-2$ and $2\alpha k-1$, since $3\alpha k>3$ under our assumptions. If $b=\lfloor4k\sqrt N\rfloor$, the candidates are $b+2$ and $b-1$. Exactly one is odd.

Require $T^2\equiv1\pmod{4k}$ and calculate $P=(T^2-1)/(4k)-4Nk$. After checking the positive sum interval and parity, test $P^2-4N$ for a square. To reconstruct the pair put $w=(T-1)/2$. Because $k\mid w(w+1)$ and consecutive integers are coprime, take
$$
y=\gcd(w,k),\qquad z=k/y,\qquad u=w/y,\qquad x=(w+1)/z .
$$
These integers satisfy $xz-uy=1$ and yield exactly the prescribed $P$. The determinant forces $\gcd(y,z)=1$, so every prime power in the original denominator product has this unique assignment. Check irreducibility of the resulting column. This proves completeness through $K$ denominator products with at most $K$ trial values of $T$. The implementation computes the square root offset by binary search on $[0,2k)$ to stay within signed 128-bit arithmetic.

## Results and controls

Both searches read only the decimal modulus. The selected cases are the 12 primary and 12 replication inputs of the existing panel. A separate check against published factors confirmed $p<q\le4p$ for every input.

| Criterion | Inputs | Convergents or products visited | Further checks | Factors |
|---|---:|---:|---|---:|
| Smaller-norm denominator at most $2^{32}$ | 24 | 475 convergents | 253 eligible columns, 506 progressions, 11,714 progression visits, 2,925 square tests | 0 |
| Denominator product at most 2,048 | 24 | 49,152 products | 428 integral cross terms, 19 square tests | 0 |

A separate arbitrary-precision implementation reconstructed the convergent numerators, computed norms and cross terms directly, and used $\lfloor\sqrt{16Nk^2}\rfloor$ in the product scan. It reproduced each count on each public modulus. Under the two chosen bounds the product search covers a subset of the convergent search. Neither experiment measures elapsed factoring time. [Per-input convergent counts](projective_search_counts.tsv) · [Per-input product counts](projective_search_products.tsv)

The positive control $451=11\cdot41$ first splits at denominator 19. The smaller-norm column is $(807,19)$ with norm 5. The previous column is $(722,17)$, with cross term $-38$. Adding 18 times the smaller-norm column gives companion $(15248,359)$ with norm 180 and cross term 52. Indeed $52^2-4\cdot451=30^2$. For each search the code additionally checks 764 small semiprime/bound combinations by reconstructing both columns directly with their determinant and supplied sum.

Run from this directory. The builds use a single scalar Rust thread with checked integer arithmetic and no external crates. [Rust source](projective_search.rs)

~~~sh
rustc --edition=2024 -O -C overflow-checks=yes -C target-cpu=generic \
  -C no-vectorize-loops -C no-vectorize-slp projective_search.rs -o /tmp/projective-search
/tmp/projective-search --self-check
awk -F '\t' 'FNR>1 {print $5}' oracle-1-summary.tsv replication.tsv > /tmp/projective-moduli
/tmp/projective-search < /tmp/projective-moduli | diff projective_search_counts.tsv -
/tmp/projective-search --products < /tmp/projective-moduli | diff projective_search_products.tsv -
~~~
