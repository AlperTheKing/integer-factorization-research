# Reusing MPQS sieve scores across polynomials

The existing scalar solver builds a short periodic table for small primes every time the polynomial changes. With the same leading coefficient $A$, a change in $B$ rotates that table. Caching the table reduced the mean complete factorization time from 265.47 to 258.39 microseconds in the matched experiment on 132 certified balanced 72–104-bit inputs. A second experiment extended periodic tables to more primes. All three tested table sizes increased complete time. The two experiments used different timing protocols. Each result uses its own paired controls. [Small-prime cache, byte checks and full timings](native.md) · [Ordinary-prime alignment counts](alignment.md)

## Two translated streams for distinct roots

Let $S$ be a bundle of distinct odd ordinary factor-base primes, each with two roots $a_p,b_p$ in physical sieve coordinates. Let $w_p$ be its byte-valued native weight and $M=\prod_{p\in S}p$. Store one period of

$$
W(t)=\sum_{p\in S,\ p\mid t} w_p .
$$

Use the Chinese remainder theorem to choose $u\equiv a_p\pmod p$ and $v\equiv b_p\pmod p$ simultaneously for all $p$. At position $i$, $W(i-u)+W(i-v)$ is the ordinary sieve contribution of the bundle. Each prime contributes precisely at its own two roots. The root orientations may be chosen independently for each prime. The table depends only on the primes and weights, while the two offsets change with the polynomial. This identity also holds for a repeated root when the reference counts that root twice. Updating $A$ can change both offsets without invalidating the table.

The implementation materializes $M+L$ bytes for interval length $L$. It reads the two contributions contiguously and adds eight independent byte scores at a time in one scalar 64-bit word. The code preserves wraparound within each byte, including incoming values above 127. Rust and C builds disable both loop and SLP vectorization. The system arithmetic libraries are the same ones used by the classical reference. [Rust code and tests](branches.rs) · [Native hook and scalar build](branches_build.py)

Alford and Pomerance describe polynomial changes and updates of sieve roots. YAFU's pinned implementation already tiles the tiny-prime contributions and scatters the remaining ordinary primes. The experiment replaces the first consecutive ordinary primes after that native threshold, in the same running solver. [Alford and Pomerance](https://math.dartmouth.edu/~carlp/implementing.pdf) · [YAFU tiny-prime initialization](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/kmpqs/kmpqs1.c#L1224-L1302)

## Complete factorization measurements

Each row covers six measured passes on the same 132 inputs. Times are the means of the per-input medians. The ratio divides the time of the disabled build by that of the indicated method. The interval resamples the 132 inputs jointly for both methods. The standalone classical control and TinySIQS128 run under the same process rotation. [Procedure](branches_protocol.md) · [All input timings](branches-runs.tsv) · [Per-seed summaries](branches-summary.tsv)

| Method | Wall, µs | Thread CPU, µs | Disabled / method, 95% paired interval |
|---|---:|---:|---:|
| Classical MPQS | 294.99 | 295.07 | 0.994 [0.988, 1.000] |
| Same binary, extension disabled | 293.25 | 293.29 | 1 |
| Two streams, $M\le 1024$ | 298.43 | 298.45 | 0.983 [0.978, 0.988] |
| Two streams, $M\le 4096$ | 296.99 | 297.06 | 0.987 [0.982, 0.993] |
| Two streams, $M\le 32768$ | 297.54 | 297.56 | 0.986 [0.981, 0.991] |
| TinySIQS128 | 338.96 | 338.94 | 0.865 [0.841, 0.890] |

Both returned prime factors matched the manifest in all 4,752 measured calls. Before timing, each cap passed a separate audit of all 37,015,552 ordinary score bytes in 9,625 polynomials. The caps handled on average 1.95, 2.35 and 2.96 primes per polynomial respectively. Peak process RSS for the disabled build ranged from 4,063,232 to 4,079,616 bytes. For the largest cap it was 4,390,912 bytes on both passes. These results favor the original ordinary-prime scatter on this panel. [Byte comparisons and coverage](branches-audit.tsv) · [Process memory](branches-rss.tsv)

## Reproduction

Build the matched TinySIQS128 binary as in the reference study. The branch build checks the YAFU revision and builds the stock and classical controls using the same C compiler flags as the new code. Use an output directory outside the upstream checkouts. The verification run writes a ledger. The timing run writes the observations, summary and RSS data. [Matched reference build](../reference104/build_no_vector.sh) · [Driver](branches_bench.py)

~~~sh
src=factorization/period104
manifest=factorization/reference104/replication-inputs.tsv
python3 -B "$src/branches_build.py" "$YAFU_SRC" "$OUT" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
rustc --edition=2021 --test -C opt-level=3 -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp "$src/branches.rs" -o "$OUT/branches-tests"
"$OUT/branches-tests" --test-threads=1
python3 -B "$src/branches_bench.py" "$manifest" "$OUT" "$TINY_SERVICE" "$OUT/results" --audit
python3 -B "$src/branches_bench.py" "$manifest" "$OUT" "$TINY_SERVICE" "$OUT/results"
~~~
