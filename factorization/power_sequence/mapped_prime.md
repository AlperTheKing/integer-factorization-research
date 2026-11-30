# Reusable offline primorials for both 28-bit controls

The generator computes the six cumulative prime products of the original reference with GMP, writes their significant limbs to a temporary file, flushes and synchronizes it, then atomically installs the file. This separates one-time generation from per-process startup. The public repository stores the generator, build parameters and SHA-256 receipt. Reproduction requires generating the table once at the benchmark site. [Generator](mapped_prime_generate.c) · [Build and resource accounting](mapped_prime_build.py)

The file has a 200-byte native-endian header and six contiguous arrays of 64-bit GMP limbs, least significant limb first. The header contains a magic string, format version, byte-order marker, size and width of a limb, six limit/offset/length triples, entry count, and total size. The loader checks all extents against the regular file size, alignment, valid limb counts, bounds, architecture, and normalized top and bottom limbs. It creates read-only GMP views of the mapped pages. For a stable binary identity the benchmark verifies the whole-file SHA-256 outside the clocks and keeps the file immutable during all calls. [Layout](mapped_prime_table.h) · [Loader and modes](mapped_prime.c)

Mode 0 uses the exact prefix-GCD and smallest-prime functions from the original native control. The builder copies these two functions from their hashed source at compile time. Mode 1 takes the whole proper gcd, including a composite proper divisor, with the final primorial only. A gcd of one or the input itself returns a miss. Prefix mode maps the complete file. Whole-gcd mode maps only the final product's page range. The per-process clock charges setup, page faults on first use, actual gcds, and downstream verification according to the same driver boundaries as the other methods. The OS page cache can be warm across processes. [Original controls](wide_reference.md) · [Build receipt](mapped_prime_build.json) · [Generation cost and table digest](mapped_prime_generation.json) · [Arithmetic and malformed-file checks](mapped_prime_check.json)

On the benchmark host, offline generation took 5.262 s of wall time and 5.154 s of CPU time, with peak resident memory of 294,141,952 bytes. The finished file occupies 51,632,240 bytes. Across 18 inputs the checker confirmed all 72 expected outputs from the native and mapped controls, 30 in-place calls, and rejection of 13 invalid file fixtures. [Generation receipt](mapped_prime_generation.json) · [Check receipt](mapped_prime_check.json)

The default file is `/private/tmp/factor-power-sequence/primorial-28.limbs`. Set `SEQUENCE_PRIMORIAL_FILE` for another validated copy. The `pp_hidden_init_mode` and `pp_hidden` ABI matches the other probes. Pass the mapped DSO as `RESIDUE_LIB` and use the complete driver's `res1` for the prefix search or `res2` for the whole gcd.

~~~sh
python3 -B mapped_prime_build.py build
python3 -B mapped_prime_build.py generate
python3 -B mapped_prime_check.py
~~~
