# Exact height and three-label obstructions for the odd projection

For all **132 balanced semiprimes, 72–104 bits**, in the existing panel, the ratio of two products of at most **two** positive labels at most 16,384 per side cannot have equal nontrivial odd orders at the two factors. This holds even if one permits arbitrary signs and chooses the odd exponent after seeing the input. At **three** positive labels per side, seven inputs admit equal-order ratios when composite labels are permitted. Restricting the labels to primes gives **zero**. These are exhaustive finite results on a known-factor panel. The factors enable the retrospective enumeration. [Input panel](../../reference104/matched_new-inputs.tsv)

| Test on the panel | Equal local orders | All local orders killed by the input-only exponent |
|---|---:|---:|
| Inputs with a nonidentity admissible ratio | 43/132 | 43/132 |
| Distinct ratios, summed across inputs | 12,092 | 23,184 |
| Inputs admitting signed fractions with height at most 16,384 | 0 | 0 |
| Inputs admitting height at most 16,384² | 0 | 0 |
| Inputs admitting height at most 16,384³ | 20 | 20 |
| Inputs admitting height at most 16,384⁴ | 43 | 43 |
| Inputs admitting two positive products of ≤3 bounded integer labels | 7 | 7 |
| Inputs admitting two positive products of ≤3 bounded prime labels | 0 | 0 |
| Inputs where two equal-order, bounded positive integer-product ratios jointly expose a factor | 6 | — |

## Kernel and shortest signed fractions

Let $N=pq$ for distinct odd primes, let $g$ be the odd part of $\gcd(p-1,q-1)$, and put $E=\operatorname{oddpart}(N-1)$. Because $pq-1\equiv q-1\pmod{p-1}$ and conversely, $\gcd(E,p-1)=\gcd(E,q-1)=g$. The kernel of exponentiation by $E$ has $g^2$ elements. One is the identity. If a unit ratio has equal nontrivial odd local orders at any odd exponent, the common order $d$ divides $g$. There are $\varphi(d)^2$ such residues of order $d$, one CRT pair for each choice of two exact-order local roots. Unequal local orders under other odd exponents need not divide $g$. The second column of counts applies to $E$.

The histogram of $g$ is $1:89$, $3:25$, $5:6$, $7:4$, $9:1$, $11:3$, $27:1$, $51:1$, $81:1$, $111:1$. For each admissible nonidentity residue $z$, minimize $\max(|a|,b)$ over signed integral $a$, positive integral $b$, $\gcd(a,b)=1$, and $a\equiv zb\pmod N$. Any common divisor of a pair of units can be cancelled, preserving its representation. Conversely, lattice membership for a primitive pair and a unit $z$ implies both coordinates are units modulo $N$.

The lattice with basis $(N,0),(z,1)$ has determinant $N$. Perform Euclidean divisions on first coordinates, updating both coordinates by the same operations, until one basis vector $s$ has first coordinate at most $\sqrt N$. Let $t$ be the other basis vector. Among $t-s,t,t+s$ at least one vector is primitive. For any common prime divisor of the coordinates of $t+ks$, taking its determinant against $s$ shows the prime divides $N$. For either $p$ or $q$, at most one of $k=-1,0,1$ can make both coordinates zero modulo that prime. Otherwise both basis vectors would lie in the sublattice of vectors zero modulo that prime, contradicting the presence of $(z,1)$. The initial witness can also be $s$.

