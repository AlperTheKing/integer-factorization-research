# Finite ECM followed by a choice of quadratic sieve

One resident, single-worker service exposes two independent choices. Both apply to the cofactor currently being split. The same choices remain active during recursive completion. All four settings use the same binary and preserve the common A4 v2 final factor checks and exact reconstruction.

| Setting | Operation |
|---|---|
| `EARLY_FACTOR_MODE=stock` | Run the original TIFA finite search. |
| `EARLY_FACTOR_MODE=ecm` | In the native 65–256-bit window use the original base-2 p−1 step, followed on a miss by the scalar GMP-ECM curve schedule at the original bounds and curve counts. |
| `EARLY_TERMINAL=paired` | Use the original TIFA terminal selector with its paired sieve above the existing cutoff. |
| `EARLY_TERMINAL=q9` | Use full msiqs at the terminal decision. At residual widths 198–206 bits inclusive, switch to its previously tested q9 variant. |

The default is `stock` with `paired`. The external terminal handler accepts a proper partition only after checking the factors, multiplicities and exact product. It releases returned GMP integers with the producing library's deallocator. On an unsupported residual, a missing split or a rejected partition, the handler restores the factor arrays and invokes the ordinary paired fallback on that same residual. The caller can choose each policy before seeing any arithmetic results. The earlier isolated timing ratios do not determine performance of their combination because the early search changes which residues reach the terminal sieve. [Native prepass](native.md) · [Previously tested sieve selector](../siqs_selection/mainline.h) · [Factorial timing protocol](cross_protocol.md)

The build verifies hashes of both earlier implementations and their shared libraries. Its release and diagnostic drivers use the same provider paths. A separate diagnostic executable substitutes a provider that returns the input intact and uses GMP allocation and deallocation to exercise the fallback. The untimed checks use earlier labeled ordinary integers and a prior synthetic product inside the q9 width gate. The new holdout is reserved for timing. [Construction](cross_build.py) · [Dispatch](cross.h) · [Verification](cross_check.py)

All 21 complete checks returned the reference prime-power vector. There were 77 final A4 calls and zero PARI fallbacks. Diagnostic events included eight p−1 hits, two ECM hits and seven exhausted early searches. Both msiqs terminal variants executed. The forced singleton result fell back to the paired sieve and reconstructed the original input. [Build and dependency hashes](cross_build.json) · [Verification receipt](cross_check.json)
