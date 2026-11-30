# Equal quadratic fields in a bounded integer pencil

For 24 distinct semiprimes of 72–104 bits, no two members of the selected pencil with different integral slopes in $[-2048,2048]$ defined the same quadratic field. This exhausts 201,375,744 unordered pairs. A matching pair anywhere in these boxes would have yielded a factor by the coefficient-height bound. The experiment measures existence in a finite search space. It supplies neither a global impossibility result nor a speed comparison.

## Setup and factor extraction

The input to the Rust program is the decimal modulus $N$. Starting with $m$ the nearest integer to $\sqrt N$, it reproduces the reduced basis $F,G$ of the existing polynomial selection, with its original orientation convention. The source inputs are the first 12 primary cases and the 12 stratified replication cases. No factor labels enter the construction, slope selection or square tests. [Basis construction](pencil.py) · [Primary input](oracle-1-summary.tsv) · [Replication input](replication.tsv)

Write $F_t=F+tG$, $D_t=\operatorname{disc}(F_t)=D_0+Jt+D_gt^2$ and $R=\operatorname{Res}(F,G)$. This basis has $|R|=N$. Retain only irreducible quadratic forms. For two distinct integer slopes $s,t$ let

$$
J_{st}=2D_0+(s+t)J+2stD_g.
$$

Direct expansion gives $J_{st}^2-4D_sD_t=16(s-t)^2R$. If $D_sD_t=Y^2$, put $X_\pm=(J_{st}\pm2Y)/4$. Discriminant parity makes these integers and their product is $(s-t)^2R$. Take both $\gcd(N,X_\pm)$. The coefficient-height theorem guarantees that both gcds are proper when $2\|F_s\|_2\|F_t\|_2<N$. Since $\|F_t\|_2^2$ is a convex quadratic in $t$, $2\max(\|F_{-2048}\|_2^2,\|F_{2048}\|_2^2)<N$ suffices for all pairs in the box. This last inequality held for all 24 inputs. [Discriminant identity and proof of the height bound](alignment.md)

The fixed-anchor guarantee extends further than the tested box. Put $a=\langle F,F\rangle$, $b=\langle F,G\rangle$ and $c=\langle G,G\rangle$. For $s=0$, the height bound holds for every $|t|\le T$ whenever $4a(a+2|b|T+cT^2)<N^2$. The smallest maximum such integer $T$ among the 24 inputs is 24,468,520,692. The measured square-class search stopped at 2,048.

## Filters and exact checks

The anchor search compares each nonzero slope with zero. After checking the signs, it requires $D_0D_t$ to be a square or zero modulo each of $3,5,11,13,17,19,23,31$. For an odd prime $r\nmid D_0D_gR$, the exact fraction passing the single-prime filter is

$$
\frac{r+1+\chi_r(R)-\chi_r(D_0D_g)}{2r},
$$

where $\chi_r$ is the Legendre symbol extended by zero. The quadratic $D_0D_t$ has discriminant $16D_0^2R$, so its zero count is $1+\chi_r(R)$. The sum of its quadratic characters is $-\chi_r(D_0D_g)$. To see this, complete the square and use $\sum_u\chi_r(u^2-k)=-1$ for nonzero $k$, obtained by counting the $r-1$ solutions to $(u-v)(u+v)=k$. Combining the zero count with the character sum gives the formula.

The all-pairs search groups the discriminants by sign, parity of their 2-adic valuation and odd part modulo 8. For each of the same eight odd primes $r$, it also records the parity of $v_r(|D_t|)$ and the Legendre symbol of the unit $|D_t|/r^{v_r(|D_t|)}$. A rational square quotient preserves all these invariants, including when $r$ divides one discriminant to a positive even power and is absent from the other. Hence every exact match lies in a common group.

Both searches resolve the remaining candidates exactly. With equal signs and $h=\gcd(|D_s|,|D_t|)$ the integers $|D_s|/h$ and $|D_t|/h$ are coprime. Their product is a square exactly when each is a square. Two integer square roots therefore determine $Y$ without forming the potentially overflowing product $D_sD_t$.

