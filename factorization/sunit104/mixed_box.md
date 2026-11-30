# Combining the linear box with quarter-prefix SIQS rows

Across the sixteen archived inputs, **the combined matrix had zero square dependencies**. Adding the SIQS primes to the linear search retained the same 13 linear rows as the standalone calculation at 80 bits. It retained none at 120 bits. The early SIQS prefixes and these new rows were linearly independent together on every input. [Per-input ranks](mixed-box.tsv) · [Archived SIQS prefixes](../tifa104/cofactor.md) · [Standalone linear-box study](determinant.md)

| Eight inputs per width | SIQS rows and rank | Primitive linear rows | Linear rows surviving the private-prime test | Rank after adding survivors | Rank with all linear rows restored | Nullity |
|---|---:|---:|---:|---:|---:|---:|
| 80 bits | 6,658 | 174,768 | 13 | 6,671 | 181,426 | 0 |
| 120 bits | 27,407 | 174,768 | 0 | 27,407 | 202,175 | 0 |

Each input has its own prime columns. The table sums individual ranks. The SIQS rows come from the first quarter of recorded sieve halves, rounded up, with the selection threshold lowered by eight score units. For each linear row we use $1\le v\le4$, $0<|d|\le4096$, $\gcd(v,d)=1$ and $u=Nv+d$. The quadratic row identity is $x^2\equiv A Q\pmod N$; the linear row identity is $d^2\equiv ud\pmod N$. We use the same sign column and the same rational prime labels for both kinds of right-hand side. [Source identities and archive](../tifa104/cofactor-low8.txt.gz) · [Mixed oracle](mixed_box.py)

If a prime divides two numerators $Nv_i+d_i$, it divides $v_i d_j-v_j d_i$. Distinct primitive pairs with positive denominators have distinct rational slopes, so this determinant is nonzero and its absolute value is at most 32,768. A prime larger than 32,768 can occur in only one linear numerator and in none of the offsets. If it is also absent from the SIQS right-hand sides, an odd exponent at that prime forces the corresponding linear row to be omitted from every dependency. Different omitted rows each have a distinct such pivot, hence restoring them increases rank by one per row and preserves nullity.

For each archived SIQS residual we obtained its odd-exponent prime factors from the verified FLINT helper. To include primes with only even multiplicities as well, we divided by the squarefree kernel, took the exact square root, and factored that at-most-32-bit integer. For each $v$ a segmented pass stripped all prime powers through 32,768 and then all larger primes in the archived support. Each survivor’s square remainder, signed squarefree kernel and congruence were checked directly. The oracle also identifies every possible rescue independently by solving $d\equiv-Nv\pmod p$ at each large SIQS prime, then removing all small factors by gcds with their product. It checks the standalone eligible counts per input against the separate Rust results. [FLINT checker](../tifa104/cofactor_prime_oracle.c) · [Standalone observations](box-cases.tsv.gz)

A separate constructed example checks extraction when the union does contain a mixed dependency. For $N=667$, the quadratic identity $1335^2-2669N=2002$ and the linear row $u=693$, $v=1$, $d=26$ have the same signed prime parities. Their full right-hand sides multiply to $6006^2$. Since $1335\cdot26\equiv26\pmod{667}$ and $6006\equiv3\pmod{667}$, the two gcds recover 23 and 29. Each row alone has a nonzero parity vector.

The checker requires Python 3.10 or later and a 64-bit FLINT build. From the experiments directory, compile the word-factorization helper and compare stdout with the saved table. The oracle verifies the archived SHA-256 digest `66fc43b38c21ee14b96c5264131af29ffdab37edf891f8ea9d98a4093cd100eb` before reading any rows. The saved output digest is `0b76498929924b938519e6890dc194f0692bd1dd24766a3376e51deb109be958`.

~~~sh
cc -O2 -I"$FLINT/include" tifa104/cofactor_prime_oracle.c -L"$FLINT/lib" -lflint -o /tmp/sunit-mixed-primes
python3 -B sunit104/mixed_box.py /tmp/sunit-mixed-primes > /tmp/sunit-mixed-box.tsv
cmp /tmp/sunit-mixed-box.tsv sunit104/mixed-box.tsv
~~~
