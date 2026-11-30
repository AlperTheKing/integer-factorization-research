# How much does a small residue reveal about the factor sizes?

Among exact 36-bit products in three equally likely classes, the best classifier that sees only the product modulo 1,155 identifies the factor-size class **33.37170%** of the time. Knowing just the class prior gives **33⅓%**. The calculation includes every admissible prime pair in all three classes. It measures how well a single residue can supply the factor-size hint that helped choose ECM budgets in a separate experiment. [Exact fractions and all four moduli](shape_residue-summary.tsv) · [Budget selection with a free shape label](budget_ceiling.md)

Choose a product width $w$ and a smaller-prime width $s$ from $w/2-4,w/2-2,w/2$. Independently sample uniform primes of $s$ and $w-s$ bits, then condition within this class on distinct primes and an exact $w$-bit product. Each unordered pair in a class then has equal probability. The three classes can have different numbers of products. For a prior $\pi_i$ on classes and residue laws $P_i$, the best possible accuracy is $\sum_r\max_i\pi_i P_i(r)$, since each residue can be assigned its most likely class.

| Product bits | Eligible pairs across classes | Three equally likely classes | Equal prior on balanced vs unbalanced | Binary prior with ⅓ balanced |
|---:|---:|---:|---:|---:|
| 28 | 1,186,422 | 33.91490% | 50.54231% | 66⅔% |
| 32 | 14,363,014 | 33.47555% | 50.14316% | 66⅔% |
| 36 | 179,428,132 | 33.37170% | 50.03912% | 66⅔% |

All columns use $M=3\cdot5\cdot7\cdot11$. In each binary experiment the two unbalanced shapes have equal conditional priors. Under the ⅓ balanced prior, always choosing “unbalanced” attains the exact optimum at every measured width. The archive includes moduli 3, 15 and 105 as well. The finite counts describe these particular populations. They supply neither a numerical bound for 96–128 bits nor a constraint on how factoring times vary inside a shape.

## Why multiplying can obscure the shape

Let $G=(\mathbb Z/M\mathbb Z)^\times$, let $U$ be uniform on $G$, and let $d(P,Q)=\frac12\sum_{r\in G}|P(r)-Q(r)|$. For independent factor residues with laws $\mu,\nu$ on $G$, the product law is $\mu*\nu$. Uniform measure is invariant under group translation, so $\mu*\nu-U=(\mu-U)*(\nu-U)$. Taking absolute values in the convolution sum and summing over $G$ gives

$$d(\mu*\nu,U)\le 2d(\mu,U)d(\nu,U).$$

Conditioning on the product width breaks independence. For a finite exact formula, let $P$ and $Q$ be the source prime sets in the unit classes, define $Q_p=\{q\in Q:q\ne p,\ pq\ge 2^{w-1}\}$ and $Z=\sum_p|Q_p|$. For each nonempty $Q_p$ let $\nu_p$ be its uniform-prime residue law. The accepted product law is the mixture of the translates $p\nu_p$ with weights $|Q_p|/Z$. Thus its distance from uniform is at most $\sum_{p:|Q_p|>0}|Q_p|d(\nu_p,U)/Z$. This identity keeps the dependence on the particular $p$ and its admissible partner interval.

There is also a fixed-modulus asymptotic. Let both prime widths tend to infinity. For a prime $p$ chosen uniformly among $s$-bit primes, the prime number theorem in arithmetic progressions shows that the pair $(p/2^s,p\bmod M)$ converges to independent uniform laws on $[1/2,1]$ and $G$. Indeed, subtracting the endpoint prime counts in each reduced residue class gives asymptotic mass $2(b-a)/|G|$ on every fixed subinterval $[a,b]$ in that class. Apply this to both initially independent primes. In the scaled coordinates $x=p/2^s$ and $y=q/2^{w-s}$, the width filter is $xy\ge 1/2$. This region has positive area and its boundary has area zero. Finite unions of rectangles approximate it from inside and outside, so conditioning leaves the limiting residue pair uniform on $G^2$. For equal-width draws the removed diagonal has prior probability equal to the reciprocal of the number of eligible source primes, tending to zero. Each shape's conditional product residue therefore tends to $U$. For finitely many shapes and fixed priors the optimal classification accuracy tends to the largest prior. This fixed-$M$ limit supplies no finite-size rate here. [Prime number theorem in arithmetic progressions, Theorem 4.12](https://kskedlaya.org/ant/chap-primes-in-ap.html)

## Exact census

The scalar Rust program sieves primes of up to 22 bits. As $p$ increases in sorted order, a moving index admits each $q$ to the partner histogram once its product reaches the lower bound. Each new row adds the partner histogram translated by multiplication by $p$ modulo 1,155. In the balanced class it subtracts eligible prime squares and halves the remaining ordered counts. The sweep takes $O(|Q|+M|P|)$ operations once the prime lists are available. The classifier compares probabilities with integer arithmetic and reports reduced rational answers. Direct pair enumeration checks every bin on 24 small shapes at 14–24 bits and on all three reported 28-bit shapes. An independent binary search checks every published class total. [Rust implementation and checks](shape_residue.rs)

~~~sh
rustc --edition=2021 -O -C target-cpu=generic -C no-vectorize-loops \
  -C no-vectorize-slp -C overflow-checks=on shape_residue.rs -o /tmp/shape-residue
/tmp/shape-residue | cmp - shape_residue-summary.tsv
~~~
