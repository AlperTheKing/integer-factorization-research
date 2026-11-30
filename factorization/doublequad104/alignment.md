# When two quadratic sieve fields share an evaluation

Two quadratic polynomials can define isomorphic number fields while specifying different maps modulo the composite being factored. Their discriminants give a way to distinguish the possible maps. At sufficiently small coefficient heights, finding a distinct pair with the same discriminant square class already factors the input.

## The discriminant identity

Let $N=pq$ for distinct odd primes. Take $F(x)=Ax^2+Bx+C$ and $G(x)=Ux^2+Vx+W$ with integer coefficients. Assume $F(m)=G(m)=0\pmod N$, and put $R=\operatorname{Res}(F,G)\ne0$. Then $N\mid R$. Write

$$
D_0=B^2-4AC,\qquad D_g=V^2-4UW,\qquad J=2BV-4(AW+CU).
$$

The discriminant of $F+tG$ is $D(t)=D_0+Jt+D_g t^2$. Direct expansion gives

$$
J^2-4D_0D_g=16R,\qquad
R=(AW-CU)^2-(AV-BU)(BW-CV).
$$

For example, the second identity follows by taking the determinant of the Sylvester matrix. Suppose $F$ and $F+tG$ are quadratic and irreducible over the rationals. They define the same quadratic field precisely when $D_0D(t)=y^2$ for some rational $y$. Multiplying out gives a rational factorization

$$
(2D_0+Jt-2y)(2D_0+Jt+2y)=16Rt^2.
$$

Use homogeneous coordinates $(k,h)$ for any pencil member $H=kF+hG$, with $t=h/k$ when $k\ne0$. Its discriminant is $k^2D_0+khJ+h^2D_g$. When $D_0D_H=Y^2$ is a rational square, $Y$ is integral and
$$
(2D_0k+Jh-2Y)(2D_0k+Jh+2Y)=16Rh^2.
$$
This also covers $k=0$, for which the primitive member is $\pm G$. The identity concerns the actual quadratic discriminants, including their square factors.

## Constructing an aligned pair

The rational conic $y^2=D_0D(t)$ contains $(0,D_0)$. Intersecting with $y=D_0+\ell t$ gives the second point

$$
t=\frac{D_0(J-2\ell)}{\ell^2-D_0D_g}.
$$

Require the denominator to be nonzero over the rationals and $t\ne0$. For the modular calculation require the denominator of $\ell$, the reduction of $\ell^2-D_0D_g$, $D_0$, $D(t)$ and the leading coefficients used in root evaluation to be units modulo $N$. These requirements can be checked with gcds. Work in the localization of the integers at denominators coprime to $N$.

Put $L=2Am+B$ and $L_g=2Um+V$. From $F(m)=G(m)=0\pmod N$,

$$
D_0=L^2,\qquad D_g=L_g^2,\qquad J=2LL_g \pmod N.
$$

The denominator of the conic parameter factors modulo $N$ as $(\ell-LL_g)(\ell+LL_g)$. When it is a unit, both factors are units. Canceling gives $t=-2D_0/(\ell+LL_g)$ modulo $N$, and hence

$$
y+L(L+tL_g)=2D_0+t(\ell+LL_g)=0\pmod N.
$$

This formula fixes **one global sign** at both prime factors. In $K=\mathbb Q(s)$, $s^2=D_0$, choose the map $s\mapsto L$. The abstract square roots of $D(t)$ are $\pm(y/D_0)s$. The choice $-(y/D_0)s$ evaluates to $L+tL_g$, as required for the modular root $m$ of $F+tG$. Once that embedding has been chosen, elements from the two sides can be multiplied in $K$. Extraction from a genuine square then uses the same evaluation map for the entire product. [Exact field-square criterion](square.py) · [Unit and sign requirements for combining several rows](star.md)

One can also track a nonunit denominator projectively. Write $\ell=u/v$ in lowest terms and take the raw triple
$$
h=D_0v(Jv-2u),\qquad k=u^2-D_0D_gv^2,\qquad
Y=D_0(-u^2+Juv-D_0D_gv^2).
$$
For $H=kF+hG$, direct expansion gives $(2D_0k+Jh+2Y)/4=4D_0Rv^2$ and $(2D_0k+Jh-2Y)/4=D_0(Jv/2-u)^2$. Thus the plus factor always vanishes modulo $N$ before canceling the common content $d=\gcd(h,k)$. For a nonzero triple, primitive parameter coordinates divide $h,k,Y$ by $d$. Indeed, $(Y/d)^2$ is an integer discriminant product, so $Y/d$ is integral. If $d$ is coprime to $N$, the plus factor still vanishes modulo $N$, even when $k$ is noninvertible or zero. When $d$ is a nonunit the primitive pair must be checked separately. The general integral height theorem below applies to that pair without choosing any affine chart.

