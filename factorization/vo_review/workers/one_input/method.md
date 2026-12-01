# Computing alternating SIQS families for one input

The measured service has a C numerical kernel and a Rust coordinator. Each worker generates the same initial multiplier, factor base, deterministic proposals for the leading coefficient, and duplicate checks. Both initialize the first accepted family's sieve threshold. Each then prepares roots and sieves the polynomial families assigned to it. The caller takes the even family indices and the helper takes the odd indices. The coordinator first checks that the input is one of the 24 fixed products. It stores their values without their prime factors. The separate driver checks the returned factors. [VO source fingerprint and build](build.py) · [Rust coordinator](channel.rs) · [Driver and factor labels](../../family_order/transfer/README.md)

The helper sends the caller a whole family of accepted rows. Each row carries the original square argument, signed norm's factor exponents and exterior label. A zero-capacity rendezvous channel preserves family order and limits the amount of speculative work. The caller sends all rows through the original deterministic relation collector in the original order, checking its stopping rule after each row. The helper never runs the matrix solver. Thread creation, duplicate proposal generation, speculative sieving, copying, merging and thread join occur before the measured call returns. The two numerical contexts belong to one resident process. They retain their allocated memory across requests. The warm-up pays first-time initialization and is recorded separately. The scalar build disables automatic loop and SLP vectorization in both compilation steps. An independent observer retains the upstream serial row-collection code in place. [Observer and reduction hooks](hooks.inc) · [Fixture entry and timing-free counters](entry.inc) · [Independent ordered-stream check](../equivalence/README.md)

Alford and Pomerance already distributed disjoint SIQS coefficient families across machines. The experiment here measures an ordered, caller-assisted version on two workers and checks the first productive row exactly. [Alford and Pomerance, §5](https://math.dartmouth.edu/~carlp/implementing.pdf#page=9)

## Bound on extra polynomial visits

Let a complete family have P siblings, and let the serial factor appear in its final family at sibling r, numbered from 1. The caller can have accepted at most one helper family in advance of processing it. The helper can finish at most one further family before it must wait for the caller to take that packet. If the serial split is in an even family, the caller owns it and the helper can do at most P extra polynomial visits. If the serial split is in an odd family, the helper may also have completed its final P−r unused siblings. Hence the extra work in polynomial visits is at most 2P−r in that case. The bound concerns visits, whose individual costs differ. Shared setup and row merging also have costs.

For the chosen degree P=128. The 18 scored serial runs visited 361,185 polynomials. The two workers visited 363,889 together in the diagnostic run, an extra 2,704 (0.749%). Each of the 24 observed schedules, including warm-ups, attained its parity-specific upper bound. A different OS schedule can change the speculation observed after the useful prefix. All 24 pairs of serial and cooperative streams still terminated on the identical first productive row. [Per-role work counts](work.tsv) · [Check from the independent endpoints](check_work.py) · [Checksums and split positions](../equivalence/summary.tsv)

To rebuild, supply the pinned VO source tree and GMP prefix used by the original transfer experiment. Produce diagnostic traces outside the source tree. The timing driver, A4 library and reference-provider build instructions are linked in the transfer study.

```sh
python3 -B build.py "$VO_SOURCE" "$FAMILY_WORKERS_BUILD" "$GMP_PREFIX" > build.json
python3 -B diagnose.py "$FAMILY_WORKERS_BUILD" "$FAMILY_BUILDS/qs-early-square-runner/runner" "$TRACE_DIRECTORY"
python3 -B ../equivalence/verify.py "$TRACE_DIRECTORY"
python3 -B check_work.py
```
