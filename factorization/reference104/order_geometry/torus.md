# Jacobi-selected square of a quadratic unit of norm −1

Let $N=pq$ be the product of distinct odd primes. For $a=1,\ldots,24$ consider $D=a^2+4$. The adaptive probe takes the first $a$ with Jacobi symbol $(D/N)=-1$. It first returns any proper gcd revealed by a zero symbol. If the search is exhausted it uses $a=1$. Fixed probes use $a=1$ throughout. The bounded search may fail to select opposite local signs.

Write $e=(a+\sqrt D)/2$. It satisfies $e^2=ae+1$ and has norm $-1$. Its square $z=e^2$ has norm one and trace $a^2+2$. All online traces and gcds are computed modulo $N$ without its factors. Williams used Lucas sequences in his $p+1$ method. Choosing a quadratic discriminant by Jacobi symbol and testing different steps of a doubling chain also have classical precedents in the Lucas primality literature. Here they define a bounded factor-search experiment. [Williams (1982)](https://doi.org/10.1090/S0025-5718-1982-0658227-7) · [Baillie and Wagstaff (1980)](https://doi.org/10.1090/S0025-5718-1980-0583518-6)

## Local sign and a sufficient separation condition

At an odd prime $r$ prime to $D$, set $\chi_r=(D/r)$ and $h_r=r-\chi_r$. The norm-one group is cyclic of order $h_r$. In the split case choose either embedding in $\mathbb F_r$. Then $z^{(r-1)/2}=e^{r-1}=1$. In the inert case, Frobenius conjugates $e$ to $-e^{-1}$, so $z^{(r+1)/2}=e^{r+1}=-1$. In both cases $z^{h_r/2}=\chi_r$. Thus the split order has 2-adic valuation strictly less than $v_2(h_r)$ and the inert order attains $v_2(h_r)$. A Jacobi symbol of $-1$ forces one prime of each kind.

Put $M=\operatorname{lcm}(1,\ldots,96)$ and $m=M/64$, which is odd. Suppose the odd parts of the two group orders both divide $m$, and write $v_s,v_i$ for their 2-adic valuations on the split and inert sides. If $v_i\ge v_s$ and $v_s\le8$, the signed probe must recover a factor. Indeed, $z^m$ has split order $2^t$ for some $t\le v_s-1$, and inert order $2^{v_i}>2^t$. For $t=0$ the split trace equals $+2$ at level zero and the inert trace differs. For $t>0$ the split trace equals $-2$ at level $t-1\le6$, and the inert element still has order at least four. In a field a norm-one element has trace $+2$ or $-2$ only at $+1$ or $-1$, respectively. In the split algebra one coordinate determines both components. The gcd of the separating term with $N$ recovers the prime.

For $N=143=11\cdot13$, the first discriminant is 5. The split and inert orders are 10 and 14. The odd-part trace is $+2$ modulo 11 and $-2$ modulo 13. The ordinary final endpoint vanishes at both primes. The signed implementation returns 11.

## Finite scan and control arms

| Stage | Discriminant | Gcd terms |
|---|---|---|
| `negplain` | First negative Jacobi, else fixed | Ordinary final endpoint $V_M-2$ |
| `negfixed` | $D=5$ | $V_{2^j m}\pm2$, $0\le j\le6$ |
| `negjac` | First negative Jacobi, else fixed | Same signed terms |
| `negfixedwheel` | $D=5$ | Signed terms followed by the shared stage-two scan |
| `negwheel` | First negative Jacobi, else fixed | Same signed terms and stage-two scan |

Here $V_d=z^d+z^{-d}$. The signed terms can be screened by one aggregate gcd of $(V_M-2)(V_M+2)$ because the doubling recurrence gives $V_{2d}-2=(V_d-2)(V_d+2)$. A saturated gcd triggers a replay of the seven signed levels. The wheel first checks $V_{jM}-2$ for $j\in\{1,7,11,13\}$, then $V_{30kM}-V_{jM}$ for $1\le k\le54$. A grid term vanishes at $r$ precisely when the order of $z^M$ divides one of $30k-j$ or $30k+j$. Gcd batches of up to 32 terms replay individually when saturated. Comparing the two wheel arms controls for using the same continuation. [Earlier width-30 Lucas continuation](../../portfolio104/README.md) · [Rust implementation](torus.rs)

## What the order constraints predict

For any *fixed* admissible seed, the signature of a local signed chain is determined by the order of $z^m$. Assign it bucket $b$ when the order equals $2^b$ for $0\le b\le7$ and a miss bucket otherwise. Distinct finite buckets have different first occurrences of a sign. A finite bucket differs from a miss. Thus a signed probe separates a given squarefree product exactly when its two buckets differ. This criterion refers to the actual element order, not only the group order.

A random-unit model gives an exact calculation under its own sampling law. At one prime fix an admissible quadratic algebra and draw $e$ uniformly from the elements of norm $-1$. Squaring maps these elements two-to-one onto the squares of the split norm-one group, or onto the nonsquares of the inert norm-one group. Indeed the asserted signs constrain the image and the only preimages in a norm-minus-one fibre for the squaring map are $e,-e$. For $E_j=2^jm$, the cumulative probabilities that the order of $z$ divides $E_j$ are

$$
F_j^{\rm split}=\frac{\gcd(h/2,E_j)}{h/2},\qquad
F_j^{\rm inert}=\frac{\gcd(h,E_j)-\gcd(h/2,E_j)}{h/2}.
$$

The bucket masses are $F_0$, $F_1-F_0,\dots,F_7-F_6$ and $1-F_7$. With independent local samples the separation probability equals one minus the inner product of the two vectors of masses. The bounded deterministic selection of $a$ does not sample according to this law. Its actual coverage and total cost require the paired experiment.

## Which change found an additional divisor?

| Distinct inputs split before fallback | Training, 384 | Independent confirmation, 432 |
|---|---:|---:|
| Adaptive ordinary endpoint | 5 | 5 |
| Adaptive signed endpoints | 5 | 5 |
| Fixed signed endpoints | 7 | 6 |
| Adaptive signed endpoints and wheel | 35 | 47 |
| Fixed signed endpoints and wheel | 31 | 51 |

The adaptive signed and ordinary endpoints split exactly the same inputs on both panels. Adding the wheel to the adaptive signed stages gave 30 further training splits and 42 further confirmation splits. Relative to the fixed discriminant with the same wheel, adaptive Jacobi selection gained eight training inputs and lost four. On confirmation it gained seven inputs and lost eleven. The constructed saturation example demonstrates an attainable case, while the finite benchmark records zero incremental splits attributable to its signed-chain recovery. Counts use repetition zero and one vote per modulus. [Training calls](data/train.tsv.gz) · [Confirmation calls](data/blind.tsv.gz)

## Independent check

The oracle raises the pair of coordinates of $e$ in $(\mathbb Z/N\mathbb Z)[e]/(e^2-ae-1)$ using ordinary integer arithmetic. It uses Euler's criterion on known prime factors for the Jacobi reference. The five compiled stages matched all 7,640 decisions on 1,528 inputs, including every integer from 2 through 1,500, known prime powers and 24 certified historical products. Three invalid API calls and the saturation witness were verified separately. These counts measure agreement, not elapsed time. [Oracle](torus_check.py) · [Check record](torus-check.json) · [Build record](torus-build.json)

```sh
python3 -B torus_build.py /tmp/order-geometry-torus
python3 -B torus_check.py /tmp/order-geometry-torus/libtorus.dylib /tmp/order-geometry-torus/torus-check.json
```
