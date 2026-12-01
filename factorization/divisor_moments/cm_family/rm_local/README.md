# A small genus-two example with an additional comparison

The single curve $y^2=(-3x-1)(x+3)(x^4-5x^2+44)$ has good reduction
at 13 and 97. On an order-73 point modulo 97 the signed comparison
$[9]P=\pm[2]\psi P$ always succeeds. On an order-127 point modulo 13
it always fails. The ordinary $[9]P=\pm[2]P$ fails at both primes.
This establishes a difference in coverage for one chosen pair of indices,
on subgroups that actually occur.

## Checking the family equation

The displayed curve in §4.4 of Gaudry, Kohel and Smith has constant term
$vt-1$ in its quartic factor. The division polynomials on the next page
and Remark 3 contain $v^2t-1$. The latter is the coefficient compatible
with the stated correspondence. [Gaudry, Kohel and Smith, §4.4, Proposition 4 and Remark 3](https://arxiv.org/pdf/1106.0661#page=10) · [Author-hosted text](https://www.i2m.univ-amu.fr/perso/david.kohel/pub/rmpc.pdf)

Here is an independent verification. Write $X=x^2$, $Z=z^2$ and restrict
to $XZ-v^2(X+Z)+1=0$. Set $L(x)=(vx-1)(x-v)$,
$T(x,z)=xz-v(x+z)+1$ and $Q(X)=X^2-tX+v^2t-1$. Then
$Q(X)=(X-v^2)(X+Z-t)$ and $(X-v^2)(Z-v^2)=v^4-1$. Expanding gives

$$
2L(x)L(z)-(v^2+1)T(x,z)^2
=(v^2-1)\bigl(XZ-v^2(X+Z)+1\bigr)=0.
$$

Substitution of the published parameter functions gives
$2n^2=(v^2-1)(v^2+1)^2$. Hence $f(x)=L(x)Q(x^2)$ satisfies
$f(x)f(z)=n^2(X+Z-t)^2T(x,z)^2$, as required by the ordinate
correspondence. For the reported specialization at $p=97$, $x=0$ and
$z=65$, its right side is 12. The product using the printed quartic is 69.

The square of the correspondence can also be checked on generic points.
From $P=(x,y)$ it sends to points over $z,-z$ whose ordinates satisfy
$yy'=n(X+Z-t)T(x,\pm z)$. On composing it, symmetry returns two copies
of $P$. The two remaining images lie over $-x$ with ordinate ratios
$T(-x,\pm z)/T(x,\pm z)$ relative to $y$. Their sum is zero since
$1-v^2x^2+z^2(x^2-v^2)=0$, obtained from the relation on $X,Z$.
Thus the remaining divisor is a hyperelliptic fiber, whose class is
independent of $P$. Applying this identity to differences of generic
points gives $\psi^2=[2]$ on the Jacobian. The same algebra works at
the two good odd reductions here, where $v(v^4-1)n\ne0$.

## Two independent group counts

The calculation specializes $s=1,t=5$, hence $v=-3$ and $n=-20$. Direct
fiber counts include $1+\chi_p(v)$ points at infinity over the prime
field and two over its quadratic extension. In the extension every fiber
size was checked both by a table of actual squares and by the quadratic
character of the norm. For genus two the symmetric square of the curve
has $(C_1^2+C_2)/2$ rational points for $C_i=\#C(\mathbb F_{p^i})$.
Its map to degree-two divisor classes has a single exceptional
projective-line fiber, so $\#J=(C_1^2+C_2)/2-p$.

| $p$ | $C_1$ | $C_2$ | $\#J$ from curve counts | $\#J$ by Mumford enumeration |
|---:|---:|---:|---:|---:|
| 13 | 18 | 210 | $254=2\cdot127$ | 254 |
| 97 | 66 | 9,270 | $6,716=4\cdot23\cdot73$ | 6,716 |

The second method sends the rational Weierstrass point $x=v$ to infinity
via $u=1/(x-v)$, $w=yu^3$, obtaining an odd-degree equation $w^2=F(u)$.
It independently enumerates all reduced Mumford pairs with monic
$U$, $\deg V<\deg U\le2$ and $V^2=F\bmod U$, including the identity.
The code also checks squarefreeness at both primes. [Rust verifier](check.rs)

At 97 the rational 73-torsion has exactly 73 elements. The endomorphism
acts on it by a scalar $\lambda$ with $\lambda^2=2\bmod73$, so
$\lambda\in\{32,41\}$ and $2\lambda=\pm9\bmod73$. At 13 a nonzero
point of order 127 cannot satisfy the same comparison since
$(9-2\psi)(9+2\psi)=[73]$. Neither 7 nor 11 is a multiple of 73 or 127,
which excludes the ordinary signed comparison. The Chinese remainder
theorem gives the pair of chosen local points as a point of this
Jacobian over $\mathbb Z/(13\cdot97)$. Multiplication by
$\operatorname{lcm}(1,\ldots,47)$ preserves both prime orders and kills
the two cofactors. The example specifies subgroups and proves the result
for every nonzero choice in each of them. How frequently practical
sampling reaches such pairs and the cost compared with other schedules
remain unmeasured.

~~~sh
rustc --edition=2021 -O -C overflow-checks=yes check.rs -o /tmp/asal-rm-local
/tmp/asal-rm-local
~~~
