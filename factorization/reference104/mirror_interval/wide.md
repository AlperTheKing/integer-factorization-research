# Exact square dependencies in the 120-bit sieve intervals

The first archived quarter of each of eight 120-bit balanced semiprime runs already contains a factor-producing square dependency if every external prime may participate. Across 11,760,000 physical positions the unrestricted matrices have total nullity 18,950. Restricting exterior support to two odd prime valuations, at any prime size, recovers factors for only three of the eight inputs. Three odd prime valuations per row, each at a prime at most 262,144, suffice on all eight. This population and these fixed polynomial streams delimit the comparison. Triple-large-prime MPQS was implemented by Leyland, Lenstra, Dodson, Muffett and Wagstaff. The measurements here concern when its underlying parity condition becomes productive on these shorter streams. [Original triple-large-prime MPQS paper](https://doi.org/10.1007/3-540-45455-1_35) · [Archived polynomial coefficients](../../tifa104/square_tail-halves.tsv) · [Per-input counts](wide-rank.tsv)

| Odd exterior primes per row | Largest permitted odd exterior prime | Productive inputs out of eight | Total nullity | Sum of first productive positions across all eight |
|---|---:|---:|---:|---:|
| Any | 16,384 | 0 | 0 | — |
| Any | 65,536 | 3 | 211 | — |
| Any | 131,071 | 7 | 2,015 | — |
| Up to two | Unbounded | 3 | 488 | — |
| Up to three | 262,144 | 8 | 3,099 | 9,972,726 |
| Up to three | Unbounded | 8 | 11,887 | 8,469,096 |
| Any | 262,144 | 8 | 5,234 | 9,372,609 |
| Any | Unbounded | 8 | 18,950 | 7,917,302 |

An exterior prime is a prime outside the native factor base. The count and size restrictions apply only to primes of odd valuation in that row. A prime occurring to an even power is always permitted. The study uses all positions in the archived order, independent of the native sieve scores, and combines rows from different polynomials belonging to the same modulus. The first productive coordinate grants free identification of every eligible row and an exact stop inside the last half. All eight original native TIFA 0.5.1 trajectories together filled 1,560 halves of 30,000 positions. Counting positions gives 46,800,000 / 7,917,302 = 5.91 for the unlimited policy. Charging entire halves gives 1,560 / 268 = 5.82. Actual elapsed factorization time also depends on the cost of identifying and combining these rows and on other phases. [Full native trajectories](../../tifa104/cofactor_window-counts.tsv) · [Earlier 80-bit census](../../tifa104/square_tail.md)

## Why the preprocessing preserves each prefix

For each modulus let the factor-base primorial be B. Write Fᵢ for the absolute polynomial value at position i and put P = B ∏ⱼ Fⱼ. The squared side differs from signed Fᵢ by a factor A supported on the native base. Compute gᵢ = gcd(Fᵢ, (P mod Fᵢ²)/Fᵢ). Its prime support consists exactly of primes of Fᵢ that divide B or at least one other Fⱼ. Repeatedly dividing Fᵢ by its gcd with gᵢ leaves its private part. If this part is nonsquare, it has a prime of odd valuation which occurs in no other row and cannot occur in any leading coefficient A. A square dependency in any prefix must omit row i. Using all rows for this deletion therefore preserves earlier dependencies. The product/remainder tree groups 32 integer inputs per leaf. Product trees and factoring into coprime components are established techniques. [Bernstein, *Factoring into coprimes in essentially linear time*](https://cr.yp.to/lineartime/dcba-20040404.pdf) · [GMP and FLINT helper](wide_private.c)

After this first step 383,069 candidate rows remain. FLINT completely factors their shared exterior component, proves primality of the factors and checks that their product with multiplicities reconstructs it. The private square is allowed under every policy. The census drops repeated absolute numerators, removes exterior columns of degree one iteratively and processes the surviving rows in physical order. At unrestricted support 82,250 rows survive peeling. Integer square roots and gcds distinguish a productive dependency from a trivial square congruence. Since all the numerators are units modulo each of the two prime factors, agreement or disagreement between the two CRT signs is a binary character of the dependency space. Testing successive basis dependencies therefore finds the earliest productive prefix. [Rank and stopping calculation](wide_rank.py) · [Shared parity solver](../../tifa104/square_tail.py)

On the 80-bit control the new prefilter reproduced the full-factorization oracle's surviving core, nullity, first productive position and factor on all eight inputs, both without restrictions and with the original two-prime cap of 16,384. A separate trial-division check exercises 1,049 small norms including repeated inputs and private squares. The integer witness checker reconstructs signed products directly from polynomial coordinates, checks exact squareness and divisibility, and can submit both recovered factors to the pinned A4 v2 bridge at target 128. The 120-bit unrestricted certificates use 9,656 signed coordinates. The independent per-prime sieve at cutoff 131,071 matches the product/remainder approach on all eight 120-bit inputs in core size, nullity, first productive position and factor. The eighth input at this bound has one dependency and a trivial gcd. [Per-prime sieve cross-check](bounded.tsv) Setup, factoring of shared components and rank calculations are offline work. [Compressed position witnesses](wide-witnesses.tsv.gz) · [Independent witness verifier](wide_verify.py) · [Pinned A4 build](../pairproof/a4-build.json)

## Reproduction

From this directory, set GMP_PREFIX and FLINT_PREFIX to installations with headers and shared libraries. A4PAIR_LIB points to the pinned primality bridge. The archived input loader verifies its two source hashes and the certified factor products.

~~~sh
cc -std=c11 -O2 -I"$GMP_PREFIX/include" -I"$FLINT_PREFIX/include" wide_private.c \
  -L"$FLINT_PREFIX/lib" -L"$GMP_PREFIX/lib" -lflint -lgmp -o /tmp/qs-wide-private
python3 -B wide_rank.py /tmp/qs-wide-private /tmp/qs-narrow --bits 80
python3 -B wide_rank.py /tmp/qs-wide-private /tmp/qs-wide --bits 120 --sweep
python3 -B wide_rank.py /tmp/qs-wide-private /tmp/qs-wide-bound --bits 120 --bound-only 131071
python3 -B wide_verify.py wide-rank.tsv wide-witnesses.tsv.gz \
  --check-helper /tmp/qs-wide-private --a4-library "$A4PAIR_LIB"
~~~
