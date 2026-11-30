# Shifted Hasse coefficients on balanced semiprimes

Let \(N=pq\) with distinct odd primes. Take a monic cubic \(f\) defining an elliptic curve with good reduction at both primes, supersingular at \(p\) and ordinary at \(q\). For an odd index \(m\), put

$$h_m(t)=[x^{m-1}]f(x+t)^{(m-1)/2}.$$

For \(p<4q\), **\(h_p(t)\) is nonzero in \(\mathbb F_q[t]\)**. This holds also when \(p>2q\), where its degree can reach or exceed \(q\). A scalar shift can nevertheless fail for every \(t\) in the prime field. Evaluation modulo a random monic quadratic avoids that obstruction with an explicit probability bound.

## Why the local coefficients distinguish the factors

In characteristic \(q\), split the exponent \((pq-1)/2=(q-1)/2+q(p-1)/2\). The first factor has degree at most \(3(q-1)/2<2q-1\) in \(x\). To contribute to \(x^{pq-1}\) alongside a \(q\)-th power, its degree must be \(q-1\). Hence

$$h_N(t)=h_q(t)\,h_p(t)^q \pmod q.$$

Here \(h_q(t)\) is constant. Only the original \(x^{q-1}\) term contributes to its translate, since \(\binom j{q-1}=0\bmod q\) for \(q\le j<2q-1\). This constant is the Hasse invariant of the model. The same identity at \(p\) gives \(h_N=0\bmod p\). A nonzero evaluation at \(q\) therefore suffices for extraction.

## Formal nonvanishing

Write \(r=(p-1)/2=aq+b\), \(0\le b<q\), \(a\in\{0,1\}\). Denote the Hasse derivative by \(D^{[j]}g(t)=[x^j]g(t+x)\) and set \(G_b=D^{[2b]}f^b\). The equality \(2b=q-1\) would give \(p=q\) or \(p=3q\), both excluded.

**First prove \(G_b\ne0\).** If \(\binom{3b}{2b}\not\equiv0\bmod q\), the highest coefficient supplies a witness. For \(q\ge3\) and \(b<q\), the high base-\(q\) digits of \(2b,3b\) are at most two. If the binomial vanishes, Lucas's theorem puts the next multiple \(v=(\lfloor2b/q\rfloor+1)q\) in the interval \(2b<v\le3b\). Thus \(0\le3b-v<b\). The width \(v-2b\) is at least two, as equality to one is possible only for \(2b=q-1\).

If \(G_b=0\), the coefficients of \(x^{v-1}\) and \(x^{v-2}\) in \(f^b\) must vanish. Both associated binomials \(\binom{v-i}{2b}\) are units modulo \(q\) by their digits, and their contributions occur at distinct powers of \(t\). Write \(f^b=P+x^v C\) with \(\deg P\le v-3\) and \(C\) monic of degree \(3b-v<b\). For the ordinary derivative put \(L(Y)=fY'-bf'Y\). Then \(L(f^b)=0\), \(L(x^v C)=x^v L(C)\), and \(\deg L(P)\le v-1\). The two degree ranges are disjoint, forcing \(L(C)=0\). At a simple root \(\alpha\) of \(f\), comparing the coefficient of \((x-\alpha)^{\operatorname{ord}_\alpha C}\) gives \(\operatorname{ord}_\alpha C\equiv b\bmod q\). This is impossible for a nonzero \(C\) of degree less than \(b<q\).

**Now recover \(h_p\).** When \(a=0\), it equals \(G_b\). Let \(c_2=[x^2]f\). When \(a=1\), use \(f^{q+b}=f^q f^b\) and the Hasse product rule. Contributions from orders 0 and \(q\) on \(f^q\) require an order greater than \(3b\) on the second factor and vanish. For \(2b<q\) this leaves

$$h_p(t)=(3t+c_2)^qG_b(t).$$

The linear factor is nonzero for \(q>3\). In characteristic three ordinarity gives \(h_3=c_2\ne0\).

For \(2b>q\), put \(c=2b-q\). Group the terms of \(f^b\) into coefficient blocks \(A_0(t)+t^q A_1(t)+t^{2q}A_2(t)\), each \(A_i\) of degree below \(q\). The third block is absent or has degree \(3b-2q<c\). Lucas's theorem gives

$$D^{[c]}f^b=U_0+t^qU_1,\qquad G_b=U_1,\qquad
U_i=D^{[c]}A_i,\qquad \deg U_i\le q-1-c.$$

The product rule now gives

$$h_p(t)=(3t+c_2)^qG_b+D^{[c]}f^b=U_0+(4t^q+c_2)U_1.$$

The coefficient block at degrees \(\ge q\) is nonzero since \(q\) is odd and \(U_1=G_b\ne0\). This completes the proof. Good reduction supplies simple roots. Without that assumption a pure cube can give \(h_p=0\) when the leading binomial vanishes.

## Scalar shifts and a counterexample

