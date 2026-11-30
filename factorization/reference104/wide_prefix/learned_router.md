# Ordering ECM levels with an input-only Rust policy

The supplemental service receives an original GMP modulus and a worker cap. It accepts the three widths frozen in `level_protocol.md`. Before reading any request, the trained service loads a six-row table with headers `bits`, `workers` and `levels`. Supply the table path with `LEARNED_ROUTER_POLICY` or put it at `/private/tmp/qs-wide-learned/policy.tsv`. The `levels` field contains comma-separated, zero-based native IDs, or `-` for immediate fallback. Each of the three widths and each worker cap must occur once. Every listed ID must be eligible at that width and appear at most once in the list. Malformed and missing policies cause the service to reject requests. `learned_router_ready()` exposes the load result before processing an input. A running instance retains its original schedule if the file changes.

| Width | Eligible IDs in the natural arm | Sieve after exhausting the schedule |
|---|---|---|
| 144 | 0 through 4 | Signed quarter-moment TIFA |
| 168 | 0 through 6 | Signed quarter-moment TIFA |
| 192 | 0 through 8 | Rust quarter-moment scorer with mainline msiqs |

The natural arm always tries all eligible levels in ascending order. The trained arm tries the frozen subsequence in its listed order. Both use the same release `level_schedule` API and the same signed sieve. This pair of arms runs the isolated ECM levels directly. General TIFA's trial division and p−1 stages belong to a separate arm in the primary experiment. A level hit sends its split to the verifier, a miss sends the original modulus to the selected sieve, and a backend error fails the request. The caller’s worker cap applies to each successive stage. The shared driver checks the product, rejects equal or trivial factors and runs A4 v2 on both factors before releasing a result.

```sh
python3 learned_router_build.py
LEARNED_ROUTER_POLICY=/absolute/frozen-policy.tsv \
PAIRPROOF_REFERENCES=/private/tmp/qs-wide-learned/trained \
  /private/tmp/qs-widersign-runner/runner retained1 < inputs.hex
```

Select `/private/tmp/qs-wide-learned/natural` for the natural control and `retained2` for two workers. `LEARNED_ROUTER_LEVELS`, `WIDE_HYBRID_TIFA` and `WIDE_HYBRID_MAIN` can override the default paths embedded in the Rust mount. `A4PAIR_LIB` belongs to the common outer runner. The router accepts no training labels and uses no request sequence data. Both builds use a generic target CPU, scalar Rust and no additional Rust threads.

`python3 learned_router_check.py` exercises the release mounts with temporary fixture policies and interposes the level API, fallback and both A4 calls. It uses the prior synthetic QA moduli. The check process never reads the training or confirmation panels. See the sibling `learned_router-check.json` for case results and binary hashes.

The harness verified 35 cases. On the 168-bit split witness the natural and reversed schedules found a factor at both worker caps. Their global curve IDs are recorded with the two real 144-bit fallback checks per arm. Ten absent or malformed policy variants all caused an immediate rejection in trained mode. A separate 192-bit call exercised the genuine Rust-scored mainline fallback.
