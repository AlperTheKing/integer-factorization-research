# Fixed-index alignment in equal-A SIQS polynomials

The rank-1 native traces for 66 published 72–104-bit semiprimes contain 4,353 polynomials in 624 groups with equal input, multiplier, leading coefficient, window, displacement and eligible ordinary prime list. Of these groups, 613 contain multiple polynomials, with at most eight in one group. **None of the 14,103 within-group polynomial pairs had identical marked positions at every ordinary prime.** Reuse is possible prime by prime, especially at small primes. [Native trace definition and public panels](../multimult104/trace.md) · [Counting code](alignment.py)

## Which rows mark the same positions?

For an odd ordinary prime $r$ with $r\nmid AkN$ and $s^2\equiv kN\pmod r$, the reconstructed polynomial satisfies $AQ_B(x)=(Ax+B)^2-kN$. In physical coordinates $i=x+d$, its two distinct root residues are
$$R_B=\left\{d+A^{-1}(s-B),\ d+A^{-1}(-s-B)\right\}\pmod r.$$

For the same $A$ and displacement $d$, $R_{B'}$ is a translate of $R_B$. A nonzero translation in the additive group of $\mathbb F_r$ has orbits of size $r$ and cannot preserve a two-element subset for odd $r$. Thus **both progressions agree exactly when $B'\equiv B\pmod r$**. Exactly one progression agrees when $B'-B\equiv 2s$ or $-2s\pmod r$. Otherwise the sets are disjoint. Negating $B$ generally reflects the grid about $d$, which moves the physical indices. With different displacements the same-pair criterion is $B'-Ad'\equiv B-Ad\pmod r$. In every measured group the window length was at least every eligible $r$, so a full period was visible.

## How much alignment occurred?

For each prime we counted the marked physical positions in the recorded finite window. The independent column counts each polynomial separately. The same-pair column charges each distinct pair of progressions once per group and prime. The last column also merges individual progressions that occur in different pairs. Contributions from different primes are counted separately throughout.

| Rank-1 ordinary primes | Independent marks | Marks after merging identical pairs | Marks after merging individual progressions | Independent / last |
|---|---:|---:|---:|---:|
| 3–31 | 23,297,617 | 13,356,638 | 9,376,165 | 2.485 |
| 37 and above | 11,895,539 | 11,576,110 | 11,276,114 | 1.055 |
| All eligible | 35,193,156 | 24,932,748 | 20,652,279 | 1.704 |

The smallest primes contribute 95.74% of the reduction in mark count. Among 90,519 combinations of a prime and a multi-polynomial group, just 39 shared the full two-root pattern across **every** member. Only one of 86,782 combinations at $r\ge37$ did so. The other three multiplier ranks on the same 66 inputs gave independent/merged ratios from 1.567 to 1.613 for all primes and 1.053 to 1.057 for $r\ge37$.

These counts treat a reused spatial mark as free in each additional polynomial. A score buffer still needs the contribution at each destination, and prime-dependent group memberships must be handled. The pinned native kernels already combine small-prime contributions in a periodic buffer before populating the sieve. The 3–31 reporting band is a descriptive cutoff. The native tiny-prime selection is determined separately by its parameters. No run time or overall factorization gain was inferred from these counts. [Native small-kernel sieve](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/kmpqs/kmpqs1.c#L1225) · [Native large-kernel sieve](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/kmpqs/kmpqs3.c#L1360)

## Reproduction

Use the two native rank files from the published exporter. The checker takes the ordinary factor-base boundary from each polynomial's `D` record. It excludes 2 and primes dividing $AkN$, which have different root or scoring rules. The native trajectory ends at a split, exhaustion or the existing 128-polynomial cap. The direct checks compare every physical position of selected complete windows with integer evaluation of $Q_B$ modulo $r$, including the largest ordinary prime. For rank 1 these checks covered 30,720 polynomial/prime/position triples on seed 105211 and 24,576 on seed 105223. [Export instructions](../multimult104/trace.md)

~~~sh
python3 -B factorization/period104/alignment.py "$TRACE_DIR" --rank 1 --check
~~~

Changing the rank to 2, 3 or 4 reproduces the other trajectories.