The table gives an upper bound \(d\) on the degree of an explicitly nonzero polynomial representing the scalar evaluations wherever guaranteed. A uniform \(t\bmod q\) succeeds with probability at least \(1-d/q\).

| Range | Upper bound or exception |
|---|---|
| \(p<2q,\ 2b<q\) | \(d=b\) |
| \(p<2q,\ 2b>q\) | \(d=\min(b,2(q-b)-1)\), from the \(U_1\) block |
| \(2q<p<3q\) | \(d=b+1\), since \(t^q=t\) at scalar arguments |
| \(3q<p<4q\) | The scalar representative \(U_0+(4t+c_2)U_1\) can vanish identically |

In particular \(p<2q\) guarantees at least one third of all scalar shifts. For \(d<q\), trying any \(d+1\) distinct residues gives a deterministic hit, though this count can grow proportionally to the unknown prime.

For \(N=95=19\cdot5\), take \(f=x^3+2x\). This \(j=1728\) curve is supersingular at 19, ordinary at 5, and nonsingular at both. Expanding \(f^9=x^9(x^2+2)^9\) gives \(h_{19}(t)=t^5-t\bmod5\). All five scalar evaluations vanish. Arbitrarily many integer shifts on this curve cannot expose either factor with this coefficient.

For a uniform monic quadratic \(U\) over \(\mathbb Z/N\mathbb Z\), evaluate in the quotient and take the gcd of \(N\) with **both coefficients** of the remainder. Among the \(q^2\) monic quadratics modulo \(q\), precisely \((q^2-q)/2\) are irreducible. Each bad irreducible consumes two distinct roots of \(h_p\). Since \(\deg h_p\le r\), at least

$$\frac{(q^2-q)/2-\lfloor r/2\rfloor}{q^2}$$

of all draws reveal \(p\). This bound counts just the successful irreducible moduli. The online choice needs only \(N\) and fresh random coefficients. It requires a method to evaluate the large-index coefficient in the quotient ring.

## Exact class-number-one coverage

Select the first fundamental discriminant in the order below for which the model discriminant and \(D\) are units and \((D/N)=-1\). This uses only \(N\). The local symbols have opposite signs. Deuring's theorem gives supersingular reduction at the inert prime and ordinary reduction at the split prime. The verifier uses \(y^2=x^3+1\) for \(j=0\), \(y^2=x^3-x\) for \(j=1728\), and \(y^2=x^3-3j(j-1728)x-2j(j-1728)^2\) elsewhere. A proper gcd during the unit check would directly split \(N\). No such gcd occurred here. Quadratic twists preserve the ordinary/supersingular classification at primes of good reduction. Nonmaximal class-number-one orders in the same nine fields give no additional splitting patterns away from ramified primes, bad reduction and conductors. [Deuring's criterion](https://math.rice.edu/~av15/Files/Deuring.pdf) · [Rational CM invariants](https://doc.sagemath.org/html/en/reference/arithmetic_curves/sage/schemes/elliptic_curves/cm.html)

On the fixed 132 synthetic 72–104-bit products, certified labels verify the signs after selection. Weights are the median wall times of six reference runs for each input, using the frozen rule of classical MPQS below 96 bits and TinySIQS128 thereafter. [Manifest](../reference104/replication-inputs.tsv) · [Frozen reference protocol](../reference104/replication-protocol.md) · [Recorded times](../reference104/replication-cases.tsv)

| Last discriminant tried | Inputs with a mixed good model | Fraction of reference time on those inputs |
|---:|---:|---:|
| −3 | 72 | 53.5441% |
| −4 | 102 | 77.2323% |
| −7 | 118 | 90.3051% |
| −8 | 121 | 92.1736% |
| −11 | 124 | 93.8230% |
| −19 | 127 | 96.3100% |
| −43 | 129 | 97.1486% |
| −67 | 131 | 99.2118% |
| −163 | 132 | 100% |

Among first-selected models, 119 have \(p<2q\), 12 have \(2q<p<3q\), and one has \(3q<p<4q\). With independent uniform shifts, a per-input lower bound \(L\) becomes \(1-(1-L)^k\) after \(k\) draws. The scalar column below assigns zero guarantee to the last orientation. The quadratic column uses the irreducible-quadratic bound on every input. Entries round down to the displayed precision.

| Independent draws on the selected model | Guaranteed expected share of reference weight, scalars | Guaranteed expected share, quadratic quotients |
|---:|---:|---:|
| 1 | 63.3062% | 49.9999% |
| 2 | 84.1712% | 74.9999% |
| 4 | 96.0693% | 93.7499% |
| 8 | 99.2635% | 99.6093% |

These are coverage guarantees conditional on coefficient evaluation. This audit does not time the cost of obtaining \(h_N\) at a shift. Other semiprimes can have equal local signs in all nine fields. Run **python3 -B factorization/hasse104/coverage.py** from the workspace root to reproduce the table and 1,770 direct small-prime checks. [Verifier](coverage.py)
