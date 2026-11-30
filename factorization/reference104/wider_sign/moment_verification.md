# Quarter-moment native score and dependency checks

The comparison source builds two GMP providers with the same complete scalar SIQS and factorization hints as the signed logarithmic reference. The change operates only on inputs of 132 through 192 bits inclusive. The ordinary positive multiplier function still uses its original table. The signed comparison caches a separate quarter-moment table once per process. For each odd candidate magnitude, both signs retain the penalty of one half the natural logarithm of that magnitude. The positive and negative coefficient scales are 1.5553661061 and 2.6807812258. The negative candidate must exceed the best positive score by 1.2080321333. Both worker configurations use those scales. [Implementation](moment_build.py) · [Weights](moment_weights.h) · [Prospective protocol](moment_protocol.md)

For an odd factor-base prime, let $t=p^{1/4}$. A split unramified prime contributes $4\log(1+2(t-1)/(p-t))$. A prime dividing the squarefree multiplier contributes $4\log(1+(t-1)/p)$. An inert prime contributes zero. For the dyadic term let $u=2^{1/4}$. A signed $kN$ congruent to 3 or 7 modulo 8 contributes $4\log((1+u)/2)$, residue 5 contributes $4\log((1+u^2)/2)$, and residue 1 contributes $4\log(1/2+u^3/(2(2-u)))$. These weights assume the generated factors exceed the small-prime scoring window. [Continuous coefficient calculation](real_moment.py)

A Python calculation generated its own 300-prime table, formed Euler symbols directly by modular exponentiation and scored all 41 odd squarefree magnitudes of each sign. It agreed with the native selector on all 194 inputs of the original wider study, all 78 inputs of the separate quarter-moment confirmation, and four off-range checks. The original wider panel had 49 changes of signed multiplier, including 15 switches of sign. The public confirmation file's recorded choices also matched. [Independent calculation](moment_check.py) · [Wider panel results](moment-check.tsv) · [Confirmation results](moment-fresh-check.tsv)

Untimed complete native searches at 132 and 192 bits supplied one positive and one negative choice at each width. The recorded dependency sizes were 211, 227, 1,602 and 1,559 rows. In each case the original positive modulus divided $X^2-Y^2$, and $\gcd(X-Y,N)$ gave a certified prime factor. Both factors passed A4 and matched the stored independent labels. Across these four searches the instrumentation examined 10,958 polynomials and 72,914,654 physical odd-prime roots. [Actual square roots and gcd witnesses](moment-witness.tsv)

~~~sh
python3 -B moment_build.py /tmp/qs-widersign-moment
python3 -B moment_check.py /tmp/qs-widersign-moment inputs.tsv /tmp/moment-check.tsv /tmp/moment-witness.tsv
python3 -B moment_check.py /tmp/qs-widersign-moment moment-inputs.tsv /tmp/moment-fresh-check.tsv
~~~
