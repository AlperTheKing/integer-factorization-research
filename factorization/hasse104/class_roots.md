# Exact roots of two singular-modulus products

Let $N=pq$ for distinct primes $p,q>3$, $D=-4N$, and $H_D$ the monic ring class polynomial of degree $h=h(D)$. Two of the nine invariant values $J$ in the [fixed curve selector](coverage.py) admit a smaller exact integer with the same gcd with $N$. At $J=0$ take the cube root of $H_D(0)$. At $J=1728$ take the positive square root of $H_D(1728)$. A prime divides an integer power exactly when it divides its base, so the gcd assertion uses only squarefreeness of $N$. These two branches cover 72 and 30 of the 132 published inputs respectively. The large class values on this panel have not been reconstructed here. [Manifest](../reference104/replication-inputs.tsv) · [Class-value factor criterion](cm_value.md)

## The cube at zero

Write $D=f^2D_K$ and take $\alpha=i\sqrt N$, a root of the primitive form $[1,0,N]$. Since $3\nmid D$, Schertz's Theorem 2 places $g=\gamma_2(\alpha)$, with $g^3=j(\alpha)$, in $\mathbb Q(j(\alpha))$. Its $h$ conjugates give a monic integral class polynomial $G_D$. This also covers conductor two. Cubing these conjugates gives all $h$ distinct roots of $H_D$, because $\mathbb Q(g)=\mathbb Q(j(\alpha))$. Consequently $H_D(0)=G_D(0)^3$, including the sign. [Schertz, Theorem 2](https://www.numdam.org/item/JTNB_2002__14_1_325_0.pdf#page=7) · [Enge and Sutherland, §3](https://arxiv.org/pdf/1001.3394)

In fact all nine fixed $J$ are cubes of rational integers. For $J=u^3$ and a primitive cube root of unity $\zeta$,

$$
H_D(u^3)=G_D(u)\,G_D(u\zeta)\,G_D(u\zeta^2)
        =G_D(u)(A^2-AB+B^2),\qquad G_D(u\zeta)=A+B\zeta .
$$

The identity follows by multiplying the three linear factors for each conjugate $g_i$. Computing $G_D$ from individual complex radicals requires the consistent conjugates of $g$, available from a 3-system in Schertz's theorem. For recovering $|G_D(0)|$, the positive real cube root of $|H_D(0)|$ suffices.

## The square at 1728

Here the Weber function $y=\gamma_3(\alpha)$ satisfies $y^2=j(\alpha)-1728>0$. For the even discriminant $D$, Schertz's Theorem 3 gives $\mathbb Q(y)=\mathbb Q(j(2\alpha))$ of degree two over $\mathbb Q(j(\alpha))$. This is the input to the following norm argument. [Schertz, Theorem 3](https://www.numdam.org/item/JTNB_2002__14_1_325_0.pdf#page=8)

Let $K=\mathbb Q(\sqrt{-N})$, let $L$ be its ring class field of conductor $2f$, and let $A=\mathrm{Gal}(L/K)=\mathrm{Pic}(\mathcal O_{2f})$. The extension of the conductor-$f$ ring class field has kernel $C=\{1,\kappa\}$. Both distinguished fields generated over $\mathbb Q$ above are real in our embedding. Adjoining $K$ to each gives the corresponding ring class field and preserves the degree-two extension. Hence $|A|=2h$ and $\kappa(y)=-y$.

Choose one representative $a$ for each coset of $A/C$, and set $Y=\prod_a a(y)$. Then $Y^2=(-1)^hH_D(1728)$. For $b\in A$, the elements $ba=a'\kappa^{e_a}$ use each representative $a'$ once. Multiplication in the abelian group gives $b^h=\kappa^{\sum_a e_a}$. The sign of $b(Y)/Y$ is therefore positive whenever $b^h=1$.

Four distinct elements of $A$ are represented by primitive reduced forms $[a,0,c]$ of discriminant $4D=-16pq$. Distribute the pairwise coprime prime powers $4,p,q$ between $a$ and $c$, with $ac=4pq$ and $a<c$. Each class equals its inverse because its middle coefficient is zero. Thus the Sylow-2 subgroup of $A$ is noncyclic, and the exponent of $A$ divides $|A|/2=h$. Every $b$ fixes $Y$, whence $Y\in K$.

At discriminant $D$ there are exactly two reduced forms with middle coefficient zero, corresponding to $ac=pq$. They include a nonprincipal class of order two, so $h$ is even. These two forms give exactly the real singular moduli above 1728. Indeed $j(it)$ for $t>1$ takes all real values above 1728, by continuity, the limit at infinity and the unique orbit over 1728 at $i$. Each $it$ is interior to the standard fundamental domain for $t>1$, so its reduced representative is unique. A real CM root equaling 1728 would have discriminant $-4$, which is excluded. Nonreal roots contribute positive conjugate products and there are two negative real factors in $H_D(1728)$. It follows that $Y^2=H_D(1728)>0$. Thus $Y$ is real, lies in $K\cap\mathbb R=\mathbb Q$, and is an algebraic integer. This proves the square assertion for both possible conductors $f$.

