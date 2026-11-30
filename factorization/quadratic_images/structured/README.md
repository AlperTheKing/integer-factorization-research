# Quartic-family word factorization

On the 993 even parameters from 64 through 2048, recovering the quartic
parameter and restricting trial divisors reduced extraction time by a
factor of 3.62 compared with an ordinary wheel. FLINT completed the
same extractions 1.59 times faster than the restricted wheel. With a
common A4 check of each distinct factor and an exact product check,
the restricted wheel took 4.0% more total time than FLINT.

| Mean µs per integer | Ordinary wheel | Quartic wheel | FLINT |
|---|---:|---:|---:|
| Factor extraction | 6.515 | 1.798 | 1.134 |
| Extraction with A4 and product checks | 21.877 | 17.105 | 16.452 |
| Composites only, extraction | 8.307 | 2.245 | 1.389 |
| Composites only, including checks | 23.388 | 17.271 | 16.425 |

Each number contributes the median of its six resident calls to each
mean. Across the six full passes the restricted-to-FLINT extraction
time ratio ranged from 1.576 to 1.625. The prespecified parameter
bands gave ratios of 0.969, 0.906, 1.009 and 1.803 in increasing
order. Including output checks gave 0.999, 0.994, 1.002 and 1.067.
The fastest relative band was 256–510. In that band all six extraction
passes favored the restricted wheel, and the two complete timings
differed by 0.6% in the median-based summary. Values near one depend
on timer resolution and machine variation. The bands contain different
integers and give no per-number switch threshold. [Summary and six
pass-level ratios](summary.tsv) · [Fixed protocol](protocol.md)

For N = t⁴ − 10t² + 1 and even t ≥ 4, the identities
(t² − 1)² ≡ 8t² and (t² + 1)² ≡ 12t² modulo N give square roots
of 2 and 3 modulo every prime divisor. Quadratic reciprocity leaves
the two classes ±1 modulo 24. Also (t − 1)⁴ < N < t⁴, so the
restricted arm can recognize the family from N using two exact integer
square roots and substitution. This cost is in both clocks. Both Rust
wheels share the same deterministic FLINT word primality stopping rule.
[Derivation](../sign_transfer.md) · [Rust source](bench.rs)

The panel covers 24–44-bit values, 220 primes and 773 composites.
All 17,874 outputs matched the reference's sorted prime powers. An
independent Eratosthenes list and ordinary trial division proved all
1,396 distinct returned primes outside the timers. A4 returned 712
prime verdicts and 684 probable-prime verdicts. The inclusive timer
accepts either positive verdict and verifies the exact product. The
independent exact certification and comparison with reference powers
are outside this timer. All 13 inputs with a repeated prime factor
matched in multiplicity. Each compressed factor token is
`prime^exponent@A4-verdict` with 1 for prime and 2 for probable.
[Factor ledger](factors.tsv.gz) · [All individual timings](timings.tsv.gz)

## Reproduction

The single-process run used an Apple M5 Max, macOS arm64, rustc
1.100.1, FLINT 3.7.0-dev commit
`7ba1360cd9a71a7a3e226c267dd713ab30e1d410`, and the pinned A4 v2
bridge at AsalCheck revision `c2f7a3f89502dad6950535a50326cb00618bf7d9`.
The Rust build disabled loop and SLP vectorization. FLINT used its
installed word-factorization build. macOS scheduled the single caller.
No core affinity or CPU-frequency lock was applied. The protocol
SHA-256 at run time was
`3ee5acf81533d901aa04199b54e4e11035db91824f93865cdc4a15dcca2c9332`
and the Rust source SHA-256 was
`f9abcf93cae9b7fdaf05aec59deb39a45ee6adca5cf303a70412746722ba6f1b`.
[A4 bridge build](../../reference104/pairproof/a4_build.py)

From this directory on a 64-bit Unix host, set FLINT_LIB and A4_LIB
to the directories containing the two shared libraries. The FFI
uses the 64-bit FLINT 3.7 word factor struct. To reproduce these
timings in a new directory and regenerate the table, use the commands
below. Run analyze.py next to both compressed result files.

```sh
rustc --edition=2024 -C opt-level=3 -C target-cpu=generic \
  -C no-vectorize-loops -C no-vectorize-slp \
  -L "native=$FLINT_LIB" -L "native=$A4_LIB" \
  -C "link-arg=-Wl,-rpath,$FLINT_LIB" -C "link-arg=-Wl,-rpath,$A4_LIB" \
  bench.rs -o /tmp/quartic-control
mkdir -p /tmp/quartic-results
cp analyze.py /tmp/quartic-results/
cd /tmp/quartic-results
/tmp/quartic-control factors.tsv > timings.tsv
gzip -nf factors.tsv timings.tsv
python3 analyze.py
```
