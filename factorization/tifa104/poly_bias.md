# Which SIQS polynomial choices change small-prime divisibility?

At a fixed multiplier \(k\) and leading coefficient \(A\), changing \(B\) cannot change the local divisibility probabilities of the reduced SIQS polynomial, even jointly at finitely many primes. It changes where the divisible values fall in a finite interval. We evaluated that finite-interval effect on 467 native sieve halves. In 111 pairs of complete polynomials with the same \(k,A\), selecting the one with greater capped small-prime content produced **416** fully smooth native score survivors. Always selecting the earlier polynomial gave **433**, and selecting the one with less predicted small-prime content gave **443**. These counts concern the sampled polynomials, the specified score and native survivors. [Per-input counts](poly_bias.tsv) · [Physical sieve capture](cofactor_window.py)

## Local law

Write \(K=kN\), \(B^2-AC=K\), and let the reduced value at native sieve index \(x\) be

\[
F(x)=A(\delta x)^2+2B\delta x+C=\frac{(\delta Ax+B)^2-K}{A}.
\]

Here \(\delta=1\) or 2. In the doubled-coordinate case \(A,B\) are odd. The construction uses squarefree odd \(A\) consisting of split primes coprime to \(K\). Every captured polynomial satisfied these hypotheses. Standard SIQS uses the known factor \(A\); the candidate to be tested for smoothness is the reduced value \(F\). [FLINT's SIQS specification](https://flintlib.org/doc/qsieve/index.html)

- **Odd \(p\nmid A\).** The affine map \(x\mapsto\delta Ax+B\) permutes residues modulo every \(p^e\). Thus \(p^e\mid F(x)\) has precisely as many solutions as \(y^2\equiv K\pmod{p^e}\). This includes ramified primes. At an unramified split prime there are two simple roots at every power, and at an inert prime there are none. If \(v_p(K)=1\) there is a single root mod \(p\) and none mod \(p^2\).
- **Odd \(p\mid A\).** The reduction of \(F\) mod \(p\) is the affine permutation \(2\delta Bx+C\). Its derivative is a unit everywhere modulo \(p\). Any preimage of any residue mod \(p^j\) therefore lifts uniquely to a preimage of each possible next digit. Hence \(F\) permutes residues mod \(p^e\), and there is exactly one root at every power.
- **At 2.** For \(\delta=1\), the affine map permutes all residues because \(A\) is odd. For \(\delta=2\) it sends a uniform \(x\bmod 2^e\) to a uniform *odd* residue, each odd residue having two preimages. Both laws are independent of the particular odd \(A\) and permissible \(B\).
- **Joint valuations.** Over a complete period divisible by all the specified prime powers, the Chinese remainder theorem gives the product of the individual prime probabilities. At fixed \(A\), the full distribution of any finitely capped vector of valuations is consequently unchanged across \(B\).

The expected \(p\)-valuation is the sum of the tail probabilities over \(e\ge1\). It is \(2/(p-1)\) for a split odd prime outside \(A\), and \(1/(p-1)\) when that prime divides \(A\). Thus the entire coefficient-dependent part of the mean small-prime log content of the *reduced* polynomial is the penalty

\[
-\!\sum_{p\mid A,\ p\ \mathrm{scored}}\frac{\log_2 p}{p-1}.
\]

All other terms depend on \(K\), the coordinate convention and the chosen prime set. Multiplying back by the known factor \(A\) would add its known valuations to the score and would score a different integer. For two allowed coefficient choices of comparable magnitude, placing larger split primes in \(A\) can reduce the penalty. On each of the eight recorded 120-bit inputs, the two actual \(A\) values differed by at most **0.00136 bits per reduced value** in their complete-period penalty over all their prime divisors. Each 80-bit prefix contained just one \(A\), so it supplies no between-coefficient comparison. This exact mean does not determine the chance of a fully smooth value of a given size.

## Finite intervals and measured yields

For a modulus \(m=p^e\), fix the set \(R_m\) of roots of \(F\) mod \(m\). In \([L,L+H)\), each root class occurs either \(\lfloor H/m\rfloor\) or \(\lceil H/m\rceil\) times. Its count differs from its period mean \(H/m\) by at most one. The absolute error of the total is at most \(\#R_m\). For equal lengths and equal root counts, shifting between two root sets changes the total by at most \(\#R_m\). This is additive per prime power; by itself it gives no bound on rare complete-smooth events.

The diagnostic enumerated every residue mod \(p^e\) for \(p\le31\) and \(p^e\le256\) at each recorded polynomial, and checked the complete-period root count against the local formulas. For every prime of \(A\), including primes larger than 1,000, it also checked the root mod \(p\) and all its lifts mod \(p^2\). It then counted the low-prime contribution on the actual positive and negative integer ranges. The largest deviation between this mean on a half and on a full period was **0.00335 bits/value at 80 bits** and **0.00089 bits/value at 120 bits**. The result is specific to the finite prime and exponent range. [Verification and score definition](poly_bias.py)

| Width | Native halves | Distinct polynomials | Consecutive pairs within a fixed \(A\) | Fully smooth survivors, earlier polynomial | Higher score | Lower score |
|---:|---:|---:|---:|---:|---:|---:|
| 80 | 75 | 39 | 15 | 123 | 117 | 124 |
| 120 | 392 | 198 | 96 | 310 | 299 | 319 |

Each comparison paired consecutive, previously unpaired polynomials with equal lengths and both signs fully recorded, within one native \((N,k,A)\) family. The score summed exact occurrences of all the capped prime-power divisibilities over the two halves, weighted by \(\log_2p\). The implementation compares these scores exactly through the product of prime powers after cancelling common terms. It independently stripped the complete native factor base from each actual threshold survivor's reduced value to count the fully smooth ones. The outcome excludes partial relations and smooth positions that the native threshold never offered. These are fixed-prefix retrospective comparisons on eight inputs at each width.

## Remaining choices

Changing \(k\) really can exchange split, inert and ramified primes and change the 2-adic contribution. Small-norm size and the cost of larger \(k\) also matter. The earlier MPQS study compared a classical zero-moment multiplier score and a positive moment against stock. The incremental advantage of the positive moment over the classical score on balanced inputs was unresolved on replication. This earlier study used a different implementation. The classical multiplier idea predates both experiments. [Prior MPQS experiments](../lp104/README.md) · [Pomerance on QS multipliers](https://math.dartmouth.edu/~carlp/PDF/paper52.pdf) · [Murphy and Brent on polynomial root properties](https://maths-people.anu.edu.au/brent/pub/pub178.html)

Changing \(A\) also affects real polynomial sizes, the number of different \(B\)'s obtained per setup, and overlap among relations. Different finite intervals and larger primes can affect actual smooth hits. Earlier tests estimated polynomial magnitude per block and adjusted individual candidate scores for small-prime powers; both changed the work distribution without accelerating the complete tested service. The present study instead asks if the entire polynomial can be ranked *before* marking. Changing \(B\) alone supplies no complete-period root-density signal for that decision. [Block magnitude results](magnitude.md) · [Small-prime valuation corrections](valuation.md)

To reproduce the table, run the physical-sieve capture for its eight 80- and eight 120-bit inputs and supply its original output directory. The script reads `halves.tsv`, `candidates.tsv.gz` and `stock.txt` and writes to a fresh path. No timings enter the comparison.

~~~sh
python3 -B poly_bias.py "$CAPTURE" "$OUT/poly_bias.tsv"
~~~
