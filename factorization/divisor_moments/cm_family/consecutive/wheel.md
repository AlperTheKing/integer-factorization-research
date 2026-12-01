# How many comparisons are necessary in the Edwards reference?

In the pinned scalar YAFU implementation the default stage-two tables use giant indices $A=30+120j$. Each nonzero table byte specifies a baby index $b$. The projective abscissas of $AQ$ and $bQ$ agree over a good prime with residual point order $h$ exactly when $h$ divides $A-b$ or $A+b$. This makes the complete local equality profile computable from $h$ alone. [YAFU scalar comparison loop](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/gmp-ecm/microecm_edw.c#L784-L861) · [Pinned table definitions](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/gmp-ecm/edw_tiny_v2.h)

For each level enumerate $h$ up to the largest $A+b$ and add the empty profile for all larger orders. For every pair of distinct profiles differing in exactly one position, every distinguishing subset must include that position. At all eight levels the projection on these compulsory positions is already injective. This proves exact minimality of the counts below for the model. The prime-only column admits arbitrary prime orders greater than the indicated stage-one bound, including incidental primes above the target stage-two limit. The all-orders column also admits prime powers and other composites.

| Stage-one bound | Native comparisons | Minimum for prime orders | Minimum for all orders |
|---:|---:|---:|---:|
| 20 | 64 | 62 | 62 |
| 27 | 80 | 75 | 75 |
| 47 | 125 | 119 | 119 |
| 70 | 142 | 138 | 139 |
| 85 | 169 | 165 | 168 |
| 125 | 302 | 288 | 291 |
| 165 | 312 | 300 | 303 |
| 205 | 384 | 373 | 378 |

At level 47 only six of 125 comparisons can be removed while preserving all distinctions, even restricting the guarantee to prime orders. Across all levels the all-orders minima retain 93.75% to 99.41% of the native entries. This answers whether thinning this reference's existing tables can yield the nearly twofold count reduction obtained for the full consecutive triangle. Different indices, probabilistic losses, new arithmetic and bulk polynomial operations are separate possibilities. The certificate describes the full set of endpoint equalities. The native accumulator stops before a product becomes zero modulo the whole input and can return early. The calculation gives no equivalence guarantee for that precise ordering or elapsed-time claim. For the all-orders model we place no distributional restriction on the stage-one output.

From this directory, give the Rust verifier an upstream checkout at commit `aa04cda61605377f0bc1ea12c167d45aa9ebe0d0`. The header SHA-256 is `ee1565d828a1b0177964e98ba8acf689afa6c45c12218f55ba0b7d6e48cf5a86`. [Reproducible enumerator](edwards_wheel.rs)

~~~sh
rustc --edition=2021 -O -C overflow-checks=yes edwards_wheel.rs -o /tmp/edwards-wheel
/tmp/edwards-wheel /path/to/yafu/factor/gmp-ecm/edw_tiny_v2.h
~~~
