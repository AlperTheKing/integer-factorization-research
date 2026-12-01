# Independent VO208 confirmation at 198, 200 and 206 bits

On previously unseen products, native VO208 averaged **343.31 ms** against unmodified serial msiqs at **381.28 ms**. VO finished sooner on 16 of 18 inputs, giving a paired ratio of 1.111× (95% interval 1.045–1.182). With two total threads VO averaged **184.24 ms**, against **218.15 ms** for the Rust root cache. The ratio was 1.184× (1.113–1.260), with VO ahead on 17 inputs. The unmodified msiqs setting with two sieve workers plus a coordinator averaged **200.01 ms**; cooperative VO finished sooner on 15 inputs, at a ratio of 1.086× (1.021–1.155). [Paired ratios](ratios.tsv) · [Full per-input rankings](input_ranks.tsv)

| Resident implementation | One worker, ms | Two workers, ms | Peak RSS one / two, MiB |
|---|---:|---:|---:|
| VO208, default compiler optimization | 343.31 | 184.24 | 24.45 / 31.80 |
| VO208, scalar | 368.43 | 197.37 | 24.42 / 31.78 |
| Upstream msiqs, serial | 381.28 | | 15.20 / |
| Rust root cache | 398.05 | 218.15 | 20.44 / 23.48 |
| Matched caller-assisted msiqs | | 239.12 | / 13.73 |
| Balanced TIFA | 514.41 | 279.36 | 52.41 / 50.75 |
| Rust Yamaquasi SIQS | 1,533.41 | 855.01 | 45.31 / 48.27 |

For complete calls in fresh processes, VO took 357.41 ms on one worker against 396.04 ms for upstream msiqs. On two workers, cooperative VO took 196.03 ms against 229.28 ms for the Rust root cache. On the common resident grid with a two-thread limit, matched msiqs led at a 16 MiB RSS ceiling, the Rust root cache led at 24 MiB, and VO led from the tested 32 MiB ceiling upwards. These discrete ceilings apply to the observed maximum RSS of each configuration across blocks. The main experiment verified 1,206 full calls and 2,412 A4 decisions. Host load was available in 229 of 234 resident blocks and 193 of 270 fresh-process blocks. [Timing, CPU and memory](summary.tsv) · [Configurations within each memory budget](memory_frontier.tsv) · [Raw receipts](receipts.jsonl.gz) · [Endpoint audit](audit.json)

The most consequential reversal occurred on one 206-bit product. In the resident single-worker comparison msiqs took 468.39 ms on that input, and VO took 593.17 ms. In the matched two-worker comparison the Rust root cache took 264.99 ms and VO took 313.73 ms. In the main grid, perfect input-by-input selection among the complete implementations could improve on the best fixed method by only **1.0206×** on one worker and **1.0149×** on two with equal weights. That 206-bit input accounts for all of the two-worker difference and nearly all of the single-worker difference. Choosing a method from the bit length alone gives the same best fixed choice in each of the three widths. [Exact portfolio ceilings and witnesses](selection/README.md)

A separate paired run included the official YAFU standalone SIQS with its stock ARM NEON path. Native VO averaged **341.83 ms** against **657.96 ms** for YAFU on one thread, a ratio of 1.925× (1.806–2.050). With YAFU's two-sieve-worker setting and extra coordinator, VO averaged **184.20 ms** against **379.62 ms** (2.061×, 1.938–2.190). VO finished sooner on all 18 inputs at both settings. The 216 scored requests and 72 warm-ups all returned the labelled pair. [Matched YAFU timings, build and thread checks](yafu/README.md)

## Why the 206-bit exception deserves a different experiment

On seed 703621535, index 1, VO visited **40,441** polynomials using signed multiplier 71. The unmodified serial msiqs observer reported **20,820** polynomials using multiplier 2. This was the largest VO polynomial count among the six scored 206-bit products. The engines also used different degrees, bases, sieve intervals and stopping policies. The paired timing establishes the loss on this input; the counters identify a difference to investigate without attributing the entire loss to the multiplier. Across the 18 scored products, 14 upstream choices satisfied the VO congruence $kN\equiv1\pmod 8$. Only one upstream choice was even. The panel supplies one observation of that case. [All per-input diagnostics](work_profile.tsv) · [Upstream verbose receipts](upstream_counters.txt.gz) · [Fixed-panel counter replay](work_profile.py)

There is a concrete arithmetic obstacle to substituting 2 in VO's current family. Its parity convention chooses one odd CRT contribution to B and makes the others even, so B is odd. The constant term uses the exact quotient $(B^2-kN)/(2A)$. For odd N and k=2 the numerator is odd, so 2A cannot divide it.

