# Fixed-pair pilot protocol

Generate 10 fresh balanced semiprimes each at 48, 56 and 60 bits. Use a
SplitMix64 seed 0x72c63b7d1984e2af, balanced odd prime candidates at
half the target width, exact product width, distinct primes, and no
duplicate products. Freeze products and labels before measuring. The
solver reads only the products. The separate diagnostic modulus
125159 uses the already disclosed marked curve and stays outside timing.

Use one thread, scalar generic Rust, no loop/SLP vectorization. Compare
three arms on every product across three interleaved passes. Both genus-two
arms use one marked curve from the same per-input SplitMix64 stream.
Allow two draws to handle globally singular or degenerate setup, and
fall back when neither setup is usable. Sample s,x,y and solve for t.
Check the corrected family and map into Mumford coordinates. A proper
nonunit gcd found during any phase returns immediately. A globally
degenerate arithmetic operation ends the attempt.

Both arms compute Q=[lcm(1,...,47)]P and [79]Q. The scalar arm compares
with signed [23]Q. The RM arm constructs the published correspondence
on the initial affine point and computes [23M]psi(P). Compare reduced
Mumford coordinates with both signs; inspect coefficient gcds because
each individual coordinate coincidence is itself a valid factor test.
Record the stage of first detection. Use YAFU scalar Edwards micro-ECM with
the existing FLINT fallback after a miss, also time that service directly
as the third arm. Record complete extraction and extraction plus both A4
factor checks and exact reconstruction. Use a separate label audit.
Report arithmetic means of per-input medians, hit counts, provenance and
three pass ratios. No sample tuning or Kummer speed estimate. The
selected RM operation uses generic Cantor and repeated scalar work.

Frozen product SHA-256 is 39f794e5648471d7a0fe4d29428c0653774ea101b9414a10184e6c24e1a95a86. On pass j use input index (7k+11j) mod 30 and arm
(index+j+slot) mod 3, ordered RM, scalar, Edwards. Warm all arms on the
separate product 1009 times 1013. The probe seed is N xor
0x818a4d6b7f2c0583 with range-rejected uniform residues.

The separate independent-input throughput check reuses the frozen
30 products and measures only RM and direct Edwards. Prewarm two
persistent worker processes on the off-panel product in both arms.
For three blocks rotate the four arm/worker-count cells and send each
worker its share of the panel in one message. Measure elapsed wall time
from dispatch through acknowledgement, including every A4 call. Use
the same batch size for one and two workers, with no core pinning.
