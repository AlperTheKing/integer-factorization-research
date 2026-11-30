# Where a quadratic sieve must combine relations on balanced 120-bit products

All sixteen independently generated 120-bit semiprimes in two panels had a factor-producing square among the SIQS positions examined. On the first eight, even granting the exact stopping half and free relation recovery, the measured native setup, sieve fills and A4 factor checks took **264.1 µs**, against **1,359.5 µs** for the matched complete scalar service. This is an optimistic **5.15×** ratio for this search order and implementation. The experiment identified an obstacle to a larger speedup even when the arithmetic admits an early factor. [Paired timings and confidence intervals](prefix.md) · [Independent holdout](fresh.md)

## Which positions yield a factor

Each polynomial provides congruences $u_i^2\equiv v_i\pmod N$. A set of rows with positive square product of the signed $v_i$ supplies $Y=\sqrt{\prod_i v_i}$. A proper gcd of $\prod_i u_i-Y$ with $N$ splits the input. The tests below count an input only when such a gcd yields a verified factor. Each returned pair was checked against its exact product and independently certified primes. The A4 v2 primality test runs in prime-expected mode at the per-composite target $2^{-128}$. [Square witnesses](wide.md) · [A4 build and guarantees](../pairproof/README.md)

The first panel covers the first quarter of each archived native run, rounded up to a whole half per input. A second panel used two new seeds and a fixed 48 halves per input. At a bound $B$, every prime outside the native base that occurs with odd valuation must be at most $B$. Higher even powers can occur. The half-local rule additionally requires every odd label above the half width to have another odd occurrence in that half, and grants knowledge of all such occurrences at no cost. At 120 bits the half width is 30,000. [Rank protocol](bounded_protocol.md) · [New seeds and fixed horizon](fresh_protocol.md)

| Eligible relations | First eight, 11.76 million coordinates | New eight, 11.52 million coordinates |
|---|---:|---:|
| Half-local, bound 131,071 | 0/8 | 0/8 |
| Cross-interval, bound 131,071 | 7/8 | 3/8 |
| Arbitrary odd prime labels | 8/8 | 8/8 |

All sixteen half-local matrices had nullity zero. With unrestricted labels, first productive positions totaled 7,917,302 in the original panel and 8,701,093 in the new one. A separate product/remainder implementation removes rows with a private nonsquare cofactor before factoring shared components. At the bound 131,071 it agreed exactly with the Rust prime sieve on each original 120-bit input's core size, nullity, first productive position and gcd. Two unbounded large primes per row split three of the original eight. Three primes each at most 262,144 split all eight. Triple-large-prime MPQS has a published implementation. [Full count and bound sweep](wide.md) · [New inputs and verifier](fresh.md) · [Leyland et al., *MPQS with Three Large Primes*](https://doi.org/10.1007/3-540-45455-1_35)

## Combining different slopes

To identify which intervals must communicate, the Rust sieve enumerates bounded square classes by visiting the modular roots of each prime and removing complete valuations from the exact polynomial norm. For the following comparison it retains all eligible rows. We assign each prime $p>W$ a separate parity column for each group, where $W$ is the physical width. Any dependency in this refined matrix cancels the original rational primes after groups merge. Merging groups can add dependencies. Smaller primes and the sign always have shared columns. Each of the eight 120-bit moduli used two distinct slopes $dA$. [Bounded enumeration](bounded.rs) · [Grouped elimination](groups.py)

| Sharing of primes above the width, bound 131,071 | 80-bit productive / 8 | 120-bit productive / 8 | 120-bit total nullity |
|---|---:|---:|---:|
| Within the same half | 4 | 0 | 0 |
| Both halves of the same polynomial | 5 | 0 | 0 |
| All polynomials of the same slope | 8 | 3 | 307 |
| All polynomials of the input | 8 | 7 | 2,015 |

An independent elimination proceeds in physical order with a CRT sign bit computed from the certified factors. It uses every eligible row and independently reproduces all 112 reported bounded and grouped nullities and first productive positions. Factor labels enter this check and the verification of outputs. The integer-square search obtains its factors from the polynomial rows themselves. [Grouped ranks](groups.tsv) · [Bounded ranks](bounded.tsv) · [Independent sign check](sign_check.py)

In a further retrospective test we enabled cross-slope matching in increasing prime order. For six of the seven globally productive inputs, attaining the **same earliest coordinate** required enabling 96.9–99.8% of the candidate primes in this ordering. A candidate occurs in eligible rows on both slopes in the prefix. On the seventh input one slope already sufficed. The cutoffs describe this ordered policy. An individual witness may use a much smaller subset. [All thresholds and candidate counts](bridges.tsv) · [Monotone search](bridges.py)