The following identity handles that obstruction. For odd A and a square root b of 2N modulo A, its lifts b and b+A modulo 2A have opposite parities. On either lift B put X=2Ax+B. The two classes together cover all X congruent to b modulo A exactly once. For odd B, $Q=(X^2-2N)/A$ is integral and odd. For even B, $X^2-2N$ is 2 modulo 4, so $Q=(X^2-2N)/(2A)$ is again integral and odd. Thus exactly half the arguments carry one factor of 2 and the other half carry zero. This gives a mean contribution of $\tfrac12\log 2$ to the unnormalized norm's factor score, in agreement with upstream's multiplier-2 expression. The identities passed exact checks on all 72,648 arguments of a finite grid with 4,036 modular roots. Timing a complete implementation with both parity classes remains open. [Finite-grid check](parity.py) · [Counts](parity.json) · [Upstream scoring expression](https://github.com/danaj/msiqs/blob/9aae19efead320e4848464997c29c5fea3baaef4/siqs.c#L2215-L2224)

The independent observer validated **690,934** signed relations per mode on all 24 inputs. Each cooperative stream ended on the same mathematically first productive row as the serial stream. The 18 scored serial calls visited 382,207 polynomials. Their cooperative observers visited 3,103 extra in total (0.812%); the count includes the helper's speculative work. [Endpoint certificates and digests](endpoints.tsv) · [Observer verifier](equivalence.py)

An exact storage calculation for pairing exterior labels identified a possible memory saving with a known label schedule. Across the 18 scored streams the median first-record payload dropped from 2.097 MiB for arbitrary online continuations to 0.094 MiB with advance knowledge of last uses. A preliminary counting pass and packed label-frequency entries brought the modeled peak to 0.212 MiB. Replaying the stream has a cost, and the matrix, square reconstruction and numerical contexts require separate storage. This calculation measures one component. [Proof, charged storage and per-input certificates](anchors/README.md)

The preceding experiment selected eight coefficient primes using a different set of products. For this confirmation the published serial and cooperative programs, exterior bound, compiler settings and A4 checker were frozen. The only change to either VO provider was its table of 24 admitted moduli. The benchmark sends each provider the modulus alone. The seeds derive from the previously published revision. FLINT proved all 48 factor labels. The new labels are disjoint from 39,184 explicit earlier labels and share no factor with 27,579 archived moduli. [Prospective protocol](protocol.md) · [Input derivation and audit](fixtures/README.md) · [Previous result](../README.md)

The primary comparison covers 18 scored integers on one Apple M5 Max. Two independent primes of half the target bit length form each integer. Each method runs once per product in each of three rotations. In the resident experiment the process first receives a separate warm-up, then three scored products. The individual clock includes factor discovery, exact product verification, and two A4 v2 prime-expected checks at the 2⁻¹²⁸ target. The median of each product's three complete times contributes equally to the mean. The auxiliary process-start study measures until the whole process exits after its first request, with the system file cache available. Its outer timer polls for child exit at approximately 5 ms intervals. The child-reported CPU interval covers the request itself. Peak resident memory covers the whole child process. The operating system chose the cores. [Schedule and raw receipts](measure.py) · [Checks and statistics](analyze.py)

Worker counts describe the execution model at each endpoint. The strict two-worker VO build uses its caller plus one helper. The Rust root cache, matched batch-matrix msiqs and Yamaquasi use previously reviewed bounded adapters. The unmodified parallel msiqs and YAFU APIs each start two sieve workers plus a coordinator at their nominal two-worker setting. Their elapsed times and whole-process memory are reported separately from the strict two-thread ranking. The native VO builds allow ordinary compiler optimization. Its scalar builds disable automatic loop and SLP vectorization. The competing implementations use their published build choices. [Native msiqs source and worker accounting](references/README.md) · [Yamaquasi worker checks](../../../reference104/early_square/yama.md)

## Reproducing the experiment

Restore the prerequisite [one-worker](../../family_order/transfer/README.md) and [cooperative](../one_input/method.md) build templates and their pinned common driver. The new compiler script verifies both Rust adapter texts, the saved scalar and default-optimization C object digests for the direct path, the generated cooperative C text, the header, the GMP library and the new manifest. The original and instrumented observers are built separately. All VO and direct upstream reference adapters in this study admit just the published 24 products.

```sh
python3 -B fixtures/generate.py > /tmp/vo-confirm-inputs.tsv
cmp fixtures/inputs.tsv /tmp/vo-confirm-inputs.tsv
python3 -B fixtures/audit.py "$RESEARCH_CHECKOUT"
python3 -B build.py "$VO_SOURCE" /private/tmp/vo-independent-holdout
python3 -B references/build.py --check-inputs
python3 -B measure.py check
python3 -B analyze.py
python3 -B equivalence.py "$TRACE_DIRECTORY"
python3 -B work_profile.py
python3 -B parity.py
```

The measurement driver resumes from the archived receipts and verifies their associated pins. To collect a new run use a separate writable copy without a prior receipt archive, restore the matching binaries, then run `measure.py warm` and `measure.py cold`. Pass `--capture` to `work_profile.py` to run the upstream diagnostic afresh. The independent upstream build has its own [reproduction notes](references/README.md). The raw record stores every request, response, process status and elapsed interval.