## What an interval calculation must certify

Pair conjugate factors into $|J-j(\tau)|^2$, counting each real root once. A ball enclosing $|H_D(J)|$ can be raised to the positive real power $1/e$ for $e=3$ or $2$ above. When the resulting enclosure contains a unique integer, the integer is certified. If the true root is $R$, the distances from $R^e$ to the midpoints in root coordinates are $R^e-(R-1/2)^e$ and $(R+1/2)^e-R^e$. These distances are asymptotic to $eR^{e-1}/2$. Hence relative error on the scale $1/R$ can suffice at the product, and the root has about $1/e$ of the original output bits. Working precision must also cover evaluation and accumulation errors. This is an output-size reduction for explicit integer reconstruction. It gives no wall-time factor or lower bound for an algorithm that computes residues directly.

At $N=35$ the exact value is

$$
H_{-140}(0)=242830180406000275493501698048000000000=6238797472000^3.
$$

Correct rounding to either 53 or 54 binary significand bits gives the same integer $242830180406000281340570103768550473728$. Its error is $5847068405720550473728$, about $2.41\cdot10^{-17}$ relative. Its gcd with 35 is 1, whereas the exact value and its cube root both give 5. Agreement of consecutive midpoint approximations can therefore give the wrong factor.

One factor can also be ill-conditioned under direct subtraction at $J=1728$. Order $p<q$. The form $[p,0,q]$ gives $j(i\sqrt{q/p})-1728$. The order-two ramification at $i$ makes this difference quadratic in $\sqrt{q/p}-1$ as $q/p\to1$. Subtracting 1728 from a ball for $j$ can consequently cost about $2\log_2(p/(q-p))$ extra bits for relative accuracy in this factor. The identity $j-1728=E_6^2/\Delta_{\rm mod}$ gives a local evaluation without this particular subtraction.

## Exact controls for all nine branches

Each row uses the first eligible branch of the fixed selector on a distinct balanced semiprime with $q/p\le2$. The exponent column gives the greatest integer $e\ge1$ such that $|H_D(J)|$ is an $e$-th power. The first two rows prove sharpness of the guaranteed exponents. The other seven certify that none of those branches admits a universal unscaled integer exponent $e>1$ for the value itself. The three-factor identity above still holds on every row.

| $N$ | $u=\sqrt[3]J$ | $h(D)$ | $\gcd(N,H_D(J))$ | exponent | bits of $\lvert H_D(J)\rvert$ | bits of proper root |
|---:|---:|---:|---:|---:|---:|---:|
| 35 | 0 | 6 | 5 | 3 | 128 | 43 |
| 91 | 12 | 6 | 7 | 2 | 177 | 89 |
| 493 | −15 | 12 | 17 | 1 | 469 | — |
| 589 | 20 | 16 | 31 | 1 | 612 | — |
| 1537 | −32 | 16 | 29 | 1 | 808 | — |
| 15481 | −96 | 48 | 113 | 1 | 3429 | — |
| 10873 | −960 | 28 | 131 | 1 | 2213 | — |
| 10033 | −5280 | 32 | 79 | 1 | 2545 | — |
| 50689 | −640320 | 88 | 293 | 1 | 9141 | — |

A second exact check of both root identities used every pair of distinct primes from 5 through 53. All 91 pairs passed, including 42 fundamental discriminants and 49 of conductor two.

Run these lines in PARI/GP with a 192 MB stack. Here invariant code 5 is $\gamma_2$. PARI serves as an exact small-discriminant control because its class-polynomial path may factor the input discriminant internally. [PARI class polynomial reference](https://pari.math.u-bordeaux.fr/dochtml/html-stable/Polynomials_and_power_series.html#polclass) · [PARI source](https://pari.math.u-bordeaux.fr/lcov-report/basemath/polclass.c.gcov.html)

~~~gp
default(nbthreads,1);
ns=[35,91,493,589,1537,15481,10873,10033,50689];
us=[0,12,-15,20,-32,-96,-960,-5280,-640320];
z3=Mod('y,'y^2+'y+1);
{
  for(i=1,#ns,
    n=ns[i]; u=us[i];
    H=polclass(-4*n,0,'x); G=polclass(-4*n,5,'x);
    v=subst(H,'x,u^3); a=subst(G,'x,u); z=subst(G,'x,u*z3);
    if(v!=a*norm(z),error("inconsistent class invariant"));
    e=max(1,ispower(abs(v)));
    print([n,u,poldegree(H),gcd(n,v),e,logint(abs(v),2)+1,
      if(e>1,logint(sqrtnint(abs(v),e),2)+1,0)]);
  );
}
checked=0; c1=0; c2=0;
{
  forprime(p=5,53,forprime(q=p+1,53,
    n=p*q; H=polclass(-4*n); G=polclass(-4*n,5);
    if(subst(H,x,0)!=subst(G,x,0)^3 || !issquare(subst(H,x,1728)),error("invalid root"));
    checked++; if(n%4==3,c2++,c1++);
  ));
}
print([checked,c1,c2]);
~~~
