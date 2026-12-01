# Exact signed multiplier and modular root computation

The signed multiplier score uses 31 odd primes and 105 candidates. For any eligible signed multiplier k and odd prime p the symbol of kN is the product of the two individual quadratic characters. The zero case remains a separate weight. A 31-bit mask stores negative characters, a second mask stores zeros, and XOR combines the signs. Negative multipliers use the fixed character mask of −1. Walking the set bits in ascending order adds precisely the original nonzero weights in the same floating-point order. Each candidate starts with the same native logarithmic penalty. The strict winner comparison and the upstream list order preserve ties. These identities are elementary properties of the Legendre symbol. [Rust kernel](kernel.rs) · [Source integration and table construction](build.py)

The root variant combines the quadratic-residue check and the native Tonelli–Shanks root. For p congruent to 3 modulo 4, compute r = x raised to (p+1)/4 modulo p. The original result is r when its square equals x. For p congruent to 1 modulo 4, write p−1 = q times 2 raised to s with odd q. From h = x raised to (q−1)/2, the usual initial values follow as r = hx and t = hr. The initial c is the q-th power of the first quadratic nonresidue in the native search order. If t has full 2-power order, x is a nonsquare. Otherwise the standard loop has the same initial state and takes the same steps as the upstream routine. Its returned root has the same orientation. Changing orientation could alter later polynomial families. Zero residues and primes outside this bounded table use the original handling. [Exhaustive orientation check](exhaustive.c)

For the bounded multiplication, v = ab fits in 32 bits because p < 16,384. Using floor(2³²/p) gives a quotient estimate at most one below floor(v/p), so one conditional subtraction suffices. The selector tables and native logarithm constants take 4,052 logical bytes. The initial-c array takes 3,800 bytes. They depend only on small primes and multiplier candidates. The arrays of signs and roots are generated at build time, and the native table of logarithm constants is filled at library initialization. [Compiler versions, source and table digests](build.json)

The comparison builds the same upstream 128-bit engine, 208-bit engine and original complete wrapper for all arms using an adapter that accepts only an index into the 61 supplied labelled products. The arithmetic variants replace two bounded setup computations inside a temporary copy of VO208. All helper arithmetic kernels are written in Rust. The default builds use ordinary compiler optimizations, and the scalar builds disable loop and SLP vectorization in both languages. The six full services reproduced the same signed multiplier, native work counters and divisor on all 61 inputs. The prime list and the orientations of its first 498 odd roots were additionally fingerprinted under positive-only and signed multiplier selection. The exhaustive native comparison checked all **14,582,740** nonzero residues of the bounded odd primes, including **7,291,370** oriented roots. Independent kernel tests also matched 8,192 stock rankings on odd inputs through 8,191. These included 6,198 cases with a score-base prime dividing the input. Eight deliberately tied scores checked the first-admissible signed choice in each odd residue class and sign mode. [Fixture comparisons](check.json) · [Exhaustive result](exhaustive.json) · [Complete service measurements](../bench/README.md)

## Isolated kernels

On the thirty fresh inputs, ordinary compiler builds reduced the signed rank from **18.078 µs** per number to **0.720 µs**. The rank plus a scan that computes and fingerprints the first 498 odd factor-base entries dropped from **91.231 µs** to **35.566 µs**. The scalar results were 18.416 to 0.779 µs for ranking and 91.364 to 35.468 µs for the combined scan. These are medians of twelve batch means. Each repetition shuffled the thirty input indices and the twelve method/phase combinations. The stock and modified checksums agreed throughout. The isolated scan writes a digest instead of filling the native factor-base records; full-service clocks use the original records. Library setup, table generation and the rest of the sieve have separate costs. [All isolated observations](kernels.tsv) · [Timing driver](isolate.py)

## Reproduction

Build the fixed services in a fresh temporary directory using the externally supplied VO source folder. Only fixture numbers are compiled into the shared adapters.

```sh
python3 -B build.py --vo "$VO_SOURCE" --out "$BUILD" > build.json
python3 -B check.py --out "$BUILD" > check.json
clang -O3 -I"$VO_SOURCE" exhaustive.c "$BUILD/libkernel_default.a" -lm -o "$BUILD/exhaustive"
"$BUILD/exhaustive" > exhaustive.json
python3 -B isolate.py --out "$BUILD" > kernels.tsv
```
