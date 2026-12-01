# A single-parameter sampler and six prescribed sextic twists

Six rationally marked curves realize all six twists with $j=0$ at one third of split primes in the density limit. On a fresh panel of 144 balanced 48–60-bit products, these six curves split 16 inputs before fallback. Six ordinary random marked curves split 18. Direct Edwards micro-ECM was faster at every width. [Frozen protocol](protocol.md) · [Raw timings](timings.tsv.gz) · [Audited summary](summary.txt)

## Distribution of a random marked curve

Fix a prime $p>3$. For uniform $x,y$ put $B=y^2-x^3$ and mark $(x,y)$ on $E_B$. Exactly $p$ pairs give $B=0$, by the bijective parametrization $(s^2,s^3)$ of the affine cusp. Condition on nonsingularity. With $g=\gcd(6,p-1)$, a designated sextic class whose curve has $h$ points has probability $(h-1)/(gp)$. Each class has $(p-1)/g$ coefficients and each coefficient has $h-1$ affine points. Conditional on its coefficient the mark is uniform on the affine points.

On the open set $xyB\ne0$ one has mutually inverse formulas

$$
 t=x^3/y^2,\qquad u=y/x,\qquad
 (x,y,B)=(u^2t,u^3t,u^6 t^2(1-t)).
$$

