# Two-prime root intersections for exact candidate selection

On the eight labelled 130-bit products, Chinese-remainder selection produced the **same 56,515 candidates in the same order** as dense small-prime painting across all 3,799 polynomials. The sparse construction took **14.997 ms** per complete input, versus **3.746 ms** for dense painting and **2.714 ms** for stock scalar VO. It lost to both on each input. The 95% paired input-bootstrap interval for its complete-time ratio to stock is 3.829–7.178. [Protocol](protocol.md) · [Timing summaries](summary.tsv) · [All 400 calls](times.tsv)

| Method | Mean of eight per-input medians, ms |
|---|---:|
| Stock scalar VO | 2.714 |
| Centered dense small-prime painting | 3.746 |
| Centered two-prime intersections | 14.997 |
| Stock VO, default compiler optimization | 2.630 |
| Native serial msiqs | 3.414 |

## Which positions can pass?

Let $b$ be the unsigned original byte after the centered initialization, the existing tiles, and the large-prime sieve. Let $w$ be the maximum weight among the omitted odd primes and $s$ their total weight. Each prime can contribute its weight at most once even when its two roots coincide. If $b<128-w$, zero or one prime match cannot set the high bit. Any accepted position below that threshold must lie on at least two distinct prime-root progressions.

For a root $a$ modulo $p$ and a root $c$ modulo $q$ with $p<q$, the first nonnegative solution is $a+p[((c-a)p^{-1})\bmod q]$. Subsequent solutions are spaced by $pq$. For each distinct prime pair the selector enumerates the possible root combinations, credits coincident roots once and tags the low-band positions. Multiple pairs can tag the same position. When $b+s<128$ the position is impossible. When $b+w_p+w_q\ge128$ and $b+s\le255$, that pair certifies the position immediately.

For the other positions a packed byte test selects the band $b\ge128-w$. In each 64-bit block, masking away the high bits and adding a repeated byte $w$ cannot carry between lanes because $127+w<256$. The original high bits are ORed back in. The scanner merges these indicators with the tagged low positions and walks the candidates in ascending order. For an undecided position it tests divisibility against the positions of all omitted prime roots using exact fixed-domain reciprocals. It sums their weights using wrapping byte arithmetic and applies the original high-bit test and cap. The bit test therefore handles a byte that wraps on receiving the extra weights.

The centered method updates all used roots through Gray transitions. The existing large-prime sieve bytes survive intact in the new selector. After removing the small primes the downstream code can therefore derive its original large-prime score directly without subtracting new credits. On the fixed panel the largest omitted-weight sum is below 128. The valid captured polynomial and explicit-prime score conditions, together with direct candidate and work-counter comparison, bound the scope of this matched control. [Small-credit design and arithmetic audit](../credit/README.md) · [Rust selection](select.rs) · [Hash-pinned integration](lab.py)

## Work and memory

The audit counts the actual progressions and scoring queries throughout the completed search. Dense painting would make **23,184,774** small-prime byte additions. The alternate schedule visits **6,325,271** pair intersections, including repeated positions. It retains **3,775,750** distinct low-band positions for consideration, in addition to **79,406** upper-band positions. It still checks exact credits at **3,822,776** positions, using **40,561,287** single-prime residue tests. Only 32,380 positions were certified immediately. This accounts for the high cost despite eliminating the dense writes. [Work by input](work.tsv)

The pair-inverse table adds **2,304 bytes** to the VO context. Clang reported the context size as 1,911,504 bytes originally and 1,913,808 after the change, both aligned to 16 bytes. The tagged-position scratch uses 10,240 bytes per polynomial, with 576 bytes for up to 24 root records. These counts cover the explicit buffers and exclude compiler temporaries and whole-process RSS. Inverses are calculated once per input over all small prime pairs, including those that might later be covered by a tile. The timed calls pay for this preparation, zeroing the tags, updating the roots, complete candidate selection, reconstructing the factors and two A4 checks. All arms run with one worker and retain the usual solver context between requests.

The separate conformance build also paints a scratch copy at every polynomial and compares every selected position through the cap before candidate evaluation. No cap truncated the actual eight streams. A separate finite Rust test covers forced caps, byte wrap, empty lists and coincident roots. The same final factor and all ten non-timing counters were checked for every input against the original dense implementation.

```sh
rustc --edition=2021 --test -D warnings -O select.rs -o /tmp/vo-intersect-tests
/tmp/vo-intersect-tests
python3 lab.py build --source "$VO_SOURCE" --build /tmp/vo-pairs
python3 lab.py audit --build /tmp/vo-pairs
python3 lab.py time --build /tmp/vo-pairs --msiqs "$MSIQS_LIB" --a4 "$A4_LIB"
```
