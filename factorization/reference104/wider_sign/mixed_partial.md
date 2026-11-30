# Joining opposite-sign large-prime partials

The accepted-row study misses partial relations left unmatched in the native per-family tables. We replayed every raw admission before native matching on the same 16 inputs. The 96-bit profile permits large primes. Across its eight inputs there were 326 (input, residual) pairs where the same residual occurred with both signs. The 80-bit profile disables large primes, so those eight inputs reproduce the accepted-row result exactly. The raw ledger has 17,800 rows in total. Its 13,348 partial rows include 26 occurrences of composite residuals. Every residual was coprime to its input. [Capture and provenance](mixed_partial_capture.py) · [Raw relations](mixed_partial_rows.tsv.gz)

## What is counted

For each raw row, write the signed right side as S×L, with S factored over its native family base and L the whole residual, taking L=1 for a full relation. Each raw row enters once. The native LP matches are already products of raw rows and contribute no additional rows. We evaluated the following nested spaces on exactly the same position prefixes.

1. **Private residual keys.** The two signs share the numerical base primes. A leftover L must occur an even number of times within its own sign.
2. **Shared residual keys.** A leftover L may cancel with the same L from either sign.
3. **Shared numerical prime keys.** A prime leftover may also cancel against the same prime anywhere in either family’s base. A composite L remains a whole residual key.
4. **Full factorization.** All leftover factors enter with their actual numerical prime and multiplicity. This detects additional squares involving unequal factorizable residuals if present.

For a given key that must occur an even number of times, the differences of the second and later occurrences with the first are a basis for even selections. Within each side these vectors become available only after both source rows have arrived. A key shared by both sides leaves at most one additional anchor vector per side, charged when it is available. This implements the exact quotient at every prefix and avoids quadratic pairing. A prime occurring in some other row's base, or in a composite residual under full factorization, retains an ordinary numerical column to preserve cancellation with that row. Native time spent on obtaining the partials is already represented in the physical source prefixes. Additional matching, factorization of composite residuals and elimination costs are free in this experiment.

## Native 96-bit results

| Policy | Fixed + | Fixed − | Best single per input | Best pooled allocation per input | Equal halves, pooled | Additional productive rectangles over preceding policy |
|---|---:|---:|---:|---:|---:|---:|
| Private residual keys | 6,352,950 | 7,890,450 | 5,787,150 | 5,787,150 | 10,836,300 | 0 relative to native accepted rows |
| Shared residual keys | 6,352,950 | 7,890,450 | 5,787,150 | 5,787,150 | 10,393,500 | 9 |
| Shared numerical prime keys | 6,352,950 | 7,890,450 | 5,787,150 | 5,787,150 | 10,393,500 | 1 |
| Full factorization | 6,352,950 | 7,890,450 | 5,787,150 | 5,787,150 | 10,393,500 | 0 |

All work columns sum physical positions over the eight inputs. Equal halves accumulated in separate matrices took 11,574,300 positions in every model. Sharing complete leftover keys reduced the pooled equal-halves count by 442,800 positions (4.09%) and advanced the first equal-halves split on three of eight inputs. Nine newly productive rectangles spanned six inputs. Linking prime leftovers to the actual union base added one rectangle on a seventh input. All ten outcomes have explicit original raw-row products, square roots and proper gcds. Completely factoring the composite leftovers changed no further productivity decisions. [Per-input optima](mixed_partial_summary.tsv) · [Prefix decisions](mixed_partial_prefixes.tsv) · [Witnesses](mixed_partial_witnesses.json)

The tenth witness needs a negative-family leftover 2,417 and a positive-family base exponent of one at 2,417. With 442,800 positive positions and 793,350 negative positions, its 121 selected rows split the hexadecimal input b76cccb9be374b31299f3efb into e91be84404df and c96fe4b60d65. Treating those occurrences as different labels prevents this split at that prefix.

Under full factorization, every input attained its cheapest productive allocation with one sign. The least overhead of a genuine mixed-corner allocation relative to the best single family on the same input was 51.13%. These conclusions concern the recorded physical trajectories, their original batch release times, the two fixed multiplier choices and the native admission policy. Additional rows before the native sieve threshold, different geometry or earlier public release of individual rows would be different experiments. The reported gains are work counts measured in painted positions.

## Independent verification

The primary implementation uses the archived CRT character on the labeled synthetic input and the weighted prefix-rank calculation. It never supplies a label to the native sieve. For each newly productive corner it reconstructs a signed positive integer square and nontrivial gcd from the raw roots, without the labels. [Analyzer](mixed_partial_analyze.py)

The independent implementation reads raw rows without compressing residual groups. It builds a basis of the ordinary prime-parity kernel without the factor labels. For each basis dependency it determines the factor-producing bit with an integer square root and a gcd. Extending that linear character to source rows also gives the correct character on each more restrictive kernel. Unweighted elimination on the formal columns then verifies the last unproductive and first productive negative prefix for each positive prefix. Monotonicity covers every budget between the two. Across both widths and all four policies, 500 boundary checks independently covered all 1,796 decisions. All ten saved witnesses also reproduced. [Independent verifier](mixed_partial_verify.py) · [Counts](mixed_partial_checks.tsv)

From this directory, `python3 -B mixed_partial_analyze.py` rebuilds the policies and `python3 -B mixed_partial_verify.py` verifies the decisions and witnesses.
