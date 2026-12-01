# Exact candidate norms

The eight captures contain 1,023,908 high-bit candidate positions through the first stock split. Each row in `factors-I.tsv.gz` corresponds to one position, in native order. Size and frequency estimates from these rows apply to this fixed population. [Input and capture](../trace/capture.py) · [Output counts and digests](output.tsv)

For physical position `pos`, let `t = pos − 30720`, `X = |2At+B|` and `Q = (2At+2B)t+C`. The captured polynomial satisfies `B²−2AC = kN`, so `X²−kN = 2AQ`. The generator checks the polynomial identity for every ordinal. It also checks that the leading factor `2A` splits completely over that fixture's native factor base.

| Column | Value |
|---|---|
| ordinal, pos | Zero-based polynomial ordinal, then physical position in that polynomial's native array |
| x, negative | X as a positive magnitude (or zero), then 1 if Q is negative and 0 otherwise |
| base | Complete multiplicities of the primes from the fixture's factor base in 2A·abs(Q) |
| residual | Positive cofactor after full factor-base division |
| exterior | Complete prime factorization of residual |
| stored | 1 if the native implementation stored the relation |

Factor lists use ascending decimal prime values, commas between primes, `p^e` for exponent e greater than one and `-` for the empty product. The sign bit is a separate parity column. Taking odd exponents from both lists yields the exact parity of the signed square difference.

The Rust replay removes all powers of each native base prime and checks reconstruction of every absolute Q. FLINT factors the remaining cofactor and runs its deterministic primality check on every returned prime. The replay checks their product against the residual and checks every stored row against both exterior labels in the native trace. The recorded digests identify the gzip files produced here.

To reproduce the eight tables, set `FLINT_PREFIX` to an installed FLINT prefix and, for non-system dependencies, set `GMP_PREFIX` and `MPFR_PREFIX`. Run `python3 run.py 0 1 2 3 4 5 6 7` in this directory. The replay checks the fixed input digests before reading polynomials. The offline FLINT work supplies labels for the comparison and contributes no timed factorization calls.