## Complete scalar references and the cost of the local operation

Every complete method received the same moduli, used its general search path and checked both returned factors with A4 v2. Ten rotated timings per input included each normal search and its checks. Times are means of per-input medians, in milliseconds on the measured arm64 machine. The two panels have eight inputs apiece at 120 bits. Machine-wide load was uncontrolled. [Complete archived calls](controls.tsv) · [Complete fresh calls](controls_holdout.tsv) · [Reference runner](../cofactor_strategy/engine.md)

| Complete one-worker search | Original | New |
|---|---:|---:|
| Retained TIFA | 1.651 | 1.860 |
| Stock TIFA | 1.765 | 1.982 |
| msiqs | 1.704 | 2.003 |
| PARI | 4.751 | 4.719 |
| FLINT | 5.457 | 5.571 |

A separate, matched one- versus two-worker run on the new inputs gave **1.761 vs 1.262 ms** with retained general TIFA and **1.869 vs 1.317 ms** with stock general TIFA. Both workers cooperate on one modulus. This comparison used a separate rotation from the scalar table. [Two-worker calls](controls_parallel.tsv) · [Wall and CPU times](controls_parallel_summary.tsv)

For one polynomial with slope $m=dA$, the difference between the two roots modulo a splitting prime is $2\sqrt{kN}/m\pmod p$, independently of the polynomial shift. Testing its distance before projecting the roots found the same 419,887 pairs in the original 120-bit windows. It reduced the scalar pair enumeration from **4.260 to 3.758 ms**. The output is the complete set of local pairs in the chosen band. The local rank experiment above measures what those pairs can establish. [Identity, prime band, storage and raw measurements](mirror.md)

A lossless two-worker matrix implementation keeps pivots for worker-private columns on the worker and sends the remaining rows to a global merge in original coordinate order. It reproduced the 687 independent dependencies and the same three first productive positions on the new panel. With identical singleton removal and a prepared CRT sign bit, the best matched scalar global implementation took 593.09 µs, sequential partitioning took 597.91 µs and two workers took 574.10 µs. This 1.033× matrix-stage ratio (paired 95% interval 1.019–1.048) includes column discovery and joining the workers. The measured stage receives the already extracted rows and a sign bit computed from the known factors. [Exact decomposition, memory and replication](shard.md)

The separate optimistic native comparison uses the original balanced 0.5.1 control on both sides. All 320 visited halves across the 80- and 120-bit panels matched the archived coefficients, signs, widths and thresholds. Removing even the fill time leaves 147.30 µs for native setup and the two A4 calls at 120 bits. Against 1,359.47 µs for the full matched search the point estimate is 9.23× (paired 95% interval 8.27–10.12). The measured earliest-prefix result including fills gives the tighter 5.15× ratio (4.85–5.41). These measurements apply to the observed native setup, full-half fills and polynomial order. [Native timing method](prefix.md) · [Setup and factor checks alone](setup_budget.tsv)

## Reproduction

Run from this directory with the scalar Rust compiler, Python 3 and the published A4 bridge. The linked component pages give the additional GMP/FLINT builds and the generation commands. Input-specific polynomial construction, relationship extraction and the matrix are separate phases in these diagnostics. Only the general reference rows and the matched complete native control time the full search.

~~~sh
rustc --edition=2021 -C opt-level=3 -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp bounded.rs -o /tmp/qs-bounded
rustc --edition=2021 --test bounded.rs -o /tmp/qs-bounded-test
/tmp/qs-bounded-test
out=$(mktemp -d)
python3 -B bounded.py /tmp/qs-bounded "$A4PAIR_LIB" "$out"
python3 -B groups.py /tmp/qs-bounded "$out"
python3 -B bridges.py /tmp/qs-bounded "$out"
python3 -B sign_check.py /tmp/qs-bounded "$out"
cmp "$out/bounded.tsv" bounded.tsv
cmp "$out/groups.tsv" groups.tsv
cmp "$out/bridges.tsv" bridges.tsv
python3 -B controls.py "$RUNNER" "$A4PAIR_LIB" "$PAIRPROOF_REFERENCES" "$TUNING_GRID_DIR" "$EMPTY_GRID_DIR" "$out/original"
python3 -B controls.py "$RUNNER" "$A4PAIR_LIB" "$PAIRPROOF_REFERENCES" "$TUNING_GRID_DIR" "$EMPTY_GRID_DIR" "$out/new" --panel fresh-inputs.tsv
python3 -B controls.py "$RUNNER" "$A4PAIR_LIB" "$PAIRPROOF_REFERENCES" "$TUNING_GRID_DIR" "$EMPTY_GRID_DIR" "$out/parallel" --panel fresh-inputs.tsv --parallel
~~~
