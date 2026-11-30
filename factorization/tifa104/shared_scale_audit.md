# A common Montgomery scale preserves every extraction gcd

On the 132 synthetic balanced 72–104-bit inputs, a second computation gave the **same gcd on all 268 dependencies** tried by the combined TIFA 0.5.2 library. Of these gcds, 73 were one, 63 equalled the whole input, and 132 were proper factors. Both certified primes were recovered for every input by the native service. Restoring only the relative scale reduced the number of two-limb Montgomery multiplications inside scale restoration from 6,390 to 2,976. [Dependency-level observations](shared_scale_events.tsv) · [Per-input totals](shared_scale_inputs.tsv) · [Input manifest](root_product-inputs.tsv)

## Identity

The two-limb path in TIFA's `find_factors_decomp` uses the Montgomery radix $R=2^{128}$ for an odd modulus $N$. Its two accumulators begin at the ordinary integer 1. After aggregating the products $X$ and $Y$, they represent $X R^{-k_x}$ and $Y R^{-k_y}$ modulo $N$. The existing code applies `mont2_unscale` to each accumulator separately, multiplying it by the corresponding power of $R$, then computes $\gcd(X-Y,N)$. The pinned source is `lib/utils/src/lindep.c` in the 0.5.2 distribution. [TIFA 0.5.2 source release](https://pypi.org/project/tifa-factor/0.5.2/#files)

Put $m=\min(k_x,k_y)$. Multiply the accumulator with the larger exponent count by $R^{|k_x-k_y|}$. Equal counts require no multiplication. The resulting difference is $R^{-m}(X-Y)$ modulo $N$. Since $\gcd(R,N)=1$, this gives exactly the original gcd, even when $X$ or $Y$ shares a factor with $N$. The identity preserves which proper divisor is produced as well as the order of the attempted dependencies.

## What was counted

One native `mont2_unscale(v,k,…)` uses one Montgomery squaring per binary digit of $k$, an additional Montgomery multiplication per set bit, and a final Montgomery multiplication. The audit computed the counts from the actual $k_x,k_y$ of every dependency. Including the $k_x+k_y$ products that first construct the accumulators, the total fell from **62,473 to 59,059 operations**, a 5.46% reduction in these operations. This is an arithmetic count. On an earlier narrow-width package and panel, all extraction and local cleanup together took 5.21% of complete factoring time. An end-to-end timing comparison must also account for the unchanged work. [Earlier phase measurements](phase_budget.md)

The observer copies both live two-limb accumulators before native restoration. It computes the aligned gcd on the copies and lets the original code produce its own gcd and finish. The replay checks every pair of gcds in occurrence order, the exact factors, and the absence of FLINT recovery. It uses the released 0.5.2 source, combined root-product and weighted-smoothness package, the trained grid, one worker, and the balanced hint. It ignores service clock values. [Observer](shared_scale_audit.py) · [Combined package](root_product_study.md)

To replay from the study directory, supply the configured release build, combined package and native library prefixes, and a fresh output directory.

~~~sh
python3 -B shared_scale_audit.py "$stock052" "$combined" "$gmp" "$flint" "$mpfr" "$out"
cmp "$out/shared_scale_events.tsv" shared_scale_events.tsv
cmp "$out/shared_scale_inputs.tsv" shared_scale_inputs.tsv
~~~
