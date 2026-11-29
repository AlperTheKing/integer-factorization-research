# How much can two large primes save in the native sieve?

For 198 synthetic balanced semiprimes of 72–104 bits, the stock Kleinjung sieve emitted 109,643 survivors across 15,853 polynomials. Fully factoring each signed survivor yielded 106,239 distinct sources within their respective input and attempt. Exactly 19,122 were smooth over the native factor base, and the other 87,117 all had a **single** remaining prime factor. This particular survivor stream contains zero double-large-prime edges. Nine integers admitted an earlier factor if every qualifying one-large-prime candidate was retained. The summed first productive polynomial changed from 14,687 to 14,654. [Per-input factors and earliest productive batches](../results/lp104-graph.tsv) · [Input and native schedule](../results/lp104-trace.tsv)

We widened the score threshold by approximately three bits on the first 33 inputs of seed 104471, one per bit width. Every previous survivor remained in the same polynomial. The total count increased from 18,014 to 39,586. After deduplicating, 3,154 sources were smooth and 35,227 had a single remaining prime. The extra candidates produced an earlier factor on every input in this subset. The first useful polynomial required about 18% fewer polynomial batches but 80% more survivor inspections than native acceptance. These are exact work counts, with each count taken at the end of the first productive batch. Actual collection, cofactorization and matrix recovery take additional time. [Widened scan parameters and counts](../results/lp104-relax-trace.tsv) · [Per-input widened results](../results/lp104-relaxed-graph.tsv)

| Policy on these same 33 inputs | Sum of first productive polynomial indices | Scanned candidates up to those polynomials |
|---|---:|---:|
| Stock threshold and native accepted rows | 2,657 | 16,686 |
| Stock threshold and true one-large-prime rule | 2,646 | 16,637 |
| Widened threshold and true one-large-prime rule | 2,189 | 30,036 |
| Widened threshold and true two-large-prime rule | 2,189 | 30,036 |
| Widened threshold and unrestricted factorizations | 2,189 | 30,036 |

The true one- and two-prime rules admit all original native rows, plus every eligible survivor whose residual has at most one or two prime factors counted with multiplicity, respectively, each below 2²⁰. The full-factorization rule also admitted 801 residuals above the bound on the widened scan, creating just two additional dependencies in total. It yielded the same first factor-producing batch on every input. On other polynomial families, larger inputs and wider thresholds, the distribution of residuals can change. [All five policies and work ratios](../results/lp104-graph-summary.txt)

## Verification

The trace contains the native base primes including the multiplier and A divisors, each survivor’s left-hand integer y, signed right-hand integer v and the native acceptance bit. For every row we verify y² ≡ v modulo N, remove base factors with multiplicity, fully factor the remainder using FLINT, prove each remaining prime and check reconstruction. Duplicate sources within an attempt can contribute only a trivial square congruence and are coalesced at first admission to each policy. The native control treats an accepted residual as an opaque label, which exactly reproduces its pairing rule. At every native solve we match both the matrix column count and the nullity. [Extractor](trace.py) · [Residual factorization helper](graph_factor.c) · [Signed matrix replay](graph.py)

For every independent dependency discovered during replay, the product of the signed v values is checked to be a positive integer square. Both gcds with the product of the corresponding y values are evaluated modulo N. For two distinct odd prime factors, the sign difference between these square roots at the two prime fields defines a binary character of the dependency space. Therefore the earliest factor-producing basis vector identifies the earliest prefix admitting any factor. We separately check the character using the known synthetic prime labels and verify it against both gcds for every basis vector. An independent weighted spanning-forest routine builds the large-prime graph with single-prime edges to 1, two-prime edges, and square loops. It eliminates the base parities of the fundamental cycles. At *each* polynomial boundary its nullity and productivity agree with the full matrix. The small test suite enumerates every subset of every prefix of two signed fixtures, including a three-edge cycle that gives factor 11 of 77. [Field character](../subsum104/unrestricted_oracle.py) · [Spanning-forest implementation](graph_cycle.py) · [Exhaustive fixture](graph_check.py)

## Reproduction

Run in this directory, with the same exported library and YAFU variables as in the parent experiment. The stock and widened traces have respective SHA-256 digests `101884a2a2b2bb9f2014144e59b41a9d54d07464366b786d06ae994d2f5a6f93` and `adfad6e48a41428f72c0938c33f701f0df88cb6fb3a91b6d182577448a8c3141`. All work here is offline, on the original polynomial schedules.

```sh
out=/tmp/asal-lp104-graph-repro
mkdir -p "$out"
python3 -B trace.py build "$YAFU_SRC" "$out/native" "$GMP_PREFIX"
python3 -B trace.py run "$out/native" ../results/lp104-inputs.tsv "$out/native.trace" "$out/native.tsv"
python3 -B trace_relax.py build "$YAFU_SRC" "$out/relaxed" "$GMP_PREFIX"
python3 -B trace_relax.py run "$out/relaxed" ../results/lp104-inputs.tsv "$out/native.trace" "$out/relaxed.trace" "$out/relaxed.tsv"
cc -O3 -I"$FLINT_PREFIX/include" -I"$GMP_PREFIX/include" -I"$MPFR_PREFIX/include" graph_factor.c -L"$FLINT_PREFIX/lib" -lflint -o "$out/factor"
python3 -B graph.py ../results/lp104-inputs.tsv "$out/native.trace" "$out/factor" > "$out/native-graph.tsv"
python3 -B graph.py ../results/lp104-inputs.tsv "$out/relaxed.trace" "$out/factor" --prefix 33 > "$out/relaxed-graph.tsv"
python3 -B graph_summary.py "$out/native.tsv" "$out/native-graph.tsv" "$out/relaxed-graph.tsv"
python3 -B graph_check.py
```
