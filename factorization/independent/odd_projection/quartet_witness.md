# A single monic row with four distinct projected prime labels

Take $N=23711$ and the odd part $E=11855$ of $N-1$. At the selected position $x=741$, the ordinary quadratic-sieve row is

$$741^2-N=525370=2\cdot5\cdot107\cdot491.$$

This row alone leaves four odd parity columns. The projected primes, in increasing order, are $10048,16700,18662,2245$. All are distinct, even after allowing a change of sign. Partition the row into $U=2\cdot5$ and $V=107\cdot491$. Their powers agree at $U^E=V^E=22564\pmod N$. Thus $t=U/V=7556\pmod N$ satisfies $t^E=1$, and

$$y=Vt^{(E+1)/2}=17902\pmod N,\qquad y^2=UV=x^2\pmod N.$$

The signed gcds of $x$ and $y$ are 131 and 181. The local order of $t$ is exactly five at both primes. Every signed gcd between distinct $E$-th powers from $\{1,2,5,107,491,741\}$ equals one. Each of the six two-prime products also has both signed gcds with 1 equal to one after exponentiation.

The same information is available from the normalized row ratio $h=x/V\pmod N$. In general $h^2=t$ and $y/x=h^E\pmod N$, so the signed gcds for the square roots agree with the signed gcds of $h^E$ and 1. Here $h=320$. This example distinguishes a product collision from a singleton collision. It establishes no advantage over testing normalized row ratios. In fact the third monic position, $156^2-N=25^2$, already gives both factors by ordinary Fermat search. Pollard stage one with base 2 and bound 9 gives 181. The position and input were selected by search, so they supply no estimate of incidence or running time.

Run the [Rust certificate](quartet_witness.rs) from this directory.

```sh
rustc --edition=2021 -C overflow-checks=on quartet_witness.rs -o /tmp/quartet-witness
/tmp/quartet-witness
```
