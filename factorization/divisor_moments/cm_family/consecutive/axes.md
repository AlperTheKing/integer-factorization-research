# Separation from every scalar sign profile

At every cutoff $K\ge3$, if either of two Eisenstein ideals has a scalar
sign profile, equality of their outer comparisons and $(K-1,1)$ implies
equality of their full profiles. The verification for $3\le K\le64$ is
the exhaustive catalog in the [main note](README.md). The argument below
covers every $K\ge65$. A possible failure of sufficiency at higher cutoffs
must therefore involve **two genuinely nonaxial ideals of long scalar
period**. The proofs of short-period recovery and the six-hit criterion
are in the [general note](all_k/README.md).

## Comparing two sign profiles

For a sign profile of period $S$, the entry $(i,j)$ means $S\mid i-j$
or $S\mid i+j$. The augmented mask gives the complete last two rows.
For $1\le d\le K-2$ the entries $(K,K-d)$ and $(K-1,K-1-d)$ are both
set exactly when $S\mid d$. Otherwise both sums must be multiples of $S$
despite differing by 2. For $S\mid2$ the sum and difference have the
same residue modulo $S$, giving the same criterion. The least such $d$
identifies any $S\le K-2$. At $S=K-1$ the two outer hits $(K,1),(K,K-2)$
have distinct sums for $K\ge4$. At $S=K$ only the extra column is set.
For $K<S<2K$ precisely the antidiagonal $i+j=S$ occurs. Larger periods
are empty. The full mask is present at $K=3$.

## A visible rotation

Write the nonaxial generator as $A-B\omega$ with $A>B>0$, let
$g=\gcd(A,B)$, $a=A/g$, $b=B/g$, and $n=a^2+ab+b^2$. Its scalar period
is $h=gn$. The first matching row is $A$. A profile with $A>K$ is empty.
For $A\le K<A+B$ its only hit is the outer pair $(A,B)$.

For $K\ge A+B$ write $K=m(A+B)+r$, $0\le r<A+B$. If $m\ge2$, then
$(m(A+B),mA)$ is outer because $mA\ge A+B>r$. At $m=1$ it is still
outer if $r<A$. If $m=1$ and $r\ge A$, then $(2A,2B)$ is outer.
Each is a hit since $A,B,A+B$ belong to one orbit, and scaling
preserves equality. In particular every nonempty nonaxial profile has
at least one outer hit.

When $h\ge K-10$ and $K\ge65$, each selected witness is genuinely
non-scalar. Indeed $B$ has additive order $n$, as $\gcd(b,n)=1$.
If any two elements of the rotated triple determined by $sB$ agree
up to an ordinary sign, then $(1-u)sB=0$ for a nonreal unit $u$.
The norm of $1-u$ is 1 or 3, so $n\mid3s$. This is impossible at $s=1$
or $2$ since $n\ge7$. For $s=m$ and $a+b\ge4$, we have
$3m\le3K/(g(a+b))<h/g=n$ since $3K<4(K-10)$. For $a+b=3$ we have
$(a,b)=(2,1)$ and $n=7$, with $m\le(7g+10)/(3g)<7$.

## Periods visible on a full antidiagonal

Let $S$ denote the axial period. Either period at most $K-11$ is handled
by short-period recovery, so assume $h,S\ge K-10$. For $S=K$ or $S\ge2K$
the outer sign profile is empty. The visible-rotation result excludes
every nonempty nonaxial profile, and the extra column distinguishes the
period-$K$ sign profile from the empty full profile.

For $K<S\le2K-11$, its antidiagonal has six consecutive hits, forcing
$h\mid S$. The only outer sign hits then have sum divisible by $h$.
This contradicts the visible non-scalar witness.

When $K-10\le S\le K-6$, the full antidiagonal of sum $2S$ similarly
forces $h\mid2S$. Hence $h=S$ or $2S$ since $h\ge K-10$ and
$K\ge65$. If $h=S$, the sign profile contains only scalar hits for
the nonaxial ideal. If $h=2S$, a non-scalar hit would have to have
difference $S=h/2$, since the other outer entries have sum $2S=h$.
Such a difference cannot be witnessed by a nonreal unit $u$.
Indeed $i=uj$ and $2i=2j$ modulo the ideal give $2(1-u)j=0$ and
hence $6j=0$. In the cyclic integer subgroup $i=j+h/2$ differs from
$j$ by its unique element of order two. Since $j$ has order dividing
six, its component of 2-power order is either zero or this unique
element. Adding the latter changes that component's order. This
contradicts equality of the additive orders of $i$ and $uj$.

## The last ten antidiagonals

Two ranges remain. For $2K-10\le S<2K$ all outer sign hits lie on the
single antidiagonal of sum $T=S$. For $S=K-t$, $1\le t\le5$, the outer
sign hits have sum $T=2S$ or difference $S$. In this latter case each
difference hit has smaller index at most $t\le5$. In both ranges
$1\le2K-T\le10$. A nonaxial singleton with $A+B>K$ can agree with a
profile of the first kind only if the full profiles are already identical.
The second kind has at least two outer hits of distinct sums, for example
$(K,t)$ of difference $S$ and $(K,K-2t)$ of sum $T$.

