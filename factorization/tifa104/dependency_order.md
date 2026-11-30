# Trying a Jacobi-selected dependency after the first failed gcd

On two disjoint panels of 132 balanced semiprimes, trying a Jacobi-selected native dependency after the first failed gcd reduced extraction attempts from 534 to 492. All 35 positive predictions gave a proper factor. Computing the labels cost more than the saved attempts. The candidate took **2.71% longer** than the current combined package on panel A and **1.86% longer** on panel B through the general one-number interface. It remains experimental. [Timing summary and intervals](dependency_order-summary.tsv) · [Native attempt-by-attempt comparison, summarized per extraction](dependency_order-audit.tsv)

| Panel | Stock 0.5.2 µs | Current combined µs | Candidate µs | Combined / candidate (95% interval) |
|---|---:|---:|---:|---:|
| A | 231.910 | 212.574 | 218.345 | 0.97357 (0.96596–0.98120) |
| B | 225.946 | 207.772 | 211.645 | 0.98170 (0.97613–0.98716) |

The native extractor always tries its first dependency. After a trivial gcd on an input of 72–104 bits congruent to 1 modulo 4, and with at least two remaining dependencies, the candidate reads the exact stored exponents for those dependencies and evaluates Jacobi symbols. It caches labels on first use within that extraction. When it finds a positive prediction, it swaps that dependency with the second one. All dependencies remain available to the ordinary extraction. Without a prediction it retains their order. The C API, both dense and sparse tables, and the native gcd verification are preserved. Every cache is local to its invocation. [Selector and TIFA adapter](dependency_order.c) · [Rust row arithmetic](dependency_order.rs) · [Source changes](dependency_order_build.py)

Write χ for the Jacobi symbol modulo the input. For a native row with $u_i^2\equiv v_i\pmod N$ and $|v_i|=\prod p^{e_{ip}}$, sum $T_i=\sum_{\chi(p)=-1}e_{ip}$. On unit rows and $N\equiv1\pmod4$ this sum is even because $\chi(|v_i|)=1$. The row's bit is the exclusive-or of the indicator $\chi(u_i)=-1$ and the parity of $T_i/2$. On a true signed-square dependency with roots $X,Y$, the exclusive-or over its rows equals the indicator $\chi(X/Y)=-1$. Both global roots ±1 have character +1. Thus a negative character and $(X/Y)^2\equiv1$ force $\gcd(X-Y,N)$ to be a proper factor. A zero bit can also yield a factor. The code treats a nonunit or an inconsistent odd $T_i$ as an unavailable prediction and continues the ordinary search. [Independent character derivation and archived examples](dependency_character.md)

| Panel | Native extraction calls | Candidate searched labels | Positive predictions | Dependencies actually moved | Original attempts | New attempts |
|---|---:|---:|---:|---:|---:|---:|
| A | 131 | 38 | 20 | 12 | 251 | 231 |
| B | 127 | 31 | 15 | 10 | 283 | 261 |

On the 38 and 31 inputs where the selector ran, the mean end-to-end latency differences were +16.503 and +15.595 µs, respectively. On the remaining inputs the differences were +1.433 and +0.275 µs. These are grouped complete-call observations. The separate diagnostic binaries checked that every selected dependency had the same exact proper gcd when it was reached in the ordinary order, and that every extraction with no positive prediction retained the entire original gcd sequence. Eight native fixture checks exercised both dense and sparse formats on a productive pair modulo 77, a zero-bit proper factor modulo 65 and a nonunit base. The candidate also passed all 20 registered TIFA 0.5.2 C tests and 151 normal CLI checks covering verified semiprimes, repeated factors and invalid inputs. [Native tests](upstream_tests.py) · [CLI checks](fast_check.py) · [Reproducible diagnostic](dependency_order_study.py) · [Native regression fixtures](dependency_order_test.c)

Both fresh panels used four inputs per width from 72 through 104 bits. The scripts froze the binaries and four seeds before drawing any inputs, and PARI certified all factor labels. Each of the three same-driver services received only the integer, the same official grid and a one-thread default policy. Six counterbalanced passes per panel used every arm permutation. All 4,752 timed factorizations recovered both labeled primes without fallback. Timings are means of per-input median wall times. The intervals use 4,000 width-stratified paired bootstrap resamples. [Frozen identities](dependency_order-freeze.json) · [Raw observations](dependency_order-cases.tsv.gz) · [Run checks](dependency_order-runs.tsv)

## Reproduction

Use stock TIFA 0.5.2, the current combined root-product and smooth-power archive, and the matching general benchmark driver directory. From this directory, supply a fresh build directory and output prefix.

```sh
python3 -B dependency_order_build.py "$stock" "$combined" "$drivers" \
  "$gmp" "$flint" "$mpfr" "$out"
python3 -B dependency_order_test.py "$stock" "$out" "$flint" "$gmp" "$mpfr"
for step in freeze measure audit summary; do
  python3 -B dependency_order_study.py "$step" "$out" "$grid/siqs.tuning" "$pari" "$prefix" || exit
done
```
