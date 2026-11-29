# Third-period correctness check

Method 5 intersects the two existing periodic masks with a third mask of period $667=23\cdot29$. For a composite input that shares a prime divisor with 667, trial division returns a proper divisor directly. For inputs coprime to 667 the third mask retains every factor pair. If $n=pq$, the residue of $p+q$ has a unit-pair representation modulo 667. For the left progression $a=a_0+Wj$, the normalized table lookup starts at $a_0 W^{-1}$ and advances by one at each position. Both left strides are coprime to 667.

Run from the repository root using a C11 compiler with 128-bit integers.

```sh
cc -std=c11 -O3 -Wall -Wextra -Werror factorization/hyper104/ext_check.c -lm -o /tmp/hyper104-ext-check
/tmp/hyper104-ext-check factorization/results/hyper104-inputs.tsv
cc -std=c11 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=undefined factorization/hyper104/ext_check.c -lm -o /tmp/hyper104-ext-san
/tmp/hyper104-ext-san factorization/results/hyper104-inputs.tsv
```

The checker enumerates unit products modulo 667, 23, and 29 independently. Every 64-bit slice in both stride tables agrees with this enumeration. An independent restoring integer square root checked 149,020 positions across 2,769 raw scans. Their search outcomes and the known split offsets on labeled semiprimes agree with the implementation after accounting for direct small-divisor returns. For distinct primes $p<q$, any proper split at trace $a$ has to satisfy $a=p+q$, since the two factors multiply to $pq$. The endpoint cases include a positive split at normalized index zero after a periodic wrap and one beyond a complete 64-position block.

Both builds produced the same [raw results](../results/hyper104-ext-check.tsv). On 2,007 exhausted searches where the direct checker enumerated all candidates, method 4 required 7,912 square-root checks and method 5 required 1,978. These counts describe the correctness fixtures. Timed comparisons use the separately defined [holdout](ext_bench_protocol.md).
