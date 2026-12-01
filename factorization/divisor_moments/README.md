# Reading divisor moments from a multiplication network

For every integer from 2 through 10,000, a scalar Rust evaluator recovered the divisor count, sum and sum of squares from one weighted evaluation of the binary multiplication constraints. The independent oracle enumerated divisors up to the integer square root. On the 2,600 products of two distinct primes the first moment recovered both primes. For all 766 integers in the range with exactly two proper, unequal, unordered factor pairs, the first two moments recovered both pairs. These are correctness results. The Rust evaluator explores consistent binary columns explicitly and has no demonstrated time advantage over established factoring implementations. [Rust evaluator and independent checks](check.rs) · [Run output](check.txt)

## Two constructive tests on ordinary inputs

For curves with six automorphisms, the first collision between consecutive multiples has an exact expression in Eisenstein integers. It leads to an optimal 577-entry subset of a 1,128-entry comparison table. On a separate panel of 144 balanced 48–60-bit products this retained all 14 directly observed splits. Direct Edwards micro-ECM still returned the factors sooner. We also computed the exact minimum for each of the eight stage-two tables in that reference. [Proofs, comparison to the reference and experiments](cm_family/README.md)

A complication in the counting approach is that a moment which distinguishes two kinds of factors may cost more to evaluate than factoring the input. For 320 balanced 20–36-bit semiprimes with $N=1$ modulo 3, searching for a representation by $x^2+3y^2$ decided the independent first-moment residue in 5.203 µs on average. FLINT factored the input and computed the same answer in 1.594 µs. This compares the implemented positive-definite norm search on the fixed panel. [Matched timings](norm_bench/README.md) · [Local residue classification and four-square counts](theta_residues.md)

A different route starts from any representation of $N=pq$ as a sum of four squares and looks for an equally long perpendicular integer vector. There are at most 24 such vectors, at least eight of which reveal a factor by a gcd. A scalar Rust search found a factor in this way on all 64 semiprimes on the 20-bit panel. The search was slower than FLINT even when given its first vector for free. [Proof and fixed-start counts](twins.md) · [End-to-end benchmark](twin_bench/README.md) · [Local obstructions for signed coordinate permutations](twin_rotations.md)

One can now prescribe the projective kernel of a four-square representation at squarefree semiprime norm. Every one-sided collision then equals a determinant test on the original coordinates. For a perpendicular twin, its primitive Gaussian line has a height determined exactly by the gcd it reveals. A separate experiment folded up to 24 related projective inputs before iterating. On 144 balanced 48–60-bit products the resulting walk reduced the evaluation count relative to quadratic rho, while scalar Edwards micro-ECM had lower extraction time on every input. [Addressable lifts and mixed fibers](projective_lift.md) · [Gaussian height formula](twin_gaussian_height.md) · [Octahedral invariant and the complete comparison](octahedral/README.md) · [Increasing the degree in a torus](dickson/README.md)

Further results characterize what additional power sums can tell us over a fixed modulus, how a cross-character observation could combine local factor information, and the limits of recovering moment residues by subtracting neighboring divisor-sum queries. [Moment information and principal-norm coverage](residue_information.md) · [Hyperbola blocks and their cost](hyperbola_blocks.md)

## One evaluation with ordinary integer weights

For $n$-bit $N\ge2$, choose $K=2^{2n+2}$. Each satisfying assignment to the binary multiplication constraints yields one ordered pair $(d,N/d)$. Partition the bits of the first operand across the local tables so the pieces $v_h$ owned by different tables sum to $d$. Multiply each valid local setting by $1+2K v_h+2K^2 v_h^2$. For each assignment,

$$
\prod_h(1+2K v_h+2K^2 v_h^2)
\equiv 1+2Kd+2K^2d^2\pmod{K^3}.
$$

