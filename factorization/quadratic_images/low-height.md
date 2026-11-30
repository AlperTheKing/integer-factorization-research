# A counting bound for low-height square-class certificates

Let $X\le N\le 2X$, fix $B\le C\log X$, and consider a certificate
$$x^2\equiv b y^2\pmod N,\qquad \gcd(by,N)=1,$$
where $b$ is a signed squarefree product of primes at most $B$. At every odd prime $p\mid N$ this implies $(b/p)=1$. Taking valuation parities gives a linear equation on the Legendre characters of the small base elements, including $-1$ when necessary. The following bound concerns searching for the certificates on the left, before the factor is known.

**Theorem.** Fix nonnegative $\alpha,\beta$. The number of integers in $[X,2X]$ admitting any such certificate with $|x|\le O(X^\alpha)$, $1\le y\le O(X^\beta)$ and $x^2-b y^2\ne0$ is at most $X^{\alpha+\beta+o(1)}$. If $\alpha+\beta<1$, a proportion tending to zero of all integers, and also of balanced semiprimes, admit even one such certificate. The bounds hold simultaneously over the entire small factor base and every allowed target class.

**Proof.** There are at most $2^{1+\pi(B)}=X^{o(1)}$ signed squarefree choices. Each has $|b|\le\prod_{p\le B}p=X^{O(1)}$. The estimates follow from the elementary Chebyshev bounds: the product of the primes in $(t,2t]$ divides $\binom{2t}{t}\le4^t$, and summing dyadic intervals gives $\sum_{p\le B}\log p=O(B)$ and $\pi(B)=O(B/\log B)$. For any one of the $X^{\alpha+\beta+o(1)}$ triples the modulus must divide the nonzero integer $|x^2-b y^2|\le X^{O(1)}$. Such an integer has $X^{o(1)}$ divisors uniformly. Indeed, for fixed $\epsilon>0$, the prime-power divisor count $e+1$ is at most $p^{\epsilon e}$ for $p\ge 2^{1/\epsilon}$ and at most $C_{p,\epsilon}p^{\epsilon e}$ for each remaining prime, with finitely many constants. Summing proves the claim. There are $\gg X/(\log X)^2$ balanced products of two distinct primes in this interval: by the prime number theorem, draw both primes from $[\sqrt X,\sqrt{2X}]$ and count each unordered pair once.

**Near-square corollary.** Suppose $1\le k\le X^\kappa$ and the protocol tests integers $x$ within $O(X^\delta)$ of $\sqrt{kN}$. It asks if the entire nonzero signed residual is of the form $x^2-kN=b y^2$ with $b$ supported on this base. For $2\delta<1+\kappa$,
$$
 |x|=O(X^{(1+\kappa)/2}),\qquad
 |x^2-kN|=O(X^{(1+\kappa)/2+\delta}),\qquad
 y=O(X^{(1+\kappa)/4+\delta/2}).
$$
For the last bound use $|b|\ge1$. The theorem now counts at most
$$X^{3(1+\kappa)/4+\delta/2+o(1)}$$
such moduli. A generic certificate on balanced semiprimes is excluded in this envelope whenever $3\kappa+2\delta<1$. There is no extra factor $X^\kappa$ in the count because $k=(x^2-b y^2)/N$ is already fixed by a triple and a divisor.

An even stronger restriction applies to a fully $B$-smooth raw residual of polynomial size, before squarefree normalization. There are $X^{o(1)}$ such nonzero signed integers. For primes at most $\sqrt{\log X}$ the valuation lists have at most $(O(\log X))^{\sqrt{\log X}}$ possibilities. Above this cutoff their total multiplicity and number of distinct candidate primes are both $O(\log X/\log\log X)$, giving $\exp(O(\log X/\log\log X))$ possibilities by stars and bars. Applying the same divisibility count with the full raw residual in the role of $b$ and $y=1$ bounds the near-square exception set by $X^{(1+\kappa)/2+o(1)}$ under the same size restriction on $\delta$.

**Scope.** An integer identity $x^2=b y^2$ is possible only for the trivial squareclass and supplies no sign equation. The trivial squareclass $b=1$ can also yield a nontrivial modular root of unity; its mixed signs may already split $N$ by a gcd. The torsion class $b=-1$ is a genuine character constraint and is included in the theorem. A nonunit row may yield a divisor immediately by gcd. Knowing $N\equiv1\pmod a$ only couples the residue classes of $p$ and $q$ through $q\equiv p^{-1}\pmod a$. Every unit class of $p$ remains a feasible local choice; for fixed $a$ each such pair can even be realized by primes in the prescribed progressions. Extra information about the global integer could further narrow that choice.

Products of partial relations can cancel exterior prime columns and produce characters supported entirely on the small base. If $H$ is the inside parity matrix and $E$ the outside matrix on the same rows, the dimension of the resulting pure inside constraint space is $\operatorname{rank}[H\mid E]-\operatorname{rank}E$. This follows by projecting the full row space onto the exterior columns. Multiplying the witnesses can produce a large rational representative. The low-height theorem consequently neither rules out such cancellations nor bounds the cost of a different method that directly supplies large representatives. The theorem is a counting statement about stated height envelopes. It establishes no lower bound on general integer factorization.
