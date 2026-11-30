# Reconstructing a relation's provenance when it gives a square

The packed incremental solver normally XORs two vectors at each occupied pivot. One clears a pivot in the factor-base parity vector. The other tracks which original relations produced that parity. In the experimental implementation parity follows exactly the same elimination order. For provenance, using a pivot sets a single bit in the new row's history. When a row reduces to zero, Rust expands this history to recover the original relation indices required to construct the square and take the gcd. The polynomial order, incoming relations, pivot rule, parity arithmetic and gcd calculation are shared with the eager solver. Recording row operations and subsequently recovering ancestor lists is an established option in sparse elimination. [LaMacchia and Odlyzko, *Solving large sparse linear systems over finite fields*](https://www-users.cse.umn.edu/~odlyzko/doc/arch/sparse.linear.eqs.pdf)

## Why it returns the same original rows

Number independent insertions from zero. Let $a_i$ be the original parity vector at insertion $i$, $b_i$ the stored reduced pivot, and $H_i$ the earlier pivots used during that insertion. The elimination rule gives

$$b_i = a_i + \sum_{j\in H_i} b_j \quad \text{over } \mathbb F_2.$$

During a single reduction the largest occupied parity coordinate strictly decreases after each pivot. An earlier stored pivot can therefore appear at most once in the history of that reduction. Every index in $H_i$ is smaller than $i$ because it was already present at insertion.

When an incoming $a$ reduces to zero with pivot set $S$, it satisfies $a+\sum_{i\in S}b_i=0$. Visit selected indices in decreasing insertion order. At index $i$, retain its bit as the coefficient of $a_i$ and XOR $H_i$ into the earlier bits. This substitutes the displayed identity. All subsequent substitutions touch strictly smaller indices. Induction gives exactly the coefficients obtained by eagerly storing the fully expanded expression for each $b_i$. The dependent row's own original index is appended by the common native routine. This also covers a zero row, repeated parity rows and dependencies whose gcd is trivial. Equality assumes the same ordered input stream.

If a pivot is encountered often, deferring the expansion replaces repeated provenance-prefix XORs with individual bit sets. Each requested dependency then incurs a reverse triangular substitution. The time benefit depends on those two counts and on the cost of the surrounding sieve. The implementation keeps the original packed triangular storage for history and uses the original work buffer, making the reserved basis storage equal in both methods. Full process RSS is measured separately. [Scalar Rust expansion](deferred.rs) · [Pinned assembly and release flags](deferred_build.py)

## Validation

The Rust tests compare every combination in each of the 1,024 five-pivot triangular histories against independent eager expansion. They also compare larger matrices spanning multiple machine words. The single-worker native trace test compared the complete ordered list of original row indices at each dependency, including unsuccessful dependencies, before the final gcd. The two implementations agreed across 16 dependencies with 33,111 original-row occurrences on eight separate inputs from 144 through 212 bits. Both returned the same pair on each input. All 32 final A4 v2 checks gave probable prime. [Independent and boundary tests](deferred.rs) · [Full-system checker](deferred_check.py) · [Original row indices](deferred_supports.json.gz) · [Checks and pins](deferred_check.json)

A separate instrumented eager run counted work on the same eight inputs. It visited 4,745,217 occupied pivots and evaluated 16 dependencies after processing 35,426 full relations. The eager path performed 288,218,865 provenance word XORs. Deferred reconstruction needs 1,433,708 expansion word XORs on those same dependencies, plus one bit set for each pivot visit. The common parity elimination still performs 103,538,455 word XORs. Copying pivot rows, zeroing work buffers and the rest of the sieve are additional costs in both programs. These counts measure source-level 64-bit operations. [Per-input operation counts](deferred_work.tsv) · [Counter definitions](deferred_work.py)

The official comparison uses trace-free releases. To rebuild the experimental mount after preparing the native controls, run the following from this directory.

```sh
python3 -B early_build.py
python3 -B deferred_build.py /private/tmp/qs-early-square/bids/native_main.c /private/tmp/qs-early-square/deferred
rustc --edition=2021 --test deferred.rs -o /private/tmp/early-deferred-tests
/private/tmp/early-deferred-tests
python3 -B deferred_build.py /private/tmp/qs-early-square/bids/native_main.c /private/tmp/qs-early-square/eager-trace --trace --eager
python3 -B deferred_build.py /private/tmp/qs-early-square/bids/native_main.c /private/tmp/qs-early-square/deferred-trace --trace
python3 -B deferred_check.py
```
