# A second stock Brent search after a known divisor

The comparator receives only an integer $n$ and an already verified proper divisor $d$. GMP removes all copies of $d$, yielding $n=d^m r$. A single copy gives no useful exponent information and $r=1$ gives no different factor. For $m\ge2$ and $2\le r<2^{28}$, the comparator immediately returns $r$, since $n/r=d^m$. This shortcut is identical in the two compared implementations.

For a larger residual and $2\le m\le128$, apply the pinned, unmodified FLINT Pollard–Brent probe to $r$. The seed is the rotation seed and the low word of the actual operand $r$, as in the stock adapter; the budget remains two attempts with iteration parameter 1,024. If the probe yields a proper divisor $q$, first test $c=q$. If that fails, remove all copies of $q$ from $r$ and try that remaining cofactor as $c$. Each proposal must satisfy $2\le c<2^{28}$, $c\ne d$, $c\mid r$, and an exact integer root of $r/c$ of degree $m$. On success $n/c=(d\sqrt[m]{r/c})^m$. Every miss leaves the original divisor available to the caller. This also accepts useful composite proposals. [Comparator](residual_brent.c) · [Pinned stock probe and RNG](../power_decomposition/classical.c)

For large residuals the stock Brent comparator spends its search budget at every degree from 2 through 128 and can consider the full multiplier bound at each degree. In the frozen modular implementation, 92 of those degrees have a wheel admitting the full bound, 16 admit a bound of $2^{24}-1$, 12 a bound of $2^{20}-1$, six a bound of $2^{17}-1$, and degree 109 has no eligible wheel. The parent factorizer's 192-bit gate applies equally to both full calls. [Wheel selection](valuation.rs) · [Generation and finite bounds](valuation_build.py)

The independent checker calls the stock library directly and verifies each proposal and exact root with Python integer arithmetic. It exercises separate and aliased outputs, null and malformed inputs, exact powers, coincident prime factors and both candidate routes. All 96 initialized calls and three null checks passed. [Checks](residual_brent_check.py) · [Validation receipt](residual_brent_check.json) · [Build and provider hashes](residual_brent_build.json)

~~~sh
python3 -B residual_brent_build.py
python3 -B residual_brent_check.py
~~~
