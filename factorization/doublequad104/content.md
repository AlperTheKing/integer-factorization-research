# Shared divisors in a pencil of quadratic forms

Two irreducible homogeneous binary quadratics with a common modular root are the starting point of Montgomery’s two-quadratics number field sieve. Multiple number fields have also been used in factoring. Here we examine a specific way of making several quadratic norms divisible by the same small primes. The question is whether this simultaneously yields smaller forms after crediting the shared divisors. [Prest and Zimmermann](https://tprest.github.io/pdf/pub/polynomial-selection.pdf) · [Coppersmith](https://doi.org/10.1007/BF00198464)

Let $F,G$ be integral binary quadratic forms with nonzero projective resultant $R$. For an integer slope $t$ put $F_t=F+tG$. Take two slopes $s,t$ with $d=|s-t|>0$ coprime to $R$. Write $H(Q)$ for the Euclidean norm of the three coefficients, without a factor of two in the middle coefficient. Draw $(a,b)$ uniformly modulo $d$ subject to $\gcd(a,b,d)=1$. Define the portion of shared content supported and capped by the stride as $C=\gcd(d,F_t(a,b))$.

**Theorem.** For odd $d$, the geometric mean of $H(F_s)H(F_t)/C^2$ is at least $\sqrt{|R|}$. For arbitrary $d$ it is at least $2^{-1/3}\sqrt{|R|}$. These are bounds for normalized coefficient heights averaged over the entire indicated period. Smoothness of the two actual norms and the chance of obtaining a nontrivial square congruence remain separate questions.

**Resultant and height.** Write the vectors of coefficients of $F_t,F_s$ in ascending order and let $c$ be their cross product. Their quadratic resultant is $c_1^2-c_0c_2$, as follows by expanding the Sylvester determinant. The cross product for the rotated pair is $(s-t)$ times the cross product for $F,G$. Hence the absolute resultant is $d^2|R|$. Since $|c_1^2-c_0c_2|\le\|c\|^2\le H(F_s)^2H(F_t)^2$, we have $H(F_s)H(F_t)\ge d\sqrt{|R|}$.

**Divisor gain.** Fix a prime $r$ with $r^e\parallel d$. The reduced $F_t$ is a nonzero binary quadratic modulo $r$ since $r\nmid R$. At most two of the $r+1$ projective directions are roots. Every direction is equally likely for a primitive residue pair. Thus $\Pr(r^j\mid C)\le 2/(r+1)$ for $1\le j\le e$. For odd $r$ it follows that $2\mathbb{E}[v_r(C)]\le e$. At $r=2$ the same bound holds if there is at most one root direction. If there are two, both are simple and lift uniquely in their affine charts. There are $3\cdot2^{j-1}$ primitive projective directions modulo $2^j$, so

$$
2\mathbb E[v_2(C)]=\frac{8}{3}(1-2^{-e})\le e+\frac13.
$$

The excess is largest at $e=1$. Summing these valuation bounds with weights $\log r$ gives $2\mathbb E[\log C]\le\log d$ for odd $d$, with at most $(\log 2)/3$ extra when $d$ is even. Subtracting from the log height bound proves the theorem. At simple split odd primes the joint tail has the sharper exact value $2/(r^{j-1}(r+1))$ up to level $e$.

**What the common factor measures.** For a fixed primitive integer position write $D=\gcd(F(a,b),G(a,b))$. The two values divided by $D$ are coprime. Euclid’s algorithm therefore gives

$$
\gcd(F_t(a,b),F_s(a,b))
=D\,\gcd\big(F_t(a,b)/D,d\big).
$$

Every prime dividing $D$ divides $R$, since the primitive position reduces to a common projective root. For primes dividing $d$, $D$ is a unit, and the shared valuation is precisely $v_r(C)$. This explains why concentrating all slopes in one congruence class produces simultaneous small-prime divisibility and also raises the resultant. Selecting a biased set of positions, sharing work across many fields, or increasing the probability of two individually smooth *coprime* values can still help.

**Example.** $F=x^2+xy+2y^2$ and $G=x^2+3xy+17y^2$ have resultant $203=7\cdot29$ and root $94$ modulo 203. At stride two, $F\bmod2$ has two distinct projective roots. On two of the three primitive residue pairs the shared factor between $F$ and $F+2G$ is divisible by two. This realizes the exceptional exponent $1/3$ in the *content* inequality. No equality of coefficient heights is required. The checker enumerates complete periods and verifies the logarithmic inequality using integer powers. [Exact finite check](content_check.py)
