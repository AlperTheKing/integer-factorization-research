# What a set of square congruences can distinguish

Let $N=\prod_{i=1}^k p_i$ have distinct odd prime factors. Suppose $X_j^2=Y_j^2\pmod N$ and $Y_j$ is a unit for each observation $j$. At prime $p_i$ the ratio $X_j/Y_j$ is $+1$ or $-1$. Write this as a bit $s_{ji}$. Complementing a whole row only exchanges the two sides of its cut. We normalize each sign row by making the bit at the first prime zero. The classical square-congruence extraction is described by Dixon. [Dixon, §2](https://pages.cs.wisc.edu/~cs812-1/dixon.pdf)

**Separation criterion.** After all observations the gcd refinement has exactly one block for every distinct prime column $(s_{ji})_j$. The block is the product of the primes with that column. Indeed $\gcd(X_j-Y_j,N)$ is the product of the primes where the two roots agree. Taking its gcd with each current block intersects the old classes with the new two-way cut. Induction gives the claim. If two columns coincide, every linear combination of the observed rows also has equal bits there. If all columns are distinct, refining just with the original rows separates every prime. The gcd calculation uses no prime labels. The labels serve to check the prediction.

Write $H$ for the vector space spanned by the normalized sign rows, with dimension $r$. The number of distinct prime columns is at most $2^r$. Four distinct columns can already occur at rank two. With four primes and the first coordinate normalized to zero, only the plane whose other three coordinates sum to zero achieves that at rank two. To see this, the four columns must be all four vectors of a two-dimensional binary space. Those vectors sum to zero, forcing the stated relation among the coordinates and giving exactly that plane. The experimental prefix for input 20 attained this case. All other four-prime inputs in the first panel had rank three when first fully separated. [Observed prefixes](partitions.tsv)

## Exact probability under uniform sampling of a given span

For each of $t$ independent uniform sign rows drawn from $H$, the pair of columns $i,j$ collides if all draws have equal bits there. For a subset $E$ of prime pairs let $H_E$ be the subspace of rows satisfying all the corresponding equalities. Inclusion–exclusion gives

$$
\Pr(\text{all columns separated})=
\sum_{E\subseteq { [k]\choose 2}}(-1)^{|E|}
\left(\frac{|H_E|}{|H|}\right)^t.
$$

This is also the characteristic-polynomial count for avoiding pair-difference hyperplanes, a special case of the finite-field critical problem. The formula above works even if some original columns coincide. [Crapo and Rota, *On the Foundations of Combinatorial Theory*, ch. 16](https://mitpress.mit.edu/9780262530163/on-the-foundations-of-combinatorial-theory/)

Put $Q=2^t$. With the full normalized space the probability is $(Q)_k/Q^k$, with $(Q)_k$ the falling factorial. The other $k-1$ columns are independent uniform $t$-bit strings and must differ from the fixed first string and one another. For three primes this gives $(1-1/Q)(1-2/Q)$. For four primes the full space adds the factor $(1-3/Q)$. In the separating rank-two plane, an injective binary map on a two-dimensional domain suffices, giving $(1-1/Q)(1-2/Q)$ again. Two independent random draws therefore separate four primes with probability **3/8** from that plane, versus **3/32** from the full space. This describes draws from an already specified span. It does not give those probabilities to chronological VO dependencies.

The scalar Rust program constructed all **five** normalized subspaces for three primes and all **sixteen** for four. For each, and for one through four draws, it checked the exact inclusion–exclusion count by enumerating every ordered sequence. The separate trace check compared modular prime signs with direct integer gcds on every native prefix. [Exact census](census.tsv) · [Rust verifier](signs.rs) · [Independent gcd refinement](check.py)

## A limit on gains after the first split

Under a size-only recursive QS model write $S(x)=\sqrt{\log x\log\log x}$ and assume a split of size $x$ costs $T(x)=\exp((c+o(1))S(x))$, with the same $c>0$ along the root and descendant input families. Suppose $k$ is fixed and every prime factor of $N$ is at least $N^\epsilon$ for a fixed $\epsilon>0$. Each proper composite descendant is at most $N^{1-\epsilon}$. A binary factor tree has at most $k-2$ composite nodes below the root. Their total modeled split cost, divided by the root cost, is at most

$$
(k-2)\exp\bigl((-c(1-\sqrt{1-\epsilon})+o(1))S(N)\bigr).
$$

This follows by substituting $\log N^{1-\epsilon}=(1-\epsilon)\log N$ in $S$. Thus even free completion after the first split gives a modeled asymptotic speedup of only $1+o(1)$ over this recursive strategy. This is a conditional statement for fixed balanced multiplicity. It places no lower bound on other factoring algorithms. QS's usual size-only estimate itself is heuristic. Lenstra's ECM estimate instead depends on the size of the least prime factor, a relevant distinction for the four-prime fixtures. [Pomerance, quadratic-sieve complexity](https://math.dartmouth.edu/~carlp/PDF/qs08.pdf#page=12) · [Lenstra, *Factoring integers with elliptic curves*](https://annals.math.princeton.edu/1987/126-3/p09)
