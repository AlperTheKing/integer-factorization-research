# How much odd-order information survives in the quadratic torus?

On **104 of 132** archived 72–104-bit products, the odd-power map on the norm-one group of discriminant $-3$ has exactly nine elements in its kernel. Three are explicit global cube roots. Each of the other six reveals a factor immediately if supplied. The count uses the known prime factors to measure group structure. A separate example below constructs a mixed root from $N=35$ alone. [Panel](../../reference104/matched_new-inputs.tsv) · [Rust verifier](torus_obstruction.rs)

## The kernel for each choice of signs

Let $N=pq$ for distinct odd primes, with $\gcd(N,2\Delta)=1$. Put $\sigma=(\Delta/p)$, $\tau=(\Delta/q)$ and $E=\operatorname{oddpart}(N-\sigma\tau)$, computable from the Jacobi symbol. The norm-one groups at $p$ and $q$ are cyclic of orders $p-\sigma$ and $q-\tau$. For example at a split prime the group consists of pairs $(u,u^{-1})$, and at an inert prime it is the kernel of the finite-field norm. Since $N-\sigma\tau\equiv\sigma(q-\tau)\pmod{p-\sigma}$, raising to $E$ has kernel of size $g$ at each prime and $g^2$ over $N$, where

$$g=\operatorname{oddpart}\gcd(p-\sigma,q-\tau).$$

The four possible sign choices give pairwise coprime odd values of $g$. Their product is the odd part of $\gcd(p^2-1,q^2-1)$, since each common odd prime power occurs for just one sign at each prime. Lucas group orders of this kind underlie Williams's $p+1$ method. [Williams, 1982](https://doi.org/10.1090/S0025-5718-1982-0658227-7)

## Discriminant $-3$

For primes $p>3$, quadratic reciprocity gives $\sigma=(-3/p)=(p/3)$, so $3\mid p-\sigma$. The same holds at $q$. Write $\omega^2+\omega+1=0$. In the norm-one group of $(\mathbb Z/N)[\omega]$, each local group contains exactly the three cube roots $1,\omega,\omega^2$. If $g=3$, their nine CRT combinations comprise the entire kernel. For any root supplied as $t=A+B\omega$, compare it to each constant $C+D\omega$ by taking

$$\gcd(N,A-C,B-D).$$

In the integral basis $(1,\omega)$ a prime divides both coefficient differences exactly when the roots agree in the full residue algebra there. For each of the six mixed pairs, one comparison gives $p$ and another gives $q$. The three equal pairs are the global constants. The same test distinguishes all nine cubic roots when $g>3$, where the kernel contains additional elements. Related comparisons with known roots of unity appear in quadratic Frobenius testing. Ordinary rational sieve labels offer no immediate bridge via $a\mapsto a/\bar a$, since this sends every rational unit to 1. [Damgård–Frandsen](https://tidsskrift.dk/brics/article/view/21705)

**Example from the input alone.** Work modulo $35$ and take $\alpha=9+\omega$, of norm 73. Compute $z=\alpha/\bar\alpha=\alpha^2/73=15+29\omega$ and $t=z^2=14+29\omega$. Direct multiplication gives $t^3=1$. Comparison with $1,\omega,\omega^2$ returns respectively $\gcd(35,13,29)=1$, $\gcd(35,14,28)=7$ and $\gcd(35,15,30)=5$. The construction uses no CRT or prior factorization.

## Incidence under independent prime sampling

Draw $p,q$ independently and uniformly from the primes of $(X,2X]$. Conditioning on $p\ne q$ does not change the limiting probabilities. In the ordinary multiplicative group, the probability that the common odd part of $p-1,q-1$ is 1 tends to the twin-prime constant $C_2=\prod_{\ell>2}(1-(\ell-1)^{-2})$, with the product over primes. Bach and Shallue prove the corresponding result for $pq\le x$ and also note the square-box version. [Bach–Shallue, introduction and Theorem 5.3](https://arxiv.org/pdf/1308.0880)

For discriminant $-3$, the corresponding probability that $g=3$ tends to

$$\left(1-\frac{1}{9}\right)\prod_{\ell>3}\left(1-\frac{1}{(\ell-1)^2}\right)=\frac{32}{27}C_2\approx0.782414.$$

Indeed, $9\mid p-\sigma$ selects exactly two of the six units modulo 9. The probability that this also holds at $q$ tends to $1/9$. For each $\ell>3$, conditioning on the classes of $p,q$ modulo 9 fixes both signs. A common factor $\ell$ then requires one of the $\ell-1$ nonzero residues at each prime. For a fixed finite set of $\ell$ these events are independent in the limit by the Chinese remainder theorem and the prime number theorem for progressions. To bound the omitted primes $Y<\ell\le\sqrt X$, the Brun–Titchmarsh inequality bounds the probability of either signed class by $O(1/(\ell-1))$ per draw. Summing over both draws gives $O(1/Y)$. Above $\sqrt X$, each signed class contains at most $X/\ell+1$ candidates. After normalizing by the squared prime count, summing these bounds up to $2X+1$ gives $O(\log^2X/\sqrt X)$. These are independent-prime limits. Additional residue restrictions in a sampling protocol can change the local factors.

The archived panel has scalar common odd part 1 on **89/132** inputs and torus $g=3$ on **104/132** (78.79%). The remaining 28 have $g>3$. For each input the verifier also constructs all nine local root pairs using the recorded factors solely as an oracle. The coefficient check recovers both factors on all $6\cdot132=792$ mixed pairs and identifies the three diagonal constants on each input. This reproduces the extraction given the root. Finding such a root on an ordinary input remains the algorithmic cost. The experiment collected no timings.

~~~sh
rustc --edition=2021 -C overflow-checks=on torus_obstruction.rs -o /tmp/torus-obstruction
/tmp/torus-obstruction < ../../reference104/matched_new-inputs.tsv
~~~