For a witness height $H$, every candidate is $w=i s+j t$ with
$|j|=|\det(s,w)|/N\le H(|s_x|+|s_y|)/N$.
For each such $j$, intersect the two exact integer intervals for $i$ imposed by the box. Exhausting the box and filtering by coordinate gcd yields the signed minimum, including cases where the shortest Euclidean vector happens to be nonprimitive. A second implementation reduces the basis by the classical Gauss algorithm and proves every supplied box of height one below the claimed minimum empty. It checks all 23,184 orders and witnesses independently, and directly enumerates coordinate grids for all 216 nonidentity kernel roots of 45 small products. [Rust census](lattice.rs) · [Independent Python check](lattice_verify.py) · [Planar lattice reduction](https://perso.ens-lyon.fr/damien.stehle/LOWDIM.html)

The smallest signed height is **904,780,357**, for $N=\mathtt{0x144f858872c1550d39b}$, with fraction $664424427/904780357$ of order 111 at each prime. Two labels allow height at most $268435456$. For the 43 eligible inputs the median minimum is 7,696,052,220,198 at equal orders and 5,768,875,251,512 over the full kernel of $E$. [Equal-order minima](lattice.tsv) · [Full-kernel minima](lattice_all.tsv)

## Positive products and prime-label restriction

With $B=16384$, enumerate primitive unit ratios represented in $1\le a,b\le B^3$. Each side must itself be partitionable into at most three integers in $[1,B]$. Cancelling a common divisor of two products preserves this property by distributing its prime factors among the original labels. For the arbitrary-label check first require $a\mid\operatorname{lcm}(1,\ldots,B)^3$, factor $a$, and assign its prime factors individually to three bins, each of capacity $B$ under multiplication. Apply the same check to $b$. An affirmative input is established as soon as one witness is found. All potential roots and vectors are exhausted in each negative case. Five of the seven positive inputs also support unequal-order ratios at $E$. The label sizes and factorizations are unconstrained by the actual supply of sieve rows. [Python partition search](lattice_triples.py) · [Witnesses by input and order type](lattice_triples.tsv)

For prime labels the Rust checker includes 1 for unused slots and constructs the complete list of products of at most two primes up to $B$. To test the remaining three-prime case on an integer $m$, its least prime divisor $r$ must satisfy $r^3\le m$ and $m/r$ must be in the two-prime list. This also handles repeats. Across all eligible roots the checker visited **40,704,452** positive coordinate pairs, including nonprimitive ones, with neither side exceeding $B^3$. No pair had the required prime-product representation on both sides. Separate tests compare the divisibility predicate with trial division and small coordinate grids with direct enumeration. This particular census uses positive labels. [Scalar Rust prime-product search](lattice_prime.rs) · [Per-input traversal counts](lattice_triples_prime.tsv)

## When two attainable ratios jointly give a factor

For two unit ratios $u,v$ having respective equal local orders $d_1,d_2$, set $h=\gcd(d_1,d_2)$. An asymmetric equality between powers can be detected at the intersection of their local cyclic subgroups of order $h$. In either local field, $u^{d_1/h}$ and $v^{d_2/h}$ both generate its unique order-$h$ subgroup. Compare $(u^{d_1/h})^k$ with $v^{d_2/h}$ for every $k$ coprime to $h$ modulo $h$. If the discrete-log residues differ between the two fields, the gcd separates the factors. If they agree, all power equalities between this pair agree on the two sides, because common powers lie in the intersection just tested.

Six inputs admit a separating pair formed entirely from positive bounded integer labels. On the seventh input, $N=\mathtt{0x23b783a95f45e8c3723}$, exactly four distinct equal-order residues are attainable using positive triples. All four have order five, and none of their pairs separates the factors this way. This census counts algebraic witnesses; discovering suitably grouped labels without the factors is a separate cost. [Rank search and cross-multiplication verification](lattice_rank.py) · [All six certificates](lattice_rank.tsv)

For example, at $N=4284129574866943906141$ set

$$u=\frac{5966\cdot9514\cdot10748}{2181\cdot3883\cdot4531},\qquad
v=\frac{5011\cdot10103\cdot12349}{4198\cdot10411\cdot13097}.$$

Both ratios have local order five at each prime. In the first ratio the numerator $610062111952$ and denominator $38372237013$ have the same fifth power, $3694928888046788065987\pmod N$, and the same power at $E=1071032393716735976535$, namely $1762145902693884561991$. The cross-ratio gcd $\gcd(u^2-v,N)$ is **65,656,108,421**. Multiplying through by the invertible denominators verifies this certificate directly from the twelve labels and $N$.

## Reproduction

From this directory, with a recent stable Rust compiler and Python 3.10 or newer, the following commands regenerate the checks.

~~~sh
panel=../../reference104/matched_new-inputs.tsv
rustc --edition=2021 -O -C overflow-checks=on lattice.rs -o /tmp/odd-lattice
/tmp/odd-lattice < "$panel" | cmp - lattice.tsv
/tmp/odd-lattice --all-orders < "$panel" | cmp - lattice_all.tsv
python3 -B lattice_verify.py /tmp/odd-lattice
python3 -B lattice_triples.py /tmp/odd-lattice | cmp - lattice_triples.tsv
python3 -B lattice_rank.py /tmp/odd-lattice | cmp - lattice_rank.tsv
rustc --edition=2021 -O -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp -C overflow-checks=on lattice_prime.rs -o /tmp/odd-lattice-prime
rustc --edition=2021 -O --test -C overflow-checks=on lattice_prime.rs -o /tmp/odd-lattice-prime-test
/tmp/odd-lattice-prime-test
/tmp/odd-lattice --roots --all-orders < "$panel" | /tmp/odd-lattice-prime "$panel" | cmp - lattice_triples_prime.tsv
~~~
