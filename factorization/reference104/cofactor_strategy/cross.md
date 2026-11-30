# Two rational norm-one units modulo an integer

The probe uses two fixed points in the quadratic algebra defined by $i^2=-1$. For $a=2,4$, write $z_a=(a+i)/(a-i)=(a^2-1+2ai)/(a^2+1)$. Its conjugate is its inverse, so its trace is $2(a^2-1)/(a^2+1)$. The two starting traces are $6/5$ and $30/17$. Over the Gaussian rationals the two units are multiplicatively independent. Their numerator and denominator ideals involve disjoint Gaussian primes over 5 and 17. After reduction modulo any other odd prime their orders are finite and the two generators can have strongly correlated powers.

For each odd input the implementation first handles any noninvertible denominator of the point being tried. A proper gcd immediately supplies a divisor. Put $M=\mathrm{lcm}(1,\dots,96)=718766754945489455304472257065075294400$, and let $V_k(z)=z^k+z^{-k}$. Each endpoint checks $\gcd(N,V_M(z)-2)$. The search stages are:

| Stage | Gcd tests |
|---|---|
| `solo65` | First endpoint |
| `twin` | Both endpoints in order |
| `cross1`, `cross4`, `cross12` | Both endpoints, then all $1\leq j,k\leq w$ for the indicated width |

For the grid the code forms $\prod_{j,k}(V_{jM}(z_2)-V_{kM}(z_4))$ modulo $N$ and computes one gcd. When the gcd equals $N$, it rechecks individual differences for a proper divisor. On a miss the caller continues its factor search. A successful split also leaves the primality of its two parts to the caller.

## Local collision criterion

Let $p$ be any odd prime divisor of $N$ other than 5 and 17. If $p\equiv1\pmod{4}$, the algebra splits and its norm-one subgroup consists of pairs $(x,x^{-1})$ with $x\in\mathbb F_p^*$. It has order $p-1$. If $p\equiv3\pmod{4}$, the algebra is $\mathbb F_{p^2}$ and the norm-one subgroup has order $p+1$. Both groups are cyclic.

For norm-one elements $x,y$, equality of their traces is equivalent to $x=y$ or $x=y^{-1}$. In the inert case multiply the trace difference by $xy$ to get $(x-y)(xy-1)$ in a field. In the split case apply this identity to one coordinate, since that coordinate determines the norm-one pair. Thus the grid term vanishes modulo $p$ exactly when $z_2^{jM}=z_4^{kM}$ or $z_2^{jM}=z_4^{-kM}$ locally. Taking $y=1$ proves the endpoint criterion. The code evaluates the traces via $V_{2r}=V_r^2-2$, $V_{2r+1}=V_rV_{r+1}-V_1$, and $V_{r+1}=V_1V_r-V_{r-1}$. Montgomery representation multiplies residues by a fixed unit and preserves the gcd tests.

The gcd always divides $N$, including for prime powers. Replaying a saturated product can recover a factor when distinct terms vanish modulo different primes or repeated terms accumulate valuation. A term vanishing modulo every prime power of $N$ yields a trivial gcd. The driver only reports $1<d<N$. For a local image of sufficiently large prime order, the three grids detect respectively 4, 24 and 184 distinct lines of possible exponent pairs, counting both endpoints. [Exact count and assumptions](cross_coverage.md)

On $N=1831\cdot6521=11939951$ both endpoints and the width-one grid miss. The inert prime 1831 gives equality at $(j,k)=(3,1)$, and the split prime 6521 gives equality at $(1,3)$. The width-four product is zero modulo $N$, and replay returns 6521. On $1831\cdot2027$, both primes are inert and replay returns 2027.

## Reproduction

```sh
python3 cross_build.py /private/tmp/cofactor-cross-01
python3 cross_check.py /private/tmp/cofactor-cross-01/libcross.dylib
```

The Rust build uses generic scalar code with compiler loop and SLP vectorization disabled. The build manifest records the compiler, flags and hashes of the shared two-limb Montgomery source, extracted arithmetic and library. The independent Python oracle raises explicit pairs of Gaussian coordinates by binary exponentiation and obtains the grid entries by multiplication. It checks the exact stage return value and divisor for every integer from 2 through 4096, width-boundary inputs through 128 bits and independently generated products. Its fixtures include noninvertible denominators, prime powers, both local splitting types and saturated batches.
