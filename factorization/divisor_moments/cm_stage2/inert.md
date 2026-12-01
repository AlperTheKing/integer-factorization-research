# Exact local control on primes congruent to two modulo three

Let $p>3$ be a prime congruent to two modulo three. On every nonsingular curve $E:y^2=x^3+b$ over this field, cubing is a permutation of the field. Thus $x([i]Q)^3=x([j]Q)^3$ is exactly the ordinary abscissa equality, for *every* point and every pair of indices, treating infinity separately. If both hidden primes are in this class, cubing cannot add any prime incidences to the coordinate comparisons on that input. This includes 31 of the 144 products in the wider scalar panel. Products where just one prime is in this class may gain an incidence at the other prime.

There is also a direct local comparison with the norm-one torus used in Williams's method. For each $y$ there is precisely one $x$ satisfying the equation, giving $p+1$ points including infinity. There is exactly one nonidentity rational point of order two, since $x^3=-b$ has one solution. In the standard invariant-factor description $E(\mathbb F_p)=C_u\times C_v$, one has $u\mid v$ and $u\mid(p-1)$ by the Weil pairing. Consequently $u$ divides both $p-1$ and $p+1$, and $u=2$ would require three nonidentity rational two-torsion points. Thus $E(\mathbb F_p)$ is cyclic of order $p+1$, just like the norm-one group in $\mathbb F_{p^2}$. For a uniform group element in each case, the point-order distributions and the ordinary $[i]Q=\pm[j]Q$ test probabilities coincide. This conclusion concerns the local distribution. It does not assert that a particular rational point reduces uniformly or that the arithmetic implementations have the same timings. [Williams's algorithm](https://doi.org/10.1090/S0025-5718-1982-0658227-7) · [Group structure and Weil pairing, Sutherland](https://math.mit.edu/classes/18.783/2023/LectureNotes23.pdf)

For the synthetic pilot choose $M=\operatorname{lcm}(1,\ldots,47)$, giant indices $30k$ for $1\le k\le20$, and baby indices $j=1,7,11,13$. If the initial point is uniform, $Q=[M]P$ is uniform on the subgroup of size $R=(p+1)/\gcd(p+1,M)$. Exactly $\varphi(d)$ elements in it have order $d$ for each $d\mid R$. The resulting probability of a local stage-one identity or one of the 80 intended stage-two coordinate matches is

$$
 \frac{1}{R}\sum_{\substack{d\mid R\\ d\mid(30k+j)\ \text{or}\ d\mid(30k-j)\ \text{for some }k,j}}\varphi(d).
$$

The sum includes $d=1$. It excludes incidental setup gcds, collisions at intermediate arithmetic steps, and saturation from the other prime. Counting on the public **reference labels** gives the following local probabilities. The benchmark methods do not receive those labels.

| Product bits | Neither prime inert | One inert | Both inert | Inert prime occurrences | Mean probability for a uniform point at an inert prime |
|---:|---:|---:|---:|---:|---:|
| 48 | 17 | 21 | 10 | 41 | 0.033454 |
| 56 | 13 | 23 | 12 | 47 | 0.006019 |
| 60 | 11 | 28 | 9 | 46 | 0.000905 |

[Exact divisor calculation](inert.rs) · [Reference labels](../octahedral/wide/labels.tsv)

~~~sh
rustc --edition=2024 -O -C overflow-checks=yes -D warnings inert.rs -o /tmp/inert-ecm-check
/tmp/inert-ecm-check ../octahedral/wide/labels.tsv
~~~
