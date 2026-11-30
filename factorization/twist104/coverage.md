# Jacobi-selected starting points on a fixed Montgomery curve

On 66 public balanced semiprimes of 72–104 bits, a free selector allowed to choose the most favorable second integer coordinate from $x=3,\dots,31$ after $x=2$ found **0 of 66** factors at $B_1=64$ and **1 of 66** at $B_1=128$. On a separate public panel of 132 products the same oracle found 0 and 1, respectively. The actual first-opposite-Jacobi policy found zero factors on both panels at both bounds. Each front end used the ordinary stage-two search with $D=30$, $i=2,\dots,51$ and $j\in\{1,7,11,13\}$. [Per-input selected starts, factors and fallback times](coverage_policies.tsv) · [All diagnostic point attempts](coverage_candidates.tsv) · [Independent native audit on both panels](coverage_native.tsv)

| Policy after $A=5,x=2$ | Diagnostic $B_1=64$ | Diagnostic $B_1=128$ | Fresh $B_1=64$ | Fresh $B_1=128$ |
|---|---:|---:|---:|---:|
| Fixed $x=3$, or first opposite-Jacobi $x$, or first same-Jacobi $x$ | 0/66 | 0/66 | 0/132 | 0/132 |
| Fresh curve $A=9,x=2$ | 0/66 | 0/66 | 0/132 | 0/132 |
| Fixed $x=-24/5$ | 0/66 | 0/66 | 0/132 | 0/132 |
| Rational point from the residue table | 0/66 | 1/66 | 0/132 | 0/132 |
| Rational list $(-24/5,-3)$, optionally followed by $-2$ | 0/66 | 1/66 | 0/132 | 0/132 |
| Integer list $(3,4)$, optionally followed by 5 | 0/66 | 1/66 | 0/132 | 0/132 |
| Free optimum over integer coordinates 3 through 31 | 0/66 | 1/66 | 0/132 | 1/132 |

At $B_1=128$ the diagnostic hit was the same 86-bit modulus for all successful policies. Seven positive integer starts $4,9,11,22,23,25,26$ and the rational start $-3$ found the factor 6,181,921,368,631. After stage one each has order 359 modulo this factor, and $359=12\cdot30-1$ gives an ordinary stage-two collision. The first opposite-Jacobi integer start of that modulus was 6. On the fresh panel the sole successful point was $A=5,x=18$. All other reported probe outcomes were misses. [Native diagnostic events](service_diagnostic_points.tsv) · [Native fresh events](service_points.tsv)

For the 66 diagnostic inputs, the direct classical MPQS reference cost 15,250.290 microseconds in total using the median of six existing runs per input. On the 65 misses of the optimal $B_1=128$ policy it cost 15,078.456 microseconds. Giving the front end, its choice of $x$, and all successful factorizations zero cost still yields only **1.011396×** the speed of the fixed direct reference on this panel. At $B_1=64$ every input needs the fallback. This is a finite-panel ceiling under the specified fallback. Other curves, bounds, point families, and input distributions can change it. [Cost calculation by seed and policy](coverage_summary.tsv) · [First-seed raw clocks](../results/allrelations104-prefix-raw.tsv) · [Second-seed raw clocks](../results/allrelations104-prefix-replication-raw.tsv)

## What the Jacobi symbol determines

Put $f_A(x)=x^3+Ax^2+x$. For a reduced rational start $x=a/d$ with unit denominator, the Legendre character of $f_A(x)$ equals that of $d\,a(a^2+Aad+d^2)$, since the two representatives differ by the fourth power of $d$. At a good prime $p$ and a nonzero $f_A(x)$ the two signs place $x$ on the Montgomery curve or its quadratic twist. For $N=pq$ with distinct odd primes, let $s_p,s_q$ be the sign changes from $f_A(2)$ to $f_A(x)$. Multiplicativity gives $(f_A(2)f_A(x)\mid N)=s_p s_q$. Consequently Jacobi $-1$ forces a twist change at exactly one prime, whereas Jacobi $+1$ permits zero or two. All inputs met the good-prime and unit conditions here. [Local curve and point-order certificates](local_orders.tsv)

On the diagnostic panel the first opposite-Jacobi integer start changed sides at exactly one prime in 66 of 66 cases. For the first same-Jacobi start, 42 changed zero sides and 24 changed both. The residue-table policy tests the square classes of $f_5(2)f_5(x)$ for $x=-24/5,-3,-2$, respectively $-1,2,3$, taking the first with Jacobi $-1$ or defaulting to $-24/5$. Knowing which side changes supplies no point-order divisibility condition for stage one or a stage-two collision. [Rational point certificates](local_rational.tsv) · [Selectors and exact divisibility tests](coverage.py)

## Local group orders, simultaneous events and actual factors

For a certified point of order $h$ let $t=h/\gcd(h,M)$ with $M=\operatorname{lcm}(1,\dots,B_1)$. At stage one, $Z=0$ exactly for $t=1$; $X=0$ requires $t=2$ with the point's half-order equal to the distinguished $(0,0)$ two-torsion. The same test on $30M$ handles the stride. After normalization, a finite baby/giant pair collides exactly when $t$ divides $30i-j$ or $30i+j$. The verification distinguishes a local hit from a proper gcd over the product. It models a globally exceptional stage-one endpoint, the stride checks, normalization of baby and giant denominators, eight-giant collision blocks, and recovery by individual entries on saturation. For each of the 4,488 diagnostic attempts, this order prediction agreed with independent projective Kummer arithmetic over the full modulus. None of these diagnostic attempts produced events at both primes. [Local attempt evidence](coverage_candidates.tsv) · [Integer-ring calculation](coverage.py)

As a separate test of the rare simultaneous cases, 3,969 small synthetic curve/product configurations were tested against independent direct gcds. For example, modulo $59\cdot67$, the point $A=5,x=2$ has local order 14 at each prime. With $M=6$ the ordinary collision test saturates and yields no split. Modulo $13\cdot23$ with $M=1$, the same starting point has local orders 16 and 28. The denominator product saturates but individual denominators yield the factor 13. On the two public panels the native C event code and returned divisor were checked for all 13,464 attempts. The independently computed $[M]P$ and $[30M]P$ also agreed projectively at both prime factors in every recorded attempt. [Small simultaneous-event tests](coverage_check.py) · [Native event and endpoint checker](coverage_native_check.py) · [Native comparison ledger](coverage_native.tsv)

Run from the repository root after regenerating the local order and native event tables.

```sh
s=factorization/twist104
d=factorization/results
python3 -B "$s/coverage.py" "$d/adic104-bench-inputs.tsv" "$s/local_orders.tsv" "$s/local_rational.tsv" \
  "$d/allrelations104-prefix-raw.tsv" "$d/allrelations104-prefix-replication-raw.tsv" \
  "$s/coverage_candidates.tsv" "$s/coverage_policies.tsv" "$s/coverage_summary.tsv"
python3 -B "$s/coverage_check.py"
python3 -B "$s/coverage_native_check.py" "$s/coverage_candidates.tsv" "$s/service_diagnostic_points.tsv" \
  "$s/service_points.tsv" "$s/coverage_native.tsv"
```
