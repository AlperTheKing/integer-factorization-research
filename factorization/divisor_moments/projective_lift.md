# Prescribing a four-square representation by its kernel

Let $N=pq$ for distinct odd primes $p,q$. Given $N$ and one four-square representation, we can return a proper divisor during setup or construct a representation for **any prescribed kernel line modulo $N$**. Each subsequent lift uses $O(\log N)$ arithmetic operations on integers of $O(\log N)$ bits. This gives exact uniform sampling of the full shell. For the common-kernel factor test it also gives a cheaper control with identical answers on every pair, including adaptively chosen labels.

## Construction

Permute the seed $(a,b,c,d)$ so $0<T=c^2+d^2<N$. Such a choice exists since $N$ is squarefree and exceeds one. A nonunit $T$ reveals a proper divisor. Otherwise put

$$
s=(ac+bd)/T,\qquad t=(bc-ad)/T \pmod N.
$$

Then $s^2+t^2=(a^2+b^2)/T=-1$ modulo $N$. Send $i,j$ respectively to the matrices with rows $(0,1),(-1,0)$ and $(s,t),(t,-s)$. Their squares are minus the identity and they anticommute. The images of $1,i,j,ij$ form a basis over $\mathbb Z/N$ since 2 and $s^2+t^2$ are units. The resulting isomorphism sends norm to determinant and conjugation to adjugation. This also works for the Hurwitz order $H$ since 2 is invertible modulo $N$. Pollack and Treviño give an unconditional expected-polynomial-time algorithm for finding the seed. If setup already factored $N$ and sampling is still desired, combine local charts by CRT. At each prime some pair of seed coordinates has nonzero sum of squares, since vanishing for all pairs would force all coordinates to vanish. [Pollack and Treviño, §4](https://math.colgate.edu/~integers/sjs15/sjs15.pdf)

Given $(x,y)$ with $\gcd(x,y,N)=1$, lift the matrix with first row $(y,-x)$ and second row zero through the inverse chart to an integral quaternion $X$. Compute the greatest common right divisor $\delta$ of $N,X$ by Euclidean division in $H$. Thus $H\delta=HN+HX$. At each $r\mid N$, the reduction of the ideal consists of matrices whose rows lie in the row space of $X$. It has dimension two in a four-dimensional matrix algebra. By CRT the ideal has index $p^2q^2=N^2$ in $H$. Right multiplication by $\delta$ scales real lengths by $\sqrt{\operatorname{Norm}(\delta)}$, so the index is $\operatorname{Norm}(\delta)^2$. The norm is exactly $N$. Each element of the ideal annihilates $(x,y)$ modulo $N$, and $\delta$ has rank one at both primes by squarefreeness. Its kernel is the prescribed line.

To get integral coordinates, try the 24 Hurwitz units on the left. For a half-integral $\delta$, select a unit $u$ with half coordinates satisfying $2u\equiv2\delta\bmod4$ componentwise. Then $\bar u\delta=1+\bar u(\delta-u)$ has integral coordinates. For an integral representative $A$, its eight left multiples by $\pm1,\pm i,\pm j,\pm k$ are the entire integral fiber. For any other $B$ of norm $N$ with the same kernel, $B\bar A=0\bmod p,q$, so $B\bar A/N$ is an integral quaternion of norm one. Draw $(x,y)$ uniformly modulo $N$, reject imprimitive pairs, and choose one of the eight multiples uniformly. The local fibers of primitive vectors over each line have sizes $p-1,q-1$, proving uniform sampling. The acceptance probability for a pair is $(1-p^{-2})(1-q^{-2})$.

Right Euclidean division takes $O(\log N)$ iterations. Round the quotient to the closer of the all-integral and all-half-integral grids. In a coordinate at distance $z\le1/2$ to the nearest integer, the two squared distances sum to $z^2+(1/2-z)^2\le1/4$. In four coordinates the closer grid gives a remainder of norm at most half the divisor norm. Choose the initial coefficients of $X$ in $[0,N)$.

The gcd step and the link between projective lines and quaternion ideals have published precedents. Pollack and Treviño prove the norm of the Hurwitz gcd for primitive quaternion inputs. Bumby studies effective lattice generators and counting in integral coordinates. Forsyth, Gurev and Shrima identify the projective action in prime-norm metacommutation. The construction above combines these facts into a controllable squarefree-shell sampler. [Pollack and Treviño, Lemma 2](https://math.colgate.edu/~integers/sjs15/sjs15.pdf) · [Bumby, Proposition 4](https://sites.math.rutgers.edu/~bumby/squares1.pdf) · [Forsyth, Gurev and Shrima](https://arxiv.org/abs/1503.06259)

## What the common-kernel test measures

For labels $L=(x,y)$ and $M=(w,z)$, let $A,B$ be any lifts. For every pair,

$$
\gcd(N,\text{all four coordinates of }B\bar A)=\gcd(N,xz-yw).
$$

At each prime both matrices have rank one. The product $B\operatorname{adj}(A)$ vanishes exactly when their kernels agree, which is equivalent to the vanishing of the determinant on the right. Squarefreeness proves the identity. Taking uniform independent lifts and comparing only their kernels has the same success law as taking uniform primitive pairs without lifting. Uniform affine labels $(x,1)$ alone have local collision probability $1/r$, versus $1/(r+1)$ for uniform projective labels.

For $k\ge1$ independent shell samples, put $m_r=r+1$. A factor appears among the pairwise comparisons exactly when the equality partition of the $k$ labels at $p$ differs from the partition at $q$. The exact failure probability is

$$
\sum_{j=1}^{\min(k,m_p,m_q)} S(k,j)\frac{(m_p)_j(m_q)_j}{(m_pm_q)^k}.
$$

Here $S(k,j)$ counts partitions into $j$ blocks and $(m)_j$ counts injective assignments to the blocks. Success is at most $\binom{k}{2}(p+q)/((p+1)(q+1))$. For balanced factors, constant success requires $\Omega(N^{1/4})$ independent samples when only this test is used. Polynomial product trees and multipoint evaluation can batch cross-comparisons between two blocks of affine labels. This classical technique already works on the affine coordinates alone. The possibility of exploiting a coupling between kernels and images is a separate question that the equality-partition bound leaves open. [Costa and Harvey, §1](https://arxiv.org/abs/1201.2116)

## One prescribed kernel and one prescribed image

Choose any line $K$ at $p$ and any line $I$ at $q$. Exactly eight norm-$N$ integral quaternions have kernel $K$ at $p$ and image $I$ at $q$. No compatibility restriction on the two choices is needed. To prove the claim, choose a norm-$p$ quaternion $\delta$ with kernel $K$ and a norm-$q$ quaternion $\gamma$ with image $I$. The prime-modulus version of the ideal construction above supplies the former. Conjugating a prime-modulus lift with kernel $I$ supplies the latter. The chart at each prime is the reduction of the chosen chart modulo $N$.

For each of the eight integral units $u$, the product $\gamma u\delta$ has the prescribed lines since $\gamma$ is invertible modulo $p$ and $\delta$ is invertible modulo $q$. Conversely, for any such $B$, the numerator $\bar\gamma B\bar\delta$ vanishes at both primes. At $p$, the image of $\bar\delta$ is $K$, which $B$ annihilates. At $q$, the kernel of $\bar\gamma$ is $I$, which contains the image of $B$. Dividing the numerator by $N$ produces an integral quaternion $u$ of norm one, and multiplication recovers $B=\gamma u\delta$. This proves the count for arbitrary prescribed lines. For fixed $A$ in this fiber, two of its members are $\pm A$, and the other six are perpendicular to $A$. Multiplication on the left by $\gamma$ and on the right by $\delta$ scales inner products between units by $N$.

For an independent uniform pair, kernel collisions at exactly one prime have probability $(p+q)/((p+1)(q+1))$. Conjugation is a bijection of the shell, so the same marginal holds for image collisions. Trying both tests on a pair gives success probability at most $2(p+q)/((p+1)(q+1))$ by the union bound. Independence between the two tests is unnecessary. The eight-element mixed fiber does not by itself give an input-only procedure to target it. Its construction above uses $p,q$ separately.

## Finite checks

The Rust oracle exhausts every primitive coordinate pair at seven public semiprimes, lifts each pair without passing either factor to the lift, and checks the norm and prescribed kernel. For these small checks it obtains the initial chart by enumerating the shell. It checks that the eight integral unit associates of the outputs cover exactly the independently enumerated shell, that every label has $(p-1)(q-1)$ coordinate pairs, and that the two sides of the gcd identity agree on every ordered label pair. The checks cover 74,880 primitive pairs, 5,536 shell vectors across the seven norms, and 106,000 ordered label pairs. Separately, the verifier derives kernels and images directly from the matrices of the independently enumerated shell. All 1,384 mixed kernel/image fibers across both assignments of the primes have size eight. For every vector in every fiber, exactly six members are perpendicular and the other two are its two signs. The verifier uses checked fixed-width arithmetic. The counts measure correctness.

| $N$ | Primitive pairs | Shell vectors | Ordered label pairs | Proper gcds |
|---:|---:|---:|---:|---:|
| 15 | 192 | 192 | 576 | 192 |
| 21 | 384 | 256 | 1,024 | 320 |
| 35 | 1,152 | 384 | 2,304 | 576 |
| 65 | 4,032 | 672 | 7,056 | 1,512 |
| 77 | 5,760 | 768 | 9,216 | 1,728 |
| 143 | 20,160 | 1,344 | 28,224 | 4,032 |
| 209 | 43,200 | 1,920 | 57,600 | 7,200 |

Run the verifier from this directory.

~~~sh
rustc --edition 2021 -O -C overflow-checks=yes -D warnings projective_lift.rs -o /tmp/projective-lift-check
/tmp/projective-lift-check
~~~
