# Early square dependencies below the native sieve threshold

A bounded two-large-prime class yielded a verified split on **38 of 40 fresh 80-bit balanced semiprimes** in the first 12 SIQS half-intervals. The implemented enlarged sieve spent **96.86 µs per number on root setup, projection and marking alone**. The existing combined TIFA 0.5.2 package completed the same factorizations in **83.34 µs**. This measurement rules out a speed improvement from this implementation on this panel even with free relation recovery and linear algebra. [Per-input certificates](square_tail-stage-certificates.tsv) · [Paired timing](square_tail-stage-project-timing-summary.tsv)

The classical quadratic sieve seeks square dependencies among polynomial values. A second prime outside the ordinary factor base turns partial relations into graph edges whose cycles can yield full relations. Lenstra and Manasse developed this method for the multiple-polynomial quadratic sieve. The question examined here is how early such dependencies become available in TIFA's actual search and what it costs to expose them on ordinary 80-bit inputs. [Silverman, *The Multiple Polynomial Quadratic Sieve*](https://doi.org/10.1090/S0025-5718-1987-0866119-8) · [Lenstra and Manasse, *Factoring with Two Large Primes*](https://doi.org/10.1090/S0025-5718-1994-1250773-9)

## Exhaustive arithmetic on the archived trajectories

The discovery panel contains the first quarter of the physical TIFA 0.5.1 half-intervals on eight 80-bit and eight 120-bit synthetic inputs. The eight narrow complete runs used 287 halves. The archived narrow windows include 75 of them, or 450,000 positions. Lowering the native score threshold by eight selected 6,658 of these positions and gave zero square dependencies on all eight. The expanded census tested every coordinate irrespective of native score. [Window definitions](cofactor_window.md) · [Polynomial coefficients](square_tail-halves.tsv) · [Earlier threshold results](cofactor-early.tsv)

For coordinate $x$, put $z=(1+q_2)x$, $u=Az+B$, $v=A((Az+2B)z+C)$. The identity $u^2-v=kN$ is exact. Strip all native factor-base primes from $|v|$, keeping the residual $r$. Rust strips each prime at its modular polynomial roots, including repeated valuations. FLINT factors each distinct narrow residual and verifies the recovered primes. The independent parity columns are the sign, the native primes and the primes occurring to an odd power in $r$. Repeatedly removing rows incident to a singleton outside prime preserves every dependency even at earlier prefixes, since every full dependency has even parity in that column. Incremental elimination follows physical coordinate order. At each new independent dependency the verifier forms the integer product of signed $v$, verifies its positive square root and checks the gcd against $N$. On these squarefree semiprimes the numerator at every coordinate is a unit. The two possible CRT sign classes then make a basis sufficient to detect the first productive prefix. [Full counts](square_tail.tsv) · [Exact rank verifier](square_tail.py)

| Narrow policy on the same 450,000 coordinates | Qualifying positions | Independent dependencies | Inputs split |
|---|---:|---:|---:|
| Smooth, square residual or repeated identical residual | 1,235 | 21 | 2/8 |
| Up to one outside prime with odd exponent, each ≤16,384 | 2,415 | 1 | 0/8 |
| Up to two, each ≤8,192 | 3,068 | 66 | 4/8 |
| Up to two, each ≤16,384 | 5,397 | 326 | 8/8 |
| Any number, each ≤16,384 | 6,757 | 796 | 8/8 |
| All integer square dependencies | 450,000 | 3,403 | 8/8 |

An independent verifier recovered all eight proper factors from the 936 recorded positions by trial division and integer square roots, using neither the matrix computation nor the reference prime labels. [Standalone witness verifier](square_tail_witness_check.py)

The eight capped splits consumed 397,151 coordinates to their first productive witnesses. The unrestricted system consumed 286,998. The capped census allows arbitrary even valuations at larger primes. Only 31 of all 450,000 residuals had any squared external prime. There were just three square residuals beyond 426 fully smooth values. At 120 bits the 11,760,000 physical positions contained one additional square residual beyond the 764 fully smooth values. The smooth/square/equal-residual policy had nullity zero on all eight 120-bit inputs. The subsequent unrestricted census found a factor on all eight inputs, with total nullity 18,950. [Wide census and independent holdout](../reference104/mirror_interval/README.md) [Bound sweep](square_tail-caps.tsv) · [Eight narrow witnesses, as 1-based physical offsets per input](square_tail-witnesses.tsv)

## Fresh panel and paid costs

