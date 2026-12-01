# Two actual equal-order separations on genus-two Jacobians

For the composite $125159=257\cdot487$, a single signed comparison with a real multiplication endomorphism separates the factors after the scalar $M=\operatorname{lcm}(1,\ldots,47)$. The chosen point has order $5183=71\cdot73$ at **both** factors after this stage. Every comparison $[a]Q=\pm[b]Q$ and every scalar identity check gives identical answers at the two factors for this point. The endomorphism gives a different answer and a proper gcd. The curves and points in these certificates were chosen using the known factors. The Rust verifier replays local arithmetic and joins the outputs by CRT. [Verifier](check.rs) · [Comparison with ordinary baby-step giant-step](../alternatives.md)

Use $v=(s^2+2)/(s^2-2)$, $n=4s(s^4+4)/(s^2-2)^3$ and

$$
y^2=(vx-1)(x-v)(x^4-tx^2+v^2t-1).
$$

The term $v^2t$ in this equation agrees with the displayed correspondence and its division polynomials. The arXiv preprint's curve equation has $vt$ instead. The checker tests smoothness and computes actual images and multiples on the corrected model. The comparison uses the Jacobian class of $(x,y)-(v,0)$. [Gaudry, Kohel and Smith, §4.4](https://arxiv.org/pdf/1106.0661) · [Local check of the equation](../rm_local/check.rs)

## After the prescribed first stage

The public data modulo $125159$ are $s=74536$, $t=29319$ and $(x,y)=(89166,29926)$. Let $P$ be its divisor class, $Q=[M]P$ and $\psi^2=[2]$. Direct enumeration gives the following identities. Here $C_1$ and $C_2$ count curve points over $\mathbf F_p$ and $\mathbf F_{p^2}$. The Jacobian group order is $(C_1^2+C_2)/2-p$.

| $p$ | $(s,t)$ | Original $(x,y)$ | $C_1$ | $C_2$ | $\#J$ | Order of $P$ | $M\bmod\operatorname{ord}(P)$ | $\psi P$ |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|257|6, 21|244, 114|282|66,114|72,562|72,562|24,710|$[22306]P$|
|487|25, 99|45, 219|492|235,746|238,418|119,209|19,527|$[36979]P$|

On the order-5183 subgroup, these actions reduce modulo 5183 to 1574 and 698 respectively. At 257, $23\cdot1574\equiv-79\pmod{5183}$. At 487, $23\cdot698\equiv79\pmod{71}$ and $23\cdot698\equiv-79\pmod{73}$. Thus $[79]Q=\pm[23]\psi Q$ holds only at 257 for the recorded start. On the odd-degree model $X=1/(x-v)$, $Y=yX^3$, the constant terms of the monic Mumford $u$-polynomials of the two endpoints are $(170,103)$ and $(170,32)$ at the two primes, respectively. Their CRT representatives are 119418 and 25356, and $\gcd(119418-25356,125159)=257$. The $u$-coordinate is unchanged by negation. Inequality of this single coefficient suffices to distinguish the two endpoints at the second prime.

## Exhaustive count for starts on the embedded curve

Both rational Jacobian group sizes are squarefree. The verifier walks every multiple of one affine point of full order at each prime, using the odd-model points $(1,114)$ and $(3,178)$. It retains the identity and the reduced divisors of degree one, exactly the image of the curve under $P\mapsto[P-(v,0)]$. Both original sextics have nonsquare leading coefficient locally and therefore have no rational points at infinity. The counts below include every original affine point, including branch points.

| $p$ | Post-stage order 1 | Order 71 | Order 73 | Order 5183 | All starts |
|---:|---:|---:|---:|---:|---:|
|257|2|2|2|276|282|
|487|2|12|8|470|492|

With independent uniform curve points, there are $282\cdot492=138744$ equally likely CRT starts. Across all choices of scalar signed equality and identity checks, a separation is possible precisely when the orders differ. There are 8980 such starts, or 6.47235%. The one RM comparison is true for every order at 257 and true at 487 precisely for orders $1,71,73$. It separates $282\cdot470=132540$ starts, or 95.52846%. The ratio of these *detection probabilities on this one constructed input* is 14.7595. These counts concern exact projective equality checks after the first stage. Arithmetic may expose a divisor earlier. A single chosen Mumford coefficient need not distinguish every unequal pair in the distribution. An exhaustive projective equality detector can test all equality minors, including exceptional charts.

## A smaller example before the first stage

For $N=247$, take $s=172,t=137,(x,y)=(150,116)$ and use $M=1$. The reductions have parameters $(3,7)$ at 13 and $(1,4)$ at 19. The respective curve counts are $(18,178)$ and $(24,414)$, and the Jacobian orders are 238 and 476. The given point has exact order 119 in both groups. The checker obtains $\psi P=[45]P$ at 13 and $\psi P=[108]P=-[11]P$ at 19. The monic constant coefficients for $[11]P$ and $\psi P$ are 177 and 82 modulo 247, giving $\gcd(95,247)=19$. The prescribed first-stage scalar for the larger witness would already kill these order-119 points.

## Reproduction

Compile and run from this directory.

~~~sh
rustc -D warnings -O check.rs -o /tmp/rm_equal_check
/tmp/rm_equal_check
~~~

The code counts curve points using quadratic characters over the two finite fields. Separately, it enumerates reduced divisor classes by adding one curve point, checking $u\mid f-w^2$ at every addition. For an original affine point, the support coordinates $z$ of its correspondence image satisfy $z^2=W=(v^2x^2-1)/(x^2-v^2)$. In odd coordinates its support polynomial is the monic normalization of $1+2vX+(v^2-W)X^2$. Its ordinate is $n(x^2+W-t)((x-v)X^2+(1-v^2)X^3)/y$, reduced modulo that polynomial. The printed correspondence in the cited paper gives these expressions by substitution. The finite checks identify the actual image in the point's list of multiples and verify exact order through the first return to the identity.
