# Ordered small-cofactor searches

The composition accepts a positive GMP integer and returns the first discovered proper divisor. Mode 0 starts with the economical 28-bit search. Mode 1 starts with its full configuration. Both try the original two-restart FLINT Pollard–Brent probe on a miss. Mode 2 first tries the preceding 20-bit modular-image search, then the full 28-bit search, then Brent. In the complete driver these three modes use the method arguments `res1`, `res2` and `resimage`, respectively. Each method runs only on inputs passing the same public width and maximal-exponent gate. Any proper divisor undergoes the same downstream factoring and final A4 verification as the controls. [Implementation](broad_sequence.rs) · [Earlier two-probe order](sequence.md)

The selected mode initializes its own providers up front. The DSO reuses the dynamic loader and resolver from the frozen earlier Rust adapters. Full-input partial results are local to each request; the libraries share the number and the destination for a divisor. All native library loads, table construction, and allocations for the selected mode are included in the driver setup clock. The measured entry point never computes stage attribution. The separate `pp_broad_replay(out,n,mode,status)` writes a three-integer vector in fixed order (20-bit image, 28-bit image, Brent). A skipped stage returns diagnostic status −2. The builder captures the exact native libraries, generated Rust source and toolchain. [Build receipt](broad_sequence_build.json) · [Verification script](broad_sequence_check.py) · [Verification receipt](broad_sequence_check.json)

~~~sh
python3 -B broad_sequence_build.py
python3 -B broad_sequence_check.py
~~~

For independent numbers the [batch runner](broad_throughput.md) distributes disjoint shards to several single-worker processes and validates every output.