The fixed policy uses 12 halves of width 6,000, with every external prime ≤16,384 and at most two distinct external primes of odd valuation. The discovery rule was selected before these 40 cases were generated. The fresh screen also bounds primes of even valuation. Ten new deterministic seeds each supply four balanced 80-bit products. PARI certifies the two prime labels. The 0.5.1 trace supplies the coefficients. The 0.5.2 combined control uses the shared narrow tuning grid. Each native trace completed with both factors and zero external fallback. The expanded class produced 35,161 distinct qualifying rows and nullity 6,527 across the 40 inputs. There were 38 verified splits and two zero-nullity windows. All 12 halves were charged for the latter. For the successful cases we optimistically grant the exact first productive coordinate even within the last half. The aggregate prefix contains 2,001,397 positions. The standalone arithmetic verifier recovered the 38 proper factors from 4,366 signed coordinates. The two zero-nullity results come from the exhaustive rank calculation. Regenerating the inputs, the native trajectories and the per-case certificate summary reproduced their original bytes. [Fresh polynomial frames](square_tail-stage-native.txt.gz) · [Fresh witnesses](square_tail-stage-witnesses.tsv) [Fresh inputs](square_tail-stage-inputs.tsv) · [Captures and split results](square_tail-stage-certificates.tsv)

| Costs included in the scalar Rust sieve | Matched complete combined, µs | Sieve phase, µs | Complete / phase, paired 95% interval |
|---|---:|---:|---:|
| Prepared coordinate progressions, byte marks and clears | 85.35 | 21.83 | 3.910 (3.783–4.056) |
| Input-specific residue lookups, polynomial projection, byte marks and clears | 83.34 | 96.86 | 0.860 (0.839–0.884) |

The paired arms ran sequentially in alternating order in eight rounds. Each time is the mean of per-input medians. Intervals resample the 40 paired medians 4,999 times. Both phases receive the native polynomial coefficients and stopping points for free. The byte sieve starts at prime 17, omits repeated prime powers, and writes the floor of the binary logarithm once per distinct active root. It grants exact identification of all eligible rows despite these omitted scores. The first timing receives ready-to-use progressions and direct indices for single-hit primes. The second uses reusable square-root and inverse tables for 1,894 primes (55.64 MiB of payload), built outside the timer. It pays for detecting split primes for each $kN$, projected roots per polynomial, reused inverses for repeated leading coefficients and 2,393,803 byte increments. Both checksums match the independently summed prime progressions. Table construction, candidate extraction, division, graph, square reconstruction and the two required fallback factorizations are omitted from sieve times. The complete control includes its regular factor validation. These are bounds for the measured implementations and distribution. [Prepared marks](square_tail-stage-timing-summary.tsv) · [Prepared-mark raw timings](square_tail-stage-times.tsv) · [Projected sieve raw timings](square_tail-stage-project-times.tsv)

## Reproduction

Run in this directory with the archived environment below, or substitute equivalent builds. The discovery verifier checks SHA-256 on the native half coefficients and on the uncompressed native low-score stream. The header of each output table defines its fields. Use an unused directory for the fresh stage output.

~~~sh
rustscalar() {
  rustc --edition=2021 -C opt-level=3 -C target-cpu=generic \
    -C no-vectorize-loops -C no-vectorize-slp "$@"
}
rustscalar square_tail.rs -o /tmp/tifa-square-tail
rustscalar square_tail_stage.rs -o /tmp/tifa-square-stage
rustscalar square_tail_project.rs -o /tmp/tifa-square-project
rustc --edition=2021 --test square_tail.rs -o /tmp/tifa-square-tests
/tmp/tifa-square-tests

oracle=/private/tmp/tifa104-cofactor-pilot/prime-oracle
python3 -B square_tail.py /tmp/tifa-square-tail "$oracle" \
  /tmp/square-tail.tsv /tmp/square-tail-caps.tsv /tmp/square-tail-witnesses.tsv
python3 -B square_tail_witness_check.py /tmp/square-tail-witnesses.tsv
python3 -B square_tail_witness_check.py --fresh

out=/private/tmp/tifa-square-stage-replication
pari=/private/tmp/asal-cm-build/pari/lib/libpari.dylib
capture=/private/tmp/tifa104-cofactor-extra/capture
grid=/private/tmp/tifa104-tune-study/trained/grid/siqs.tuning
base=/private/tmp/tifa104-packed-numerator-v3/base-balanced
for action in prepare measure project
do
  exe=/tmp/tifa-square-stage
  if [ "$action" = project ]; then exe=/tmp/tifa-square-project; fi
  python3 -B square_tail_stage.py "$action" "$out" "$pari" "$capture" "$grid" \
    /tmp/tifa-square-tail "$oracle" "$exe" "$base"
done
~~~

The factor-base stripper, the two timing kernels and the fresh protocol are independent executables or scripts. The checksum verifier and the stopping oracle run outside the timing intervals. [Root stripper](square_tail.rs) · [Direct-mark kernel](square_tail_stage.rs) · [Projected sieve](square_tail_project.rs) · [Fresh protocol](square_tail_stage.py) · [FLINT parity oracle](cofactor_prime_oracle.c)
