# A Jacobi label for square dependencies

On 396 balanced 72–104-bit semiprimes, an input-only Jacobi test certified a proper factor on **106 inputs**. These were exactly the 106 inputs with both prime factors congruent to 3 modulo 4. Every certificate appeared on the earliest accepted row at which the ordinary square method could already split the same input. Initializing the labels and testing their XORs for free would save 103 full extraction attempts and 6,737 row visits in the specified basis replay. [Per-input ledger](dependency_character.tsv) · [Exact checker](dependency_character.py) · [Native accepted rows](../squarelift104/odd-rows.tsv.gz)

## Constructing the label

Let $N=pq$ be a product of distinct odd primes with $N\equiv1\pmod4$. Write $\chi(a)=(a/N)$ for the Jacobi symbol. Each accepted row contains a signed unit $u_i$ and signed integer $v_i$ with $u_i^2\equiv v_i\bmod N$. Set

$$
E_i=\sum_{\ell:\,\chi(\ell)=-1}\nu_\ell(|v_i|),\qquad
c_i=\mathbf 1_{\chi(u_i)=-1}+E_i/2\pmod2 .
$$

The sum is even, since $\chi(|v_i|)=\chi(v_i)\chi(\operatorname{sign} v_i)=1$ and $\chi(-1)=1$. For a square dependency $S$, let $X=\prod_{i\in S}u_i$ and let $Y=\sqrt{\prod_{i\in S}v_i}>0$ be the positive integer square root. The signed product under the square root is positive. Multiplicativity then gives

$$
\chi(X/Y)=\chi(X)\chi(Y)=(-1)^{\sum_{i\in S}c_i}.
$$

The residue $X/Y$ is one of the four CRT square roots of 1. Since both global roots $1,-1$ have Jacobi symbol +1, a negative symbol certifies that $\gcd(X-Y,N)$ is a proper factor. If $p,q\equiv3\bmod4$, the local sign −1 is a quadratic nonresidue in both fields, so the negative symbol is equivalent to opposite CRT signs and detects every proper split. If $p,q\equiv1\bmod4$, every root has Jacobi symbol +1, including both mixed roots. These are classical properties of square roots modulo Blum integers. The earlier local-field audit used the two known factors to tag productivity more generally. The present row label uses only $N$, the row numerator, and the factorization of its smooth right side. [Blum, Blum and Shub, 1986](https://shub.ccny.cuny.edu/articles/1986-A_simple_unpredictable_pseudo-random_number_generator.pdf) · [Earlier known-factor oracle](../subsum104/unrestricted_oracle.py) · [Ordinary signed parity test](dependency_budget.md)

In a row-parity matrix $A$, include a sign column and the prime exponents reduced modulo 2. For any prefix there is a dependency with negative Jacobi symbol exactly when the additional column $c$ raises the rank of $A$ by one. Indeed, $c$ lies outside the column space exactly when some vector $w$ in the left nullspace satisfies $w^\top c=1$. This gives an input-only solvability test and a witness via binary elimination. At every eligible prefix the checker verified this augmented-rank condition independently of its ordinary elimination with provenance masks.

For a small example, $N=77$ admits the rows $(5,-52)$ and $(8,-13)$. The positive square root of the product is 26, $\chi(5\cdot 8)=+1$, and $\chi((5\cdot8)/26)=-1$. The resulting gcd is 7. The two examples $(u,v)=(76,1)$ at $N=77$ and $(14,1)$ at $N=65$ both have positive root character. The first gives the global root −1 and gcd 1. The second gives a mixed root and gcd 13 at two primes congruent to 1 modulo 4. The checker exercises all three cases.

## Effect on each input class

The replay kept all 65,788 original occurrences in order, including repeats and rows retained across retries. The largest numerical prime column is the first pivot, with the sign column below all prime columns. Each dependency basis vector was checked with an exact integer square root and both complementary gcds. On eligible moduli the XOR of its labels was also compared with the Jacobi symbol computed directly from $X/Y\bmod N$. For the first two panels the earliest productive row matched the published prefix results on all 264 cases. The basis here belongs to this ordered replay. The native solver uses its own matrix filtering and pivot order. [Archived-row scope](../squarelift104/odd_rows.py) · [Native extraction instrumentation](shared_scale_audit.md)

| Prime residues mod 4 | Inputs | Replay dependencies | Proper gcds | Negative certificates | Attempts through first split, ordinary / selected | Participating-row visits, ordinary / selected |
|---|---:|---:|---:|---:|---:|---:|
| 3 and 3 | 106 | 1,433 | 729 | 729 | 209 / 106 | 13,884 / 7,147 |
| 1 and 1 | 104 | 1,372 | 684 | 0 | 218 / 218 | 15,392 / 15,392 |
| 1 and 3 | 186 | 2,586 | 1,322 | Inapplicable | 364 / 364 | 23,808 / 23,808 |
| All | 396 | 5,391 | 2,735 | 729 | 791 / 688 | 53,084 / 46,347 |

The selected policy takes the first negative-labeled basis dependency if one exists in the collected list. Otherwise it keeps the ordinary extraction order. Each visit counts one participating row multiplied into an attempted dependency, including repeated visits in different attempts. Under free labeling and selection, 52 inputs save attempts. The 103 saved attempts reduce the total by 13.02%, and the 6,737 saved visits reduce visits by 12.69%. Computing row labels would involve 35,155 eligible occurrences as well as factor-base character bits. The operation counts leave their cost open. If the complete lists are already available, choosing the shortest negative **basis** witness would use 6,301 visits on the 106 certifiable inputs, versus 7,147 with the first witness. Such a witness may require a later row. These counts do not include basis combinations or give elapsed time.

The certificate used **16,005 of 17,492 accepted rows** across the 106 certifiable cases, 91.50% in aggregate. Every such input had at least one later accepted row. Relative to waiting for each of those full streams, the 1,487 post-certificate rows amount to 8.50% of their accepted rows, or 2.26% of all 65,788 with the other streams retained in full. In each of the 106 cases the first certificate coincided with the earliest productive row, giving zero additional prefix reduction over an ordinary oracle that already recognized the first split. The advantage measured here is selection of a witness prior to multiplying its rows. Native sieve fills, relation-collection work, and elapsed time would require a separate experiment. [Earlier mapping from prefix witnesses to sieve fills](dependency_budget.md)

Run the following from this directory. The checker verifies the frozen archive hash, all per-panel modulus identities, factorization of the observed smooth integers, and every dependency described above.

~~~sh
python3 -B dependency_character.py /tmp/dependency_character.tsv
cmp /tmp/dependency_character.tsv dependency_character.tsv
~~~
