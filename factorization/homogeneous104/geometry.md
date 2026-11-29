# Primitive integer pairs for homogeneous MPQS

The two public panels contain 3,123,880 physical positions in the first four native polynomials, at denominators $v=1,\ldots,16$. Exactly 2,209,153 pairs satisfy $\gcd(u,v)=1$. Both the search order and the cost include the skipped positions. For $v=1$, every one of the 924,672 positions gives the identical cofactor and prime exponents as the previously verified unrestricted affine trace. [Primary counts](geometry_primary.tsv) · [Replication counts](geometry_replication.tsv) · [Prior affine collector](../allrelations104/trace.md)

Given the original signed coefficients $A,B,C$ with $AC=B^2-kn$, define $Y=Au+Bv$ and $Q=Au^2+2Buv+Cv^2$. Then $Y^2-knv^2=AQ$. Each emitted row records the prime factorization of the part of $|Q|$ external to the full native factor base. A square dependency uses the exponents of **signed $AQ$**, including those of $A$. There is no extra factor $v$ on the right side modulo $n$. [Collector](collector.c)

At $v=1$ the native interval uses $u=i-\mathrm{disp}$ for $0\le i<L$. For $v\ge2$, take $h=\lfloor\sqrt{kn}\rfloor$ and $w=\max(1,\lfloor L/(2v)\rfloor)$. For each sign, the start is $\lfloor v(\pm h-B)/A\rfloor-\lfloor w/2\rfloor$, followed by $w$ consecutive integers. Visit the negative-root band first, merging touching or overlapping intervals. Floor division applies also to negative numerators. The definition places its integer approximation to the square root before multiplication by $v$. The native and Python versions use the same integer geometry. [Shared native API](geometry.h) · [Python coordinate specification](geometry.py)

All native factor-base divisors are removed, including multiplier primes and the full leading-coefficient pool. When $p\nmid v$, the homogeneous roots modulo $p$ equal $v$ times the affine roots. When $p\mid v$, every $u$ is a root if $p\mid A$ and only $u=0\pmod p$ is a root otherwise. Every external atom is certified prime. Complete multiplicities are checked by exact division.

| Public seed | Charged slots | Primitive rows | $v=1$ rows | Negative primitive $Q$ | Entire $|Q|$ factored independently by PARI |
|---|---:|---:|---:|---:|---:|
| 105211 | 1,560,208 | 1,103,355 | 461,824 | 651,279 | 6,309 |
| 105223 | 1,563,672 | 1,105,798 | 462,848 | 657,831 | 6,313 |

The separate checker reconstructs all slots, checks every gcd decision and square identity, and verifies that each reported external product divides $|Q|$ with only base factors remaining. PARI independently completely factored 12,622 predetermined primitive values and proved each prime. Two synthetic inputs additionally exercise overlapping bands, signed coordinates, odd widths and the case $p\mid\gcd(A,v)$. Direct PARI factorization agrees on all 232 primitive fixture rows. The primary stream's SHA-256 is `83b0baf30cecd02483d09e81f4456e35ba671944f17d81cea108572c6a27cf32`. The replication hash is `bda10b8499bf26bd9db83d23a375142475641aeeaa309a6a9ef6860c0953c392`. [Checker](geometry_check.py)

## Stream and reproduction

Each input starts with its native `I` header and includes the first four rank-1 `P` headers. Each denominator starts with `V v slots number_of_bands start₁ length₁ [start₂ length₂]`. For each primitive slot the row is `H slot u [prime exponent ...]`. The slot number starts at zero per denominator and includes the skipped positions. An empty factor suffix denotes a smooth value. `C v slots primitive_rows` closes the denominator and `Z 2` closes the known input. The collector reads the native rank streams from the [ranked MPQS experiment](../multimult104/trace.md).

```sh
cd factorization/homogeneous104
python3 -B collector_build.py "$BUILD" "$FLINT_PREFIX" "$GMP_PREFIX"
"$BUILD/collector" < "$RANK1_NATIVE_TRACE" > "$BUILD/stream.txt"
python3 -B geometry_check.py "$LIBPARI" "$BUILD/stream.txt" "$RANK1_AFFINE_U4" --fixtures "$BUILD/collector"
```