**Aligned example.** Take $N=85$, $m=13$, $F=3x^2-6x-4$, $G=x^2+1$. Here $R=85$, $D_0=84$, $D_g=-4$, $J=4$. The choice $\ell=0$ gives a unit denominator of 336, $t=1$ and $y=84$. Both $F$ and $H=F+G=4x^2-6x-3$ have discriminant 84. Choose $\theta_F=(6+\sqrt{84})/6$, with $\sqrt{84}\mapsto72\pmod{85}$. The aligned root of $H$ is $\theta_H=(6-\sqrt{84})/8=(6-3\theta_F)/4$. Both roots evaluate to 13. Using the plus sign in $\theta_H$ would evaluate it to a different modular root.

**Mixed-sign example.** Take $N=143$, $m=59$, $F=x^2+4x+1$, $G=2x^2-4x-5$, $H=F+G=3x^2-4$. We have $R=-143$, $D_0=12$, $D_g=56$, $J=-20$, $D(1)=48$ and $y=24$. Dividing the two factors $-44$ and 52 by four gives $-11$ and 13, whose product is the resultant $-143$. Their gcds with 143 are 11 and 13. Equivalently $L=122$, $L+L_g=354$, and $y$ agrees with $L(L+L_g)$ at exactly one of the two primes. Replacing the algebraic root by its conjugate reverses both local signs and cannot make these maps agree globally. The two conic slopes for $y=24$ and $y=-24$ are $12$ and $-36$; their denominators $-528$ and 624 already reveal 11 and 13. The unit-denominator argument therefore predicts no spurious common sign in this example.

## A cost in coefficient height

Let $F,H$ be any two integral quadratic polynomials of nonzero resultant divisible by $N$. For a polynomial $Q$, let $H_Q$ denote the Euclidean norm of its coefficient vector $(A_Q,B_Q,C_Q)$. Suppose $D_FD_H=Y^2$ is an integer square. For a common-root field sieve this is the condition for using one quadratic field, subject to the embedding check above. Let $J_{FH}=2B_FB_H-4(A_FC_H+C_FA_H)$.

Since $D_Q\equiv B_Q^2\pmod4$, we have $Y^2\equiv (B_FB_H)^2\pmod4$. Squares modulo four determine parity. Thus $Y\equiv B_FB_H\equiv J_{FH}/2\pmod2$. The two integers
$$
X_\pm=(J_{FH}\pm2Y)/4
$$
satisfy $X_- X_+=\operatorname{Res}(F,H)$. The symmetric matrix representing $B^2-4AC$ has diagonal $(0,1,0)$ and corner entries $-2$. Its eigenvalues are $1,2,-2$. Cauchy–Schwarz gives $|J_{FH}|\le4H_FH_H$ and $2|Y|\le4H_FH_H$, so each $|X_\pm|\le2H_FH_H$.

**Consequence.** If $H_FH_H<N/2$, both $X_\pm$ are nonzero and have absolute value below $N$. Since $N$ divides their product, each has a proper gcd with $N$. Indeed, were one coprime to $N$, the other would be divisible by $N$, impossible at that magnitude. The identities yield both factors without knowing $m$. For a globally aligned pair at a common modular root with $2D_FD_H$ a unit, $J_{FH}=2L_FL_H\pmod N$ and $Y=\pm L_FL_H\pmod N$ with a single sign. Since $N$ is odd, dividing by four modulo $N$ shows that $N$ divides one $X_\pm$, giving $H_FH_H\ge N/2$. This necessary height bound also applies to the member at infinity and to primitive integer representatives of rational slopes.

## Short affine alignments at a near-square root

Any identification of two quadratic generators in the same field takes the form $\theta_H=(r\theta_F+s)/u$ for integers $r,s,u$, $u\ne0$. When $u$ is invertible modulo $N$, a common evaluation $\theta_F,\theta_H\mapsto m$ requires $(r-u)m+s=0\pmod N$. For $m$ the nearest integer to $\sqrt N$ this congruence has the exact bound

$$
\min_{(v,w)\ne(0,0),\ vm+w\equiv0\ (N)}\max(|v|,|w|)
=\lfloor\sqrt N\rfloor .
$$

For $m\ge1$ put $L_\infty=\max(|v|,|w|)$. If $vm+w=0$ as integers, a nonzero vector has $L_\infty\ge m$. Otherwise $N\le|vm+w|\le(m+1)L_\infty$. For $N\ge m^2$ the two bounds imply $L_\infty\ge m$, attained by $(1,-m)$. For $N<m^2$ our nearest-integer choice gives $m^2-m+1\le N\le m^2-1$, which yields $L_\infty\ge m-1$. The vector $(m-1,N-m(m-1))$ attains $m-1$. Thus a distinct aligned generator for the near-square polynomial construction has $\max(|r-u|,|s|)\ge\lfloor\sqrt N\rfloor$. This bound concerns the coefficients of the field change and the specified modular root; the resultant bound separately concerns the original polynomial coefficients.
