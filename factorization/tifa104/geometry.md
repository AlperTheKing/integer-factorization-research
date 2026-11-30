# Choosing a SIQS sieve half from its polynomial values

On 4,785 fully generated positive/negative half pairs, the half with the smaller mean squared polynomial value contained **11,354 fully smooth score survivors**. Always choosing the positive half gave **11,459**. The size-based choice yielded 0.92% fewer. Both choices covered 60,183,720 positions. Polynomial size gave little directional signal on this panel. [Full counts](geometry.tsv) · [Development moduli](../reference104/replication-inputs.tsv)

| Count in one half per polynomial | Always positive | Always negative | Smaller mean squared value | Per-pair maximum with hindsight |
|---|---:|---:|---:|---:|
| Score survivors | 63,859 | 63,627 | 63,702 | 73,411 |
| Fully factor-base smooth | 11,459 | 11,397 | 11,354 | 15,179 |
| Remaining cofactor 2–15,000,000 | 51,320 | 51,144 | 51,302 | 60,010 |

The predictor compares the exact integer sums of \(Q(x)^2\) for both halves. It chose the negative half 2,426 times and resolves ties in favor of the positive half. Each hindsight column total takes the larger count of the two halves for that particular row of the table. This grants advance knowledge of both realized yields. The oracle for fully smooth survivors gains 32.46% over always positive for the cost of filling one half per pair under that idealization. A real collector must also process other halves, initialize polynomials, combine compatible residuals and solve for factors.

## Why the directional size signal is small

For TIFA's input coordinate \(x\), write \(Q(x)=ad^2x^2+2bdx+c\) with \(d=2\) in the `q2` branch and \(d=1\) otherwise. The positive half uses \(x=i\) and the negative uses \(x=-1-i\) for \(0\le i<H\). Completing the square gives

\[
Q(-1-i)=Q(i+\delta),\qquad \delta=1-\frac{2b}{ad}.
\]

For every threshold \(T\ge0\), the real set \(\{x:|Q(x)|\le T\}\) is the union of at most two intervals. Let \(m\) be the nearest integer to \(\delta\). Shifting the length-\(H\) grid by \(m\) changes a count by at most \(|m|\), by cancellation of its common positions. A further shift of magnitude less than one changes the count in an individual interval by at most one. Both discrete interval endpoints move in the same direction by at most one, including after clipping to the index range. Thus the two counts differ by at most \(|m|+2\mathbf1_{\delta\ne m}\). Integrating the indicator bound over the level sets gives the same bound for the sum of any monotone decreasing size-only weight \(0\le w(|Q|)\le1\). Divisibility is an arithmetic property, so this last step applies to size-based models of smoothness.

The 9,630 half fills had widths 9,750–16,500. The median absolute displacement was 0.608 positions and the maximum 3.980 rounded upward. Over the paired polynomials the bound was at most six positions, or at most 0.0572 percentage points of a half. All native score bytes came from the released scalar TIFA 0.5.1 sieve. The diagnostic checked every high-bit survivor, including any remaining tail of the last generated chunk. It independently stripped the full factor-base part of \(|Q|\) by repeated gcds with the factor-base product. A small residual can give a relation only under further conditions such as a compatible earlier candidate. The table counts candidate opportunities before deduplication, pairing or Gaussian elimination. [Instrumentation](geometry.c) · [Exact predictor and aggregation](geometry.py)

## Within-half variation

In both halves combined, the band \(5H/8\le i<6H/8\) occupied **15,044,518 / 120,367,440 positions** (12.50%). It contained **5,004 / 22,856** fully smooth survivors (21.89%, or 1.75 times the overall density), **10,633 / 102,464** small residual survivors (10.38%) and **15,658 / 127,486** total score survivors (12.28%). These counts quantify a position-dependent signal. They do not price the extra polynomials or establish a factorization speedup. Earlier work on the Kleinjung kernel measured complete root-window schedules, including their additional polynomial initializations. [Window experiment](../window104/README.md)

## Reproduction

The diagnostic observes the stock serial factorizer. All 132 final factor pairs passed independent comparison with the certified labels, with zero fallbacks. Of its 9,630 generated halves, 60 were unmatched final positive halves and were excluded from paired yield and band counts. Run from the project root with a fresh output directory. Per-half counts and coefficients remain in `observations.txt` in that directory.

```sh
python3 -B factorization/tifa104/geometry.py "$TIFA_BUILD" "$GEOM_BUILD" \
  "$GMP" "$FLINT" "$MPFR" factorization/reference104/replication-inputs.tsv \
  > /tmp/tifa-geometry.tsv
```
