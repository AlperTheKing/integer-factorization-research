# Classical order-test controls for the 48 one-sided collisions

On the 132 previously generated balanced products of 72–104 bits, classical two-stage Pollard p−1 at base 2 recovered 10 of the 48 dictionary hits at $B_1=1024$, $B_2=16384$, and 25 at $B_2=1048576$. With no upper limit on the single second-stage prime, 46 of the 48 are reachable at that base. The remaining two have composite residual orders at **all five fixed bases**. When given the ratio of the first colliding labels as its base, ordinary stage one with the full even exponent returns the same factor on **all 48**. Discovering that ratio is the work left to explain. [Input panel](../../reference104/matched_new-inputs.tsv) · [Individual prime endpoints](stage2-cases.tsv) · [All 48 ratio witnesses](stage2-pairs.tsv)

## Coverage under the fixed-base control

The pair search used $M=\operatorname{lcm}(1,3,\ldots,1023)$ on the 16,385 labels $1,-1,2,\ldots,16384$. It grants access to all 134,225,920 unordered pairs. The classical control uses $E=\operatorname{lcm}(1,\ldots,1024)=1024M$. Its five bases are 2, 3, 5, 7 and 11. Their union recovered exactly the same input set as base 2 alone at each tabled bound. Both controls were evaluated on **the same 132 products**. Equal numerical limits on label size and prime size define different operations, with different discovery costs. The table measures input coverage.

| $B_2$ | Classical hits | Both | Classical only | Pair only | Neither |
|---:|---:|---:|---:|---:|---:|
| 1,024 (stage one) | 1 | 1 | 0 | 47 | 84 |
| 4,096 | 3 | 3 | 0 | 45 | 84 |
| 16,384 | 10 | 10 | 0 | 38 | 84 |
| 65,536 | 13 | 13 | 0 | 35 | 84 |
| 262,144 | 17 | 17 | 0 | 31 | 84 |
| 1,048,576 | 25 | 25 | 0 | 23 | 84 |
| Any single prime above 1,024 | 110 | 46 | 64 | 2 | 20 |

The final row uses certified factor labels to compute a mathematical ceiling. It admits a second-stage prime of any size, irrespective of the cost of reaching it. The control is the classical prime-index continuation described in equations (2.4)–(2.6) of Montgomery and Silverman, with the inclusive first-stage convention used in this repository. Implementations using polynomial extensions, additional large primes or a different $B_1$ define other controls. [Original paper, §2](https://cr.yp.to/bib/1990/montgomery.pdf) · [Complete table for both sets of bases](stage2-summary.tsv)

## What the control certifies

For unit base $a$, set $h=a^E\bmod N$. The first stage tests $\gcd(h-1,N)$. If this equals one, the second stage tests $\gcd(h^\ell-1,N)$ for each prime $B_1<\ell\le B_2$. Accumulating products is equivalent provided batches that include factors are resolved into their member tests. For prime $p\mid N$, $h^\ell=1\pmod p$ exactly when the order of $h\bmod p$ divides $\ell$. Once stage one returns one, the only possible new order at $p$ is $\ell$ itself. It must then divide $p-1$. For $N=pq$, a proper divisor arises exactly when one local congruence holds. If stage one returns $N$, both local images are one and further exponents of the same image cannot separate them.

The Rust census exhausts every prime divisor above 1,024 of the two local group sizes. For each recorded candidate it checks the base's actual local power. Independently, the Python verifier recomputes $h$ directly on $N$ and exhausts the prime interval through 1,048,576 for each of **660 input–base combinations**, with a gcd every 256 terms and individual gcds on nontrivial blocks. It also derives all **1,320 exact local orders** by stripping prime factors from $(p-1)/\gcd(E,p-1)$ or its counterpart at $q$. Each order $d$ is checked by $h^d=1$ and $h^{d/r}\ne1$ at every prime $r\mid d$. The bounded and unbounded checks matched every recorded endpoint and factor. [Rust census](stage2.rs) · [Independent verification](stage2_check.py)

## Two exceptions and the ratio control

For each exceptional $N$, all five bases have the same pair of residual orders. Both orders are products of two primes. Neither can be killed by raising to any single prime.

| $N$ in hexadecimal | First colliding labels | Two residual orders, factored | Proper divisor in hexadecimal |
|---|---|---|---|
| `400d901c50417d8a623` | 2,109 and 2,659 | $1723\cdot16987$, $2129\cdot2399$ | `3a78c60f0f` |
| `8ab05b4fb42c0e3a061340aa9` | 9,949 and 11,911 | $4909\cdot109211$, $34483\cdot253312139$ | `28a0d2b7722c7` |

For unit labels $u,v$, the identity

$$\gcd(u^k-v^k,N)=\gcd((u/v)^k-1,N)$$

holds for every positive $k$, with division in the units modulo $N$. An odd-exponent collision therefore supplies an ordinary order-test base. Raising to the full even exponent can in general erase a useful split by killing both local orders. On this panel both exponents returned the same proper factor on the first matching pair for each of the 48 inputs. The pair was selected retrospectively using the two prime labels. Both gcds were replayed directly on the product. This establishes the arithmetic overlap while leaving the cost of finding a pair open. [Two exceptional inputs](stage2-exceptions.tsv) · [All ratio replays](stage2-pairs.tsv)

## Reproduce from this directory

```sh
rustc --edition=2021 -O -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp \
  -C overflow-checks=on stage2.rs -o /tmp/asal-stage2-control
/tmp/asal-stage2-control ../../reference104/matched_new-inputs.tsv spectrum.tsv | cmp - stage2-cases.tsv
python3 -B stage2_check.py --verify | cmp - stage2-summary.tsv
python3 -B stage2_check.py --exceptions | cmp - stage2-exceptions.tsv
python3 -B stage2_check.py --pairs | cmp - stage2-pairs.tsv
```

In the per-input ledger, `1:factor` denotes a stage-one split, `prime:factor` records a single-prime second-stage split and the dash denotes an empty list. Exponents are decimal and factors hexadecimal. A first-stage split terminates that base.