Thus $t$ is uniform away from 0 and 1, and $u$ is an independent uniform unit. The mark $(t,t)$ on $E_{t^2(1-t)}$ represents the complete marked isomorphism class. Outside this open set the order-two axis $y=0$ and order-three axis $x=0$ each has mass $1/p$ conditional on nonsingularity. Both axes give stage-one infinity whenever 6 divides the exponent. Assigning the two exceptional residues of a uniform $t$ to these axes preserves the local distribution of the intended stage-one and stage-two equality tests. Sampling the individual coefficient on an axis would require additional randomness. Over a squarefree composite the local parameters are independent by CRT. Taking gcds of $t$ and $t-1$ separately with the input can reveal a factor in setup, even if two different exceptional types would both project to infinity. The probability identities use uniform randomness. The timed machines use deterministic pseudorandom states. [CM structure of the groups, Lenstra](https://pub.math.leidenuniv.nl/~lenstrahw/PUBLICATIONS/1996c/art.pdf)

Six cross-ratio transforms give a cheap correlated list. Write $v=1-t$. For $t,v,1/t,1/v,-t/v,-v/t$ the coefficients are $t^2v,v^2t,-v/t^3,-t/v^3,t^2/v^3,v^2/t^3$. Quadratic characters occur in equal pairs at positions $(1,5),(2,6),(3,4)$. A full set of six sextic classes needs three of each quadratic sign. Thus the list covers at most five classes. Five occur in the finite checks.

Over a split prime, let $a,b$ denote sextic character exponents of $t,v$, and let $c=0$ or 3 be the exponent of $-1$. The six output exponents modulo 6 are

$$
 2a+b,\quad 2b+a,\quad c+b-3a,\quad c+a-3b,\quad 2a-3b,\quad 2b-3a.
$$

Among the 36 residue pairs $(a,b)$, the counts with one through six distinct classes are $1,5,12,6,12,0$ for either $c$. Each input cell has $(p-2)/36+O(\sqrt p)$ elements. Expand both class indicators in powers of the sextic character and apply the Jacobi sum bound to the nonconstant terms, extending all characters by zero at zero. Mean coverage tends to $131/36=3.639$. For six independent marked curves the mean tends to $6(1-(5/6)^6)=3.991$, since each individual class probability tends to $1/6$ by Hasse's bound. Points on the same curve can still have different orders. [Jacobi sum magnitudes](https://kconrad.math.uconn.edu/blurbs/gradnumthy/Gauss-Jacobi-sums.pdf) · [Exhaustive verifier](check.rs)

## Six twists with points of infinite order

For $k=0,\ldots,5$ take $B_k=1593\cdot2^k$. Use these points in order.

| $k$ | 0 | 1 | 2 | 3 | 4 | 5 |
|---:|---:|---:|---:|---:|---:|---:|
| $x$ | 7 | 15 | −11 | −14 | 16 | −23 |
| $y$ | 44 | 81 | 71 | 100 | 172 | 197 |

Every point has infinite rational order. The tangent formula gives $x(2P)=(x^4-8B_kx)/(4y^2)$, nonintegral for all six. By Nagell–Lutz, a finite rational torsion point on this integral short Weierstrass model has integral coordinates. Infinite rational order places no lower bound on the order after reduction at an individual prime. The search tested $-2000\le B\le2000$ and $-41\le x\le6000$. The only starting coefficient meeting all six bounded tests was 1593. The Rust reproduction inspected 38,407 integer pairs and used a 1,024,008-byte temporary table. The online method stores the six integral points in 96 bytes. The one-time search is outside its clock. [Search and verifier](check.rs) · [Online implementation](bench.rs)

At a good split prime $p$ the number of distinct classes is the order of $2^{(p-1)/6}$ in the sixth roots of unity. To compute its frequency put $K=\mathbb Q(\sqrt{-3})$ and $L=K(\sqrt[6]{2})$. The prime 2 is inert in $K$ and $X^6-2$ is Eisenstein there. The extension $L/K$ is cyclic of degree six because $K$ contains the sixth roots of unity. At a split rational prime outside 2 and 3, the quotient of Frobenius applied to $\sqrt[6]{2}$ by $\sqrt[6]{2}$ reduces to $2^{(p-1)/6}$. Conjugate primes give inverse roots of equal order. Chebotarev gives conditional densities $1/6,1/6,1/3,1/3$ for orders $1,2,3,6$ among split rational primes. Bad primes dividing the coefficient or discriminant are excluded. Exhausting split primes through one million gave counts 6,485, 6,547, 13,071 and 13,128, respectively. The marked-point verifier also checked all 977,640 points in its open set over primes from 5 through 251. [Counting elliptic curves over finite fields](https://doi.org/10.1016/j.ffa.2014.09.008) · [Finite control](check.rs)

## Independent panel

The catalog and two randomized prefixes share the arithmetic, stage-one exponent, 80 stage-two comparisons, Edwards fallback, FLINT completion, and two A4 calls. The generator emits separate [public inputs](inputs.tsv) and [reference labels](labels.tsv). The audit verifies disjointness from the earlier panel. All 2,304 complete outputs agree with the labels. Each entry below gives the number of direct prefix successes and mean per-input median extraction / inclusive time in microseconds. Inclusive time adds reconstruction and A4. The direct Edwards column gives extraction / inclusive time.

| Bits | Six templates | Six random marked pairs | Six single parameters | Direct Edwards |
|---:|---:|---:|---:|---:|
| 48 | 11 of 48, 20.24 / 72.84 | 15 of 48, 20.49 / 72.71 | 11 of 48, 21.44 / 74.67 | 4.47 / 56.63 |
| 56 | 2 of 48, 32.15 / 81.78 | 0 of 48, 33.55 / 83.26 | 2 of 48, 32.69 / 82.64 | 12.26 / 62.23 |
| 60 | 3 of 48, 37.02 / 85.86 | 3 of 48, 36.93 / 86.19 | 3 of 48, 37.79 / 86.95 | 18.98 / 68.24 |

At least one factor admitted all six classes in 35 inputs. The templates split five of these, and ordinary random marks split one. This subgroup requires the reference labels. Across all inputs seven hits were exclusive to the templates and nine exclusive to the random-marked prefix. Giving the templates their sixteen successful splits for free and skipping the other 128 prefixes for free would improve pooled extraction over matched Edwards by at most 1.0960× on this panel. The measured prefix increases complete cost. All timings are from a single machine without verified exclusive access. [Summary](summary.txt) · [Data audit](summarize.py)

Compile bench.rs using the same FLINT, A4, GMP and YAFU object paths and scalar flags as the [wide benchmark](../../octahedral/wide/README.md). Its two subcommands are shown here. The final commands reproduce the exact mathematical checks and timing summary.

~~~sh
/tmp/catalog-bench panel inputs.tsv labels.tsv
/tmp/catalog-bench bench inputs.tsv
rustc --edition 2021 -O -C overflow-checks=yes -D warnings check.rs -o /tmp/catalog-check
/tmp/catalog-check
python3 summarize.py
~~~
