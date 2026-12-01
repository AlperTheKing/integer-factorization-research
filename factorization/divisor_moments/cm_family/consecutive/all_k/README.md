# What the outer triangle determines at arbitrary cutoff

Let $\omega^2+\omega+1=0$ and let $I$ be an Eisenstein annihilator ideal. Write $i\sim j$ if their residues modulo $I$ differ by one of the six units. The scalar period $h$ is the least positive integer in $I$. The outer triangle retains exactly the pairs $1\le j<i\le K$ with $i+j>K$.

**Recovery for short scalar periods.** If either of two ideals giving identical outer columns has $h\le K-11$, their complete profiles agree. If the common scalar period is supplied, the outer columns determine the complete profile for every $h\le K$. These results hold for arbitrary $K$. They leave open the case of two unknown long periods.

## Reading the period

Six consecutive true comparisons $j+d\sim j$, for a fixed $d$, imply $h\mid d$. The converse is immediate. Suppose $h\nmid d$. None of the six witnessing units equals 1. Two comparisons at indices separated by $1\le t\le5$ must use the same one of the five remaining units $u$. Thus $(1-u)t\in I$. For $u=-1$ this gives $h\mid2t$. For $u=\omega,\omega^2$, multiplying by $1-\bar u$ gives $h\mid3t$. For the other two units $1-u$ is itself a unit and $h\mid t$. Hence $h\le15$.

Normalize a generator up to units and conjugation as $A-B\omega$ with $A\ge B\ge0$. For $g=\gcd(A,B)$, $a=A/g,b=B/g$, its scalar period is $g(a^2+ab+b^2)$ by testing divisibility of integers using the conjugate generator. When $B=0$ only scalar sign congruences occur. For $A=B$, nonreal witnesses require both indices divisible by $A$, and then $\omega=1\bmod(1-\omega)$ gives a scalar sign congruence modulo $3A$. For these scalar-sign profiles a nonperiod shift can give equality only if $2j=-d\bmod h$. This cannot hold on consecutive indices unless $h\mid2$, and for $h=2$ it has no solutions at an odd shift.

The remaining generators with $h\le15$ are $(A,B)=(2,1),(3,1),(4,2)$. Their periods are 7, 13 and 14. Their maximum run lengths for a nonperiod shift are 5, 4 and 3, respectively. When $g\mid j$, allowed outputs modulo $h$ are $\pm j,\pm wj,\pm(1+w)j$ with $w=a/b\bmod(h/g)$, and otherwise only $\pm j$ apply. The short enumeration below reproduces the three maxima. A five-comparison run can give a false period.

For $1\le d\le K-11$, the visible pairs $(j+d,j)$ range over $\lceil(K-d)/2\rceil\ge6$ consecutive indices. Hence a full run identifies exactly the multiples of $h$ in this interval. If either period is in the interval the two periods must be equal. Similarly, for $K<S\le2K-11$, the pairs of sum $S$ include at least six consecutive values of $j$. Since $S-j\sim j$ is equivalent to $j-S\sim j$, a fully occupied such diagonal identifies $h\mid S$.

## Recovering all comparisons when the period is known

Identify indices up to scalar signs modulo $h$. Their absolute residues lie in $[0,h/2]$. If two distinct absolute residues are equivalent, the three signed classes of $v,\omega v,\omega^2v$ all have integer representatives modulo $I$. Two do by the comparison, and the third is the negative of their sum. Their sorted absolute residues $x\le y\le z$ satisfy $x+y=z$ or $x+y+z=h$, by taking signed sums of numbers in $[0,h/2]$. The zero absolute residue forms a singleton orbit. In the nonzero cases $x+z\le h-x$: in the first use $2x\le z$ and $2z\le h$, and in the second use $y\ge x$.

If $K\ge2h$, representatives in the last $h$ positions expose every comparison. Otherwise put $K=h+t$, $0\le t<h$. For $t\ge h/2$, all absolute residues $v$ have high representatives $h+v\le K$ and their pairwise sums exceed $K$. For $t<h/2$ and $x\le t$, the representative $h+x$ forms an outer pair with $h-v$ for each distinct $v$ in its orbit since $v\le h/2$. For $x>t$, choose $h-x$ and $h-v$: their sum is at least $2h-x-z\ge h+x>K$. Therefore every orbit is connected by true observed edges and the known period/sign identifications. No such path joins inequivalent residues. This proves unique recovery of the full profile.

## Each outer column is mandatory

For $1\le B<A\le K<A+B$ take $I=(A-B\omega)$. Its scalar period is at least $2(A+B)$, since $a\ge2,b\ge1$ give $a^2+ab+b^2\ge2a+2b$. Therefore no real-unit witness occurs. Any nonreal witness in the cutoff has quotient norm less than $3(A+B)^2/(A^2+AB+B^2)<4$. Only a unit or a norm-three quotient is possible. The unit triple $\{B,A,A+B\}$ supplies exactly $(A,B)$; the norm-three triple $\{A-B,A+2B,2A+B\}$ supplies none. The resulting singleton profile forces this column by comparison with the zero profile.

## Unique possible extra column

For $K\ge5$ the zero profile and the scalar ideal $(K)$ agree on the outer triangle. Their full profiles differ exactly on pairs of sum $K$. A second ambiguity is between the scalar ideal $(2K-3)$ and $I=(A-\omega)$ for $A=K-2$. The scalar case hits only $(K,K-3)$ and $(K-1,K-2)$. In the second case the scalar period $A^2+A+1$ exceeds $2K-1$. Every nonreal witness $i-uj$ has norm less than $3K^2$, so its quotient by $A-\omega$ has norm less than seven. The only possible nonzero quotient norms are 1, 3 and 4, each with a single unit-associate class. Norm one generates pairs from the triple $\{1,A,A+1\}$, norm three gives $\{A-1,A+2,2A+1\}$, and norm four gives $\{2,2A,2A+2\}$. These are the absolute values of the two coefficients and their difference, up to unit rotations. Intersecting the triples with $[1,K]$ leaves the two scalar hits and precisely two additional pairs $(K-2,1),(K-1,1)$. Only $(K-1,1)$ also has sum $K$. Thus any lossless outer triangle plus just one column **must** add $(K-1,1)$. Necessity does not establish sufficiency for the remaining long-period cases.

~~~python
for a, b, g in [(2, 1, 1), (3, 1, 1), (2, 1, 2)]:
    m = a*a + a*b + b*b
    h, w, longest = g*m, a*pow(b, -1, m) % m, 0
    for d in range(1, h):
        run = 0
        for j in range(2*h):
            units = [1, -1] if j % g else [1, -1, w, -w, 1+w, -1-w]
            hit = any((j+d-u*j) % h == 0 for u in units)
            run = run+1 if hit else 0
            longest = max(longest, run)
    print(h, longest)
~~~