The mixed term for two different pieces is $4K^2v_hv_j$. Summing over all assignments places $\tau(N),2\sigma_1(N),2\sigma_2(N)$ in three consecutive base-$K$ digits. There are no carries since $\sigma_2(N)=N^2\sum_{e\mid N}e^{-2}<2N^2$. Each weight has $O(n)$ bits. The construction preserves the original table boundaries. An evaluator that requires exact integer entries may form the full contraction and reduce only its output. The small Rust reference uses modular arithmetic throughout. Its power-of-two modulus permits explicit wrapping products followed by a mask.

For $N=pq$ with distinct primes, put $s=\sigma_1(N)-N-1$. The polynomial $X^2-sX+N$ has roots $p,q$. More generally remove the ordered trivial pair and its reversal; for square $N$ also remove the diagonal divisor $\sqrt N$. Let $M_j$ be the remaining sums of $d^j$. If two unordered pairs remain, denote their pair sums by $s,t$. Then $s+t=M_1$ and $st=(M_1^2-M_2-4N)/2$. Recover $s,t$ from their quadratic, then recover each pair from its sum and product. The divisor count tells the decoder when these hypotheses hold. For example $12$ has $\sigma_1=28$ and $\sigma_2=210$; the two proper pair sums are 7 and 8, giving $(3,4)$ and $(2,6)$. Bach, Miller and Shallit also give a randomized polynomial-time reduction for general inputs when an exact first moment is supplied. [Bach, Miller and Shallit, Theorem 2](https://www.cs.cmu.edu/~glmiller/Publications/Papers/BMS86.pdf)

## Cost of obtaining the moment

Rudich and Rousseau's published reduction locates the smallest prime factor one bit at a time with divisor-prefix tests. Computing the whole first moment at once can replace that sequence for distinct-prime semiprimes. Counting with weights has an established literature. Tulsyan's construction for the summatory divisor sum already gives the one-input counting formulation by fixing its slack to zero. A shared arithmetic circuit can also produce unary marginals by reverse differentiation. Comparing to repeated cold prefix calls would overstate the practical advantage of the encoding. [Rudich and Rousseau](https://hexagonmath.org/2610.00600v1) · [Tulsyan, §5.4](https://hexagonmath.org/pdf/2611.00115v2) · [Li and Eisner](https://aclanthology.org/D09-1005/) · [Darwiche](https://arxiv.org/abs/1301.3847)

The inspected integer-table evaluator's published schedule explicitly uses trial division on bit lengths below $K_0^{40}$, where $K_0=2^{x_0}$ and $x_0\ge18$. Its counting branch therefore begins at **at least $2^{720}$ bits**. This is a property of that proof schedule. A different finite-size evaluator could have a different crossover. The packed weights leave its asymptotic rate unchanged. We have neither replayed its Lean build nor benchmarked a full fast contraction. [Integer-table evaluator and parameter audit](counting_sources.md) · [Published schedule, §2](https://github.com/1337isnot1337/integer-factoring/blob/main/research/half-rate-factoring.md)

## How much independent information is sufficient?

For two distinct odd primes $p,q$, an independently computed residue of $\sigma_1(N)$ gives a residue of $p+q$. If the known size ratio is $1\le q/p\le R$, then

$$
2\sqrt N\le p+q\le(\sqrt R+1/\sqrt R)\sqrt N .
$$

A modulus strictly larger than the width determines the sum, as long as the input satisfies the promise. A smaller modulus supplies a real input to the paired lattice traces: at $\ell\mid m$, knowing $p+q\bmod m\ell$ and $p\bmod m$ fixes the next digit of $p$ whenever $p\not\equiv q\pmod\ell$. This follows by substituting $u=v=1$ in the local derivative calculation. The open computational requirement is a low-cost evaluation of the required moment residues on ordinary inputs. [Local derivation and zero-derivative case](../quadratic_images/slice.md)

To reproduce the bounded check with stable Rust, run these commands in this directory.

~~~sh
rustc --edition=2021 -D warnings -C overflow-checks=yes -O check.rs -o /tmp/divisor-moment-check
/tmp/divisor-moment-check
~~~