Suppose $K\ge A+B$ and first take $m\ge2$. The outer witness
$(m(A+B),mA)$ has smaller index $mA>K/3>5$, using
$K<(m+1)(A+B)$ and $A>B$. Its sum must be $T$. Thus
$mB+2r=2K-T\le10$, giving $m\le10$, $r\le4$, and $mA\ge55$.
The product
$$
 (m-\omega)(A-B\omega)=(mA-B)-(A+(m+1)B)\omega
$$
gives another outer pair with these two positive coefficients as indices.
Both are at most $K$ since $(m-1)A\ge B$. Their sum $(m+1)A+mB=K+A-r$
exceeds $K$, as $A\ge6>r$. Both indices exceed 5. They are distinct,
since equality would give $mA=((m+2)/(m-1))mB\le40$. Their sum is
smaller than the required $T=2mA+mB$ by $(m-1)A$, a contradiction.

For $m=1$ and $r\ge A$, the outer witness $(2A,2B)$ cannot have sum $T$.
That would require $2B\ge K-10$ while $K\ge2A+B$, giving $2A-B\le10$,
incompatible with $K<2(A+B)$ and $K\ge65$. To be a difference hit in
the second range put $\delta=K-2A-B$ with $0\le\delta<B$. The required
difference is $2A-2B=K-t$, so $3B+\delta=t\le5$ and $B=1,\delta=0$.
Now $K=2A+1$. The coefficients of $(2-\omega)(A-\omega)$ give an
additional outer pair $(2A-1,A+3)$. Its smaller index exceeds 5 and
its sum $3A+2$ differs from $T=4A-4$.

It remains that $m=1$ and $r<A$. The pair $(A+B,A)$ has smaller index
$A>K/3>5$, so $2A+B=T$ and $B+2r\le10$. If $r<B$ then $(A+B,B)$ is
a second outer hit with a different sum. In the second range its
difference $A=S$ would require $t=B+r$, inconsistent with $B+2r=2t$.
Hence $r\ge B$, $B\le3$, $r\le4$ and $A\ge58$. The scalar period
$h\ge A^2/B>2K$; moreover
$$
 3K^2\le3(A+7)^2<4A^2\le4(A^2+AB+B^2).
$$
As in the [first-row proof](README.md), the only possible quotient
norms of nonreal comparison vectors are 1 and 3. Intersecting the two
triples $\{B,A,A+B\}$ and $\{A-B,A+2B,2A+B\}$ with the outer triangle
leaves exactly $(A+B,A),(A+2B,A-B)$. These two have the same sum $T$
and are separated by $B$ along the antidiagonal. The second range always
has an additional outer difference hit with a different sum, for example
$(K,t)$. In the first range the two pairs can exhaust the antidiagonal
only if $B=1$ and $2K-T$ is 3 or 4 (the number of pairs on it is
$\lfloor(2K-T+1)/2\rfloor$). Since $2K-T=2r+1$, this forces $r=1$.
The sole resulting ambiguity is $A=K-2,B=1$ against the sign period
$2K-3$. The column $(K-1,1)$ distinguishes them.

## Nonaxial profiles with one outer hit

A nonaxial profile has exactly one outer hit if and only if
$A\le K<A+B$, in which case its full profile is the same singleton.
For $K\ge A+B$ we exhibit a second outer hit. At $m=1$ and $r<B$,
the two partners of $A+B$ both give outer hits. At $B\le r<A$ take
$(A+B,A),(A+2B,A-B)$. At $r\ge A$ take $(2A,2B),(2A+B,A+2B)$.
The three numbers $A-B,A+2B,2A+B$ are in one orbit by the multiple
$(1-\omega)(A-B\omega)$.

At $m\ge2$ begin with $(m(A+B),mA)$. If $r<mB$, then $mB$ is also
a visible partner of $m(A+B)$. If $r\ge mB$ and $A\le r+mB$, the pair
$((m+1)A,(m+1)B)$ fits and has a different sum since $(m-1)A>B$.
If $r\ge mB$ and $A>r+mB$, take the two coefficients
$(mA-B,A+(m+1)B)$ from the product above. Both fit, and their sum
$K+A-r$ exceeds $K$ and differs from the first sum. If the indices
were equal we would have $A/B=(m+2)/(m-1)\le4$, whereas $A>2mB$.
Thus any remaining ambiguity between nonaxial ideals requires
$A+B\le K$ for both.

## Limits of group symmetry

The Eisenstein relation cannot be dropped for arbitrary cyclic groups
with a faithful order-six action. At $K=5$, on $\mathbb Z/26$, the units
generated by sign and multiplication by 3 are $1,3,9,17,23,25$. The
only full hit is $(3,1)$ and the augmented mask is empty. On
$\mathbb Z/43$ the action generated by sign and multiplication by 6 has
no hits. Both actions are faithful. The former fails the Eisenstein
identity because $1+3+3^2=13\not\equiv0\bmod26$.
