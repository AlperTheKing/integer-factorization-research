# A common moment for real size and prime divisibility

The score models how much of a polynomial norm might be removed by small primes. The previous implementation estimated mean log size and mean small-prime log gain. Here both estimates use the same order $t=1/4$. This couples the existing positive-multiplier moment idea to the choice between a positive and a negative discriminant. Its predictive power is an empirical question. [Earlier positive-only MPQS experiment and literature](../../lp104/README.md) · [Prospective wider comparison](moment_protocol.md)

Write the centered real model as $g_\sigma(s,x)=|s x^2-\sigma/s|$ for $0\leq x\leq1$, $s>0$, $\sigma=\pm1$. The multiplier size contributes the same cost $\tfrac12\log |k|$ for either sign. The real contribution is $t^{-1}\log J_\sigma(s)$ with

$$J_\sigma(s)=\int_0^1g_\sigma(s,x)^{-t}\,dx=s^{t-1}\int_0^s|u^2-\sigma|^{-t}\,du.$$

Put $f(u)=|u^2-\sigma|^{-t}$. The derivative of $J$ has the sign of $H(s)=s f(s)-(1-t)\int_0^s f(u)\,du$. Where the derivative exists, $H'(s)=t f(s)(-s^2-\sigma)/(s^2-\sigma)$. For the positive sign $H$ increases from zero on $(0,1)$, diverges at one, and decreases on $(1,\infty)$. For the negative sign it increases up to one and decreases thereafter. For $t=1/4$, $H(s)\sim-[t/(1-2t)]s^{1-2t}$ at infinity. Each $J$ therefore has a unique maximizing scale. Simpson quadrature with the substitutions $u=1\pm v^4$ at the positive singularity yields $s_+=1.5553661061$, $s_-=2.6807812258$, and $(\log J_+(s_+)-\log J_-(s_-))/t=1.2080321333$. These are numerical approximations. [Reproducible quadrature and stationarity test](real_moment.py)

At an odd prime $p$ coprime to $2D$, put $r=1+(D/p)$, where $(D/p)$ is the Legendre symbol. For a uniform $p$-adic integer $u$, root lifting gives $\Pr[v_p(u^2-D)\ge j]=r/p^j$. Summing the geometric series gives the finite-prime moment

$$M_p=\mathbb E\,p^{t v_p(u^2-D)}=1+\frac{r(p^t-1)}{p-p^t}.$$

If $p$ divides $D$ exactly once then $M_p=1+(p^t-1)/p$. For $p=2$ and odd $D$ the uniform coordinate has half its mass on odd $u$. Given odd $u$, the valuation is one when $D\equiv3,7\pmod 8$, two when $D\equiv5\pmod 8$, and three plus a geometric random variable with masses $2^{-j-1}$ for $j\ge0$ when $D\equiv1\pmod 8$. This gives the three implemented dyadic weights. On each study modulus the odd prime factors of $N$ exceed the scoring window, so ramification in that window is due to the squarefree multiplier. The native selector adds $\log(M_p)/t$ over the fixed prime window and subtracts the real penalty for the negative sign. [Prime weights](moment_weights.h) · [Native implementation](moment_build.py) · [Independent selector checks](moment_check.py)

The prime-power expectations and the continuous integral follow from their stated sampling models. Actual SIQS coordinates run over a finite interval, can have fixed parity and depend on the leading coefficient. Smooth and partially smooth sieve rows still have to produce a useful square dependency. The score does not supply a bound on factoring time. [Original signed polynomial model](../dyadic_family/sign_geometry.md) · [Native square and gcd witnesses](moment-witness.tsv)
