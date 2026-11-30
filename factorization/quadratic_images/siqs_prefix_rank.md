# When SIQS rows first constrain the small-prime quadratic characters

On 80 balanced semiprimes of 72–128 bits, the first independent equation involving only the positive primes through 61 appeared at a median **95.86%** of the number of candidate rows needed for the first ordinary factor-producing square dependency. Before that first equation, the selected coordinates were compatible with every binary character pattern in the linear system. At the halfway point of **each complete recorded stream**, every input still had rank zero on these coordinates. The two percentages use different denominators. [Per-input ranks and positions](siqs_prefix_rank.tsv)

## What the rank measures

The trace consists of ordered offers $(u,q,a)$ satisfying $u^2-aq=kN$ and $\gcd(u,N)=1$. Thus for either prime factor $p$ of $N$, the product of the characters of the signed prime divisors of $aq$, with multiplicities, equals $+1$. Encode a negative character by a bit of one. Each candidate contributes one homogeneous binary equation with columns indexed by $-1$ and the actual positive primes of odd valuation. This calculation grants the complete factorization of every candidate's cofactor.

Let $E_t$ be the matrix of the first $t$ offered equations. Choose the target set $S$ of all positive primes through the cutoff, treating the sign and every other prime as unknown nuisance variables. The dimension of independent equations supported entirely on $S$ is

$$
d_t=\operatorname{rank}(E_t)-\operatorname{rank}(E_t[:,S^{\mathrm c}]).
$$

Indeed, projecting the row space onto the nuisance coordinates has that kernel dimension. A target assignment extends to some nuisance assignment exactly when it satisfies these $d_t$ equations, by binary linear duality. Unseen target primes have zero columns. In contrast, simply dropping the nuisance columns from each row gives the raw rank, which includes equations with an unknown right-hand side. The verifier computes $d_t$ independently a second way, eliminating nuisance columns first and retaining the actual target-only rows. It checks agreement after every offered row for every cutoff. Both known prime factors satisfy all 140,584 original equations when substituted after reconstruction.

## Prefix measurements

“Half” and “three quarters” use the full number of recorded offers for each input, rounding down. “Before split” ends exactly one offer before the archived earliest factor-producing dependency with arbitrary prime-parity matching. The full offers include the unused suffix of a last sieve batch. Checks of duplicate roots retain their original positions. A rank is a dimension over the binary field.

| Positive primes through | Median raw rank at half | Nonzero isolated rank at half | Nonzero at three quarters | Isolated rank just before split, median (range) | First nonzero isolated rank, median fraction of offers to split |
|---:|---:|---:|---:|---:|---:|
| 17 | 6 | 0/80 | 18/80 | 3 (0–5) | 98.43% |
| 31 | 8 | 0/80 | 22/80 | 5 (2–9) | 97.38% |
| 61 | 12 | 0/80 | 23/80 | 10 (3–15) | 95.86% |

The half-prefixes contained 117–2,706 candidates each (median 716), totaling 70,278. Their full ranks summed to 70,276. The nuisance ranks summed to exactly the same number for each cutoff, with equality on every input. One input had two ordinary linear dependencies in this prefix. Neither supplied an additional equation supported on the target coordinates. On the first input, $N=\mathtt{0x9d00c31e705daedddb}$, eliminating nuisance columns by decreasing index at offer 217 leaves the target primes 5, 7, 13, 43 and 53. Their characters multiply to $+1$ at both factors of $N$. The first factor-producing square dependency was at offer 244.

For the cutoff 61 every first equation arrived before that input's first ordinary split. The earliest and latest fractions were 80.34% and 99.15%. The third independent equation first arrived at a median 97.15% and the fifth at 97.84%. A hypothetical finish immediately after the first such equation, free of processing and recovery cost, would therefore save a median 4.14% of these candidate counts. The calculation excludes information from additional separately derived constraints, a different sieve, a larger target set or additional measurements of a candidate. It measures neither time nor surviving integer candidates. It gives no uniform bound outside this panel.

## Data and reproduction

The [archived native offers](siqs_offered_trace.txt.gz) are the original complete output of the [TIFA trace exporter](../tifa104/cofactor_trace.py) on the [frozen mixed panel](../tifa104/joint_holdout-inputs.tsv). Its 7,380,265 uncompressed bytes have SHA-256 `5aa58ffba49a54d8535440177a518fc1da70f2f6dc37a93d28ab78501f655654`, matching the [earlier trace report](../tifa104/cofactor.md). Context headers record the hexadecimal $N$, decimal multiplier, native large-prime switch, and actual decimal factor-base primes. Each batch header records the previous retained index and new offer count. Each following row contains signed hexadecimal $u,q,a$. The original [split ledger](../tifa104/cofactor-prefix.tsv) supplies the reference split indices.

From the repository root, run the following with Python 3.11 or newer. The [verifier](siqs_prefix_rank.py) parses the capture, reconstructs signed rows, fully trial-factors every distinct external residual (at most 35 bits), checks the character equations and recomputes every entry of the released table. Independent FLINT parity labels on the same capture gave identical stage ranks.

```sh
python3 -B factorization/quadratic_images/siqs_prefix_rank.py
```

The per-input table contains one row for every input and cutoff. At each stage it gives the offer index, full, nuisance and raw ranks, and the resulting isolated dimension. The last three columns give first offer indices for ranks one, three and five. The marker NA means that the entire stream ended below that rank. The TSV SHA-256 is `3e86bbcc261706bcb0ba6c3b94f847f700b759affe264b7ae04392a9fed0c65b`.
