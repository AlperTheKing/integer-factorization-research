# An exact slice test for equal-norm orthogonal twins

Let $\alpha$ be a primitive vector of squared length $N$ in $\mathbb Z^4$ and put $L=\alpha^\perp\cap\mathbb Z^4$. Identify the ambient vectors with integer quaternions. The six left products $\epsilon\alpha$ and six right products $\alpha\epsilon$, for $\epsilon\in\{\pm i,\pm j,\pm k\}$, give immediate twins, with possible coincidences. Kiss and Kutas describe the common quaternion factors underlying arbitrary integral twins. Their extension theorem supplies an orthogonal frame; it does not imply that running a particular extension procedure yields a twin outside the unit products. [Kiss and Kutas, §§1, 3–4](https://arxiv.org/pdf/1108.3113)

Choose a basis $u,v$ of a primitive two-dimensional sublattice of $L$. It is primitive also in $\mathbb Z^4$ because $L$ is saturated. Let $\alpha,\gamma$ be an integral basis of the orthogonal complement of $u,v$; such a $\gamma$ exists because $\alpha$ is primitive. Define
$$ A=u\cdot u,\quad B=u\cdot v,\quad C=v\cdot v,\quad H=AC-B^2,\quad T=\alpha\cdot\gamma .$$
The two primitive planes have the same Gram determinant, so
$$ H=N\|\gamma\|^2-T^2.$$
Indeed the Hodge star interchanges their primitive exterior generators up to sign. In particular $T$ is an explicitly available square root of $-H$ modulo $N$.

For a twin $\beta$ put $X=\beta\cdot u$, $Y=\beta\cdot v$, $z=\beta\cdot\gamma$. The squared orthogonal projection lengths onto the two planes are $(CX^2-2BXY+AY^2)/H$ and $Nz^2/H$. Their sum is $N$. Consequently
$$ (AY-BX)^2+H X^2=A N(H-z^2),\qquad |z|\le\sqrt H. \tag{1} $$
Each $z$ gives one binary quadratic representation problem. Not every representation lifts to an integral $\beta$; the inverse of the two Gram matrices provides an exact final integrality test.

## What happens at a squarefree norm with two prime factors

Assume $N=pq$ for distinct odd primes and $\gcd(AH,N)=1$. Every twin outside the left and right unit products has $X$ invertible modulo $N$. For each such twin,
$$ S=(AY-BX)X^{-1}\bmod N,\qquad S^2\equiv-H\pmod N,\qquad S\not\equiv\pm T\pmod N .\tag{2}$$
Thus any procedure for the binary equations which only considers the two known global roots misses every such twin. A mixed root would immediately give a factor through $\gcd(N,S-T)$.

Here are details of the signs, including the singular case $X\equiv0\bmod p$. Set $\delta=\bar\alpha\gamma-T$ and $\delta'=\gamma\bar\alpha-T$. Both are pure quaternions of norm $H$. Right multiplication by $\delta$ and left multiplication by $\delta'$ agree on the real span of $\alpha,\gamma$ since
$$ \alpha\delta=\delta'\alpha=N\gamma-T\alpha,\qquad
\gamma\delta=\delta'\gamma=T\gamma-\|\gamma\|^2\alpha .$$
Both operations are skew-adjoint and preserve the perpendicular plane. There $u\delta=e(Av-Bu)$ for some $e=\pm1$: both vectors are orthogonal to $u$ in the plane and have norm squared $AH$. On that two-plane $\delta'u=-u\delta$. Otherwise these skew maps would agree on both orthogonal planes and hence everywhere; equality of a left and right multiplication on every quaternion forces their common multiplier to be central, whereas $\delta$ is nonzero and pure.

Over either odd prime $r\mid N$, the quaternion algebra is the two-by-two matrix algebra; norm and conjugation correspond to determinant and adjugate. Equivalently one can construct the splitting by choosing $a,b\in\mathbb F_r$ with $a^2+b^2=-1$, which exists since the two sets of squares translated by $-1$ have sizes summing to $r+1$. Represent $i$ by the matrix with rows $(0,1),(-1,0)$ and $j$ by the matrix with rows $(a,b),(b,-a)$. Both $\alpha$ and $\beta$ reduce to nonzero rank-one matrices, as a zero matrix would make the integral norm divisible by $r^2$. Orthogonality gives $\det(\alpha+\beta)=0$. For two rank-one matrices this means that they share a row line or a column line (expand the determinant of the sum of two outer products). These two families are the spaces of left multiples and right multiples of $\alpha$. Their intersection consists precisely of scalar multiples of $\alpha$. Over the integers a twin in the left family at both primes has $\beta\bar\alpha\equiv0\bmod N$ and $\beta\bar\alpha/N$ is an integral pure unit. The analogous statement for the right family uses $\bar\alpha\beta/N$.

At either prime, any left multiple $\beta$ of $\alpha$ obeys $\beta\delta=-T\beta$. Skew-adjointness gives $e(AY-BX)=T X$. A right multiple gives the opposite sign by using $\delta'$ instead. When $X=0$ at the prime, (1) implies $Y=0$ since $A$ is a unit. Orthogonality to $u,v$ forces $\beta$ into the span of $\alpha,\gamma$, because the plane determinant $H$ is a unit. Orthogonality to $\alpha$ then forces $\beta$ onto the line of $\alpha$ since $T$ is a unit. Such a twin is in both local families at that prime and has at least one family at the other prime, so it is a global unit product. A twin outside the unit products must therefore have $X$ invertible and opposite local signs, proving (2).

For example $\alpha=(1,1,2,7)$, $\beta=(-5,1,-5,2)$ have squared norm 55 and are orthogonal. Choose $\gamma=(0,0,0,1)$, $u=(1,-1,0,0)$, and $v=(0,2,-1,0)$. Then $A=2$, $B=-2$, $H=6$, $T=7$, $X=-6$, $Y=7$, $z=2$. Formula (2) produces $S=18\bmod55$ and $\gcd(55,18-7)=11$.

## Complete enumeration cost

The rank-three integer lattice $L$ has covolume $R=\sqrt N$. A reduced basis of this fixed-rank lattice is available from the input alone using Hermite normal form and LLL. For a size-reduced basis with Lovász parameter $3/4$, write $d_j$ for its Gram–Schmidt lengths. The inequalities $d_{j+1}\ge d_j/\sqrt2$ and $d_1d_2d_3=R$ give $d_1\ll R^{1/3}$ and $d_1d_2\ll R^{2/3}$. Taking $u,v$ as the first two vectors gives $H=(d_1d_2)^2\ll N^{2/3}$, hence $O(N^{1/3})$ choices of $z$ in (1). The term $N$ remains a known factor of every binary target in (1); solving each of those binary equations still has a cost.

A fully input-only fallback can enumerate integer coefficients on the last two Gram–Schmidt axes of the reduced basis. The projected norm bounds give at most $1+2R/d_3$ choices for the last coefficient, and at most $1+2R/d_2$ for the middle one with the last fixed. The first coefficient solves a single quadratic with integral coefficients. Since $d_1\ge1$, the reduction bounds also give absolute lower bounds on $d_2,d_3$. Each is at most a constant times $R$ by the product formula. Thus the candidate count is
$$ O\bigl((1+R/d_3)(1+R/d_2)\bigr)
   =O(R^2/(d_2d_3))=O(Rd_1)=O(N^{2/3}). $$
All arithmetic can use rational Gram matrices, squared bounds and integer square roots. Fixed-dimension basis setup and each individual test cost a polynomial in $\log N$. This is an explicit upper bound for complete twin enumeration. A uniform sample can be drawn by reservoir sampling the resulting list. A smaller expected cost for finding a mixed twin would require a justified ordering or a new solver for (1). Checking the number of visited slices and complete tested coefficient pairs before the first mixed twin measures that condition directly.

These statements describe an arithmetic reduction and its costs. They establish no advantage over a direct complete integer factorizer.

## Finite verification

A standalone scalar Rust implementation computes an integral basis for $L$ by Bézout column operations and reduces it by exact three-dimensional LLL with integer Gram determinants. For the reduced basis $(u,v,w)$ let $K=A(v\cdot w)-B(u\cdot w)$. For each last coefficient $z$ it enumerates precisely the possible middle coefficients $t$ satisfying $(Ht+Kz)^2\le AN(H-z^2)$. It obtains the first coefficient by the quadratic discriminant. The actual shell points were checked against an independent signed enumeration in four dimensions. [Rust verifier](twin_slice_check.rs) · [Recorded counts](twin_slice_check.txt)

For the modular check the code obtains the known root directly from the chosen plane. Put $\delta_0=\bar u v-B$, so $u\delta_0=Av-Bu$. The plane argument above gives $\alpha\delta_0\equiv c\alpha\bmod N$ with $c=\pm T$. The primitive basis construction already returns a Bézout vector $s$ with $s\cdot\alpha=1$, so $c=s\cdot(\alpha\delta_0)\bmod N$. Both the congruence and the root were checked. Across 94 canonical input vectors on 20 distinct small semiprime norms, enumeration visited 648 last-coordinate slices and 5,348 projected coefficient pairs and recovered all 2,078 twins. On the 73 planes satisfying the stated unit condition, every one of the 762 twins outside the unit products produced a distinct-from-known-sign root and a proper gcd. These are correctness and search-volume checks at small norms, independent of any end-to-end factoring time claim.

The [complete scalar comparison](twin_bench/README.md) includes construction of the initial four-square representation and a first-hit version of the same exact lattice solver. It found a proper divisor in every one of 64 balanced 20-bit inputs. FLINT was substantially faster with and without the common output checks. The shared [integer reduction and shell enumerator](twin_lattice.rs) contains the arithmetic exercised by both executables.
