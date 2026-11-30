# Holdout on eight new 120-bit balanced products

Two new seeds produced eight 120-bit products of distinct 60-bit primes. PARI certified each prime. The fixed first 48 half-intervals contributed 1,440,000 positions per input, 11,520,000 in all. Original one-thread TIFA trajectories lasted 172–264 halves, totaling 1,789. All three policies saw the same coordinates, in the same physical order. Regenerating the labels, native trajectory lengths and compressed coefficients reproduced their archived files byte for byte. [Prespecified protocol](fresh_protocol.md) · [Labels](fresh-inputs.tsv) · [Native lengths](fresh-lengths.tsv) · [Compressed coefficients](fresh-frames.txt.gz)

| Policy | Inputs split out of eight | Total nullity | Physical positions through first factor or exhaustion |
|---|---:|---:|---:|
| Half-local companions, bound 131,071 | 0 | 0 | 11,520,000 |
| Global, bound 131,071 | 3 | 687 | 11,088,584 |
| Global, unrestricted | 8 | 11,687 | 8,701,093 |

The half-local rule lets an exterior prime larger than the half width through when its odd valuation has a companion somewhere in the same half. It can use later coordinates and companions outside the size cap, and retained rows can still combine across halves. On the earlier eight 120-bit inputs, the global cap 131,071 yielded seven splits in variable-length windows covering the first quarter of each native trajectory. On this fixed 48-half holdout, it yielded three. Charging every miss its complete window gives a prefix count and leaves those inputs requiring fallback work. The capped matrix's nullity of 687 counts independent square congruences, including those whose gcd is trivial. [All core sizes and first positions](fresh-rank.tsv) · [Position witnesses](fresh-witnesses.tsv.gz) · [Earlier panel](wide.md)

The bounded Rust sieve and unrestricted product/remainder tree use the published polynomial frames. Every productive witness is checked again by reconstructing its signed norm product, integer square root and proper gcd. The rank calculation checks the factor pair against PARI's labels and calls A4 v2 at target 128 on both factors. The binary that emitted the native trajectories had SHA-256 a47e45afeb33d176e568d909f3ea6c006752255d5fa0b97222eaac5163adf15d. [Capture source and build](../../tifa104/cofactor_window.py) · [Panel, replay and verifier](fresh.py)

## Reproduction

Set CAPTURE to the instrumented TIFA 0.5.1 executable documented above, and PARI_LIBRARY to the PARI shared library. Set PRIVATE to the wide GMP/FLINT helper and A4PAIR_LIB to the pinned A4 bridge. The committed frames allow rank and witness verification without rebuilding the capture executable.

~~~sh
rustc --edition=2021 -C opt-level=3 -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp bounded.rs -o /tmp/qs-fresh-bounded
python3 -B fresh.py prepare /tmp/qs-fresh-inputs "$PARI_LIBRARY" "$CAPTURE"
python3 -B fresh.py rank bounded /tmp/qs-fresh-inputs /tmp/qs-fresh-rank "$PRIVATE" /tmp/qs-fresh-bounded "$A4PAIR_LIB"
python3 -B fresh.py rank unrestricted /tmp/qs-fresh-inputs /tmp/qs-fresh-rank "$PRIVATE" /tmp/qs-fresh-bounded "$A4PAIR_LIB"
python3 -B fresh.py finish /tmp/qs-fresh-inputs /tmp/qs-fresh-rank
python3 -B fresh.py verify . fresh-rank.tsv fresh-witnesses.tsv.gz
~~~