| Search | Eligible comparisons | After local checks | Equal fields | Proper factorizations |
|---|---:|---:|---:|---:|
| Zero slope against each nonzero slope | 98,304 | 80 | 0 | 0 |
| All unordered pairs, including zero slope | 201,375,744 | 135,317 | 0 | 0 |

The all-pairs row contains the fixed-anchor comparisons. Its stronger local checks explain why the two survivor counts cannot be subtracted to obtain a count for non-anchor pairs. All 4,097 slopes were eligible on each input. Opposite signs excluded 90,051 anchor comparisons. [Anchor counts by modulus](rotation-counts.tsv) · [Pair counts by modulus](rotation-pairs.tsv)

The projective member at infinity is $G$. A separate direct integer-square-root check compared $G$ with each of the 4,097 finite members on each modulus. All 98,328 products failed the square test. These comparisons are additional to the table.

## Independent arithmetic checks

An arbitrary-precision Python check recomputed the primary basis, tested all 98,304 anchor discriminant products by direct integer square root and verified the local density formula on all 161 good prime–pencil combinations. For the all-pairs check it grouped by sign and local square classes using the disjoint prime set $37,41,43,47,53,59,61,67,71,73,79$. The 69,111 surviving products were checked directly by integer square root. It found zero matches and reproduced the Rust per-modulus group counts when given the Rust signature primes.

For a positive control the program uses $N=143$, $F=x^2+4x+1$, $G=2x^2-4x-5$. Slopes 0 and 1 have discriminants 12 and 48, giving $Y=24$ and $J_{01}=4$. The normalized factors $X_-=-11$ and $X_+=13$ give gcds 11 and 13. The same binary compares keyed and unfiltered all-pairs counts at $|t|\le64$ on both this pencil and the globally aligned $N=85$ example. These two constructed witnesses are excluded from the 24-input results.

## Reproduction

Run from this directory with a Rust compiler supporting integer square roots. The program uses a single thread, integer arithmetic, no crates and no explicit SIMD. The command below also disables LLVM loop and SLP vectorization. Arithmetic uses checked signed 128-bit intermediates in this build. Inputs must be odd, between 3 and $2^{104}-1$, with each reduced-basis coefficient at most $2^{50}$ in absolute value. All 24 moduli satisfy these constraints. [Rust source](rotation.rs)

```sh
rustc --edition=2024 -O -C overflow-checks=yes -C target-cpu=generic \
  -C no-vectorize-loops -C no-vectorize-slp rotation.rs -o /tmp/rotation
/tmp/rotation --witness
awk -F '\t' 'FNR > 1 {print $5}' oracle-1-summary.tsv replication.tsv > /tmp/rotation-moduli
/tmp/rotation < /tmp/rotation-moduli | diff rotation-counts.tsv -
/tmp/rotation --pairs < /tmp/rotation-moduli | diff rotation-pairs.tsv -
```

The minimum guaranteed radius and the separate infinity check can be reproduced with the existing Python basis and arbitrary-precision integer square roots.

```python
from math import isqrt
from pathlib import Path
from pencil import basis, inner

def discriminant(f):
    c, b, a = f
    return b*b - 4*a*c

radii, comparisons, matches = [], 0, 0
for n in map(int, Path("/tmp/rotation-moduli").read_text().split()):
    _, f, g = basis(n)
    a, b, c = inner(f, f), abs(inner(f, g)), inner(g, g)
    within = lambda t: 4*a*(a + 2*b*t + c*t*t) < n*n
    low, high = 0, n
    while high - low > 1:
        t = (low + high) // 2
        if within(t):
            low = t
        else:
            high = t
    assert within(low) and not within(low+1)
    radii.append(low)
    dg = discriminant(g)
    for t in range(-2048, 2049):
        h = [x + t*y for x, y in zip(f, g)]
        product = dg * discriminant(h)
        comparisons += 1
        matches += product >= 0 and isqrt(product)**2 == product
assert (min(radii), comparisons, matches) == (24468520692, 98328, 0)
```
