# How many Montgomery products does a square root require?

For a square dependency of the quadratic sieve, write the positive square root of its right side as $Y=\prod_p p^{e_p/2}$. The old two-limb extractor groups powers of one prime into machine words. It starts a new word for every subsequent prime. On 396 completed relation streams a greedy grouping across prime boundaries reduced the number of 64-bit factors of $Y$ by **60.0%** through the first successful extraction. Combining adjacent words into a 128-bit operand reduced the count further. [Per-input counts](packed_extract_bound.tsv) · [Exact replay](packed_extract_bound.py)

| Construction of operands for $Y$ | Through first split, 791 dependencies | Whole ordered basis, 5,391 dependencies |
|---|---:|---:|
| Pack each prime separately into 64 bits | 105,809 | 736,524 |
| Merge those whole blocks into 64 bits across primes | 48,703 | 339,382 |
| Pack individual prime copies into 64 bits across primes | 42,376 | 295,131 |
| Lower bound for any ordering in 64 bits | 39,812 | 277,385 |
| Pair adjacent 64-bit greedy words into one 128-bit operand | 21,375 | 148,905 |
| Pack individual prime copies directly into 128 bits | 20,700 | 144,155 |
| Lower bound for any ordering in 128 bits | 20,090 | 140,039 |

Each numeric cell sums separate dependency counts. Work cannot be shared across dependencies in these bounds. Even perfect packing with free reordering could eliminate at most 6.1% of the 42,376 greedy 64-bit operands or 6.0% of the 21,375 paired 128-bit operands. The binary restoration of the Montgomery scale also depends on the number of products. Counting both the products of $Y$ and the native restoration steps gives 115,694 calls for the old packing, 50,590 for greedy 64-bit packing and 28,516 for paired words through the first split. These counts allow an unlimited number of words per dependency. The native candidate reserves 128 output words and uses the original computation if that buffer fills. Its separate trace records both capacity fallbacks. [Live Montgomery counts and measured time](packed_extract.md)

These are counts inside extraction on a specified basis. The complete library also spends time collecting relations, building the matrix, gathering exponents and grouping the factors.

## The exact range of a Montgomery operand

Let $R=2^{128}$ and $1<N<R$ be odd. A canonical accumulator $0\le a<N$ can multiply **any** operand $0\le b<R$. Indeed $T=ab<NR$. Take the unique $0\le m<R$ satisfying $T+mN\equiv0\pmod R$. Then $(T+mN)/R$ is an integer in $[0,2N)$ congruent to $abR^{-1}\pmod N$. Subtracting $N$ once where needed restores a canonical accumulator. The product of two unsigned 64-bit words is strictly smaller than $R$, including when its value exceeds $N$. TIFA's native two-limb multiplier takes the accumulator as its first operand. Incrementing the restoration exponent once per emitted operand preserves the ordinary square root after the final unscaling. [Montgomery, 1985, Algorithm REDC](https://cseweb.ucsd.edu/classes/fa06/cse246/montgomery.pdf) · [TIFA 0.5.2, native multiplier](https://github.com/milanje/tifa/blob/v0.5.2/lib/utils/src/lindep.c)

The same second-operand range also applies to the product of the signed numerators $X$. Of the 65,788 recorded rows, 63,216 had a numerator whose absolute value fit in an unsigned 64-bit word. For each dependency take the absolute values of such terms in occurrence order, pair them, carry their combined sign separately, and multiply the larger signed terms normally. The replay checked the reconstructed sign and the exact residue modulo $N$ for every dependency. Through the first split this would reduce $X$ formation from 53,084 to 27,930 Montgomery products, or from 61,788 to 35,530 including the native binary restoration. Over the entire reconstructed basis the corresponding formation counts were 371,813 and 194,464. These totals use the same ordered rows as the $Y$ table.

## A lower bound and an ordered optimum

For an unsigned $w$-bit word let $W=2^w-1$. With no modular reduction inside the words, $h$ operands can represent at most $W^h$. For each $Y>1$, the smallest integer $h$ with $W^h\ge Y$ therefore bounds from below the number needed even if all prime copies can be reordered. The lower bound for an empty product is zero. The calculation verifies the two bounding powers with integer arithmetic.

For a fixed sequence of prime copies, greedily taking the longest prefix whose product fits in $W$ minimizes the number of **contiguous** blocks. After any fixed number of blocks, greedy reaches at least as far as any feasible partition. For the inductive step, discard from the competing next block any prefix that greedy has already consumed. Its remaining suffix still fits, because all entries are positive integers. Greedy can include at least that suffix in its next block. The same argument applies when the indivisible inputs are the old per-prime blocks rather than individual prime copies.

The replay reconstructs $Y$ from exact exponents and verifies $Y^2=\prod_i v_i$ on every dependency. The ordered basis, signed occurrences and stopping condition are identical to the Jacobi replay. Native TIFA may choose a different basis, and the number of emitted operands alone does not determine elapsed time. [Ordered basis and extraction](dependency_character.md) · [Archived SIQS relations](../squarelift104/odd-rows.tsv.gz)

~~~sh
python3 -B packed_extract_bound.py > /tmp/packed-extract-bound.tsv
cmp /tmp/packed-extract-bound.tsv packed_extract_bound.tsv
~~~
