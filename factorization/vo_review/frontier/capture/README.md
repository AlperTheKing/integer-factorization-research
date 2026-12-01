# Observing each sieve position before candidate selection

The eight 130-bit inputs in the [labelled panel](../../measure/gate_inputs.tsv) have 4,494 stock polynomials in total. For each input with $T$ polynomials, the sampled zero-based ordinals are $\lfloor j T/4\rfloor+d$ for $0\le j<4$ and $d\in\{0,1\}$. Each polynomial covers 10,240 consecutive offsets. The rule uses only the published stock work count. The adjacent pairs sample four regions of the original stream, with correlated positions and related polynomials within each input.

| Stream | Polynomials | Positions | High bit set | Passed 255 cap | Passed residual-log screen | Stored full | Stored single-large-prime |
|---|---:|---:|---:|---:|---:|---:|---:|
| Eight sampled inputs | 64 | 655,360 | 699 | 699 | 370 | 50 | 153 |
| Entire original streams, inputs 0 and 1 | 1,204 | 12,328,960 | 13,174 | 13,174 | 6,392 | 572 | 2,844 |

The capture recompiles a hash-checked copy of the original C source in a temporary directory. It reads sieve bytes after the original explicit fill and before the scanner. Observation bits are added in a separate buffer when the original engine takes the corresponding steps. The complete stock and observed calls returned identical divisors and all ten stock work counters matched the [previous complete runs](../../measure/gate_work.tsv). FLINT separately proved all 16 factor labels prime. The capture repeats a small prime sieve and a modular quadratic-residue check to reconstruct every odd factor-base prime. For every captured polynomial it checks $b^2-2ac=kn$ and that $Q(x)=2ax^2+2bx+c$ stays in the signed 128-bit range on the entire interval. The observed parameters have two-large-prime mode off and $L_1=L_2=20p_{\max}<p_{\max}^2$.

[Polynomials and score bytes](polys.tsv.gz) have one TSV row per polynomial, with four hex strings in ascending position order. `raw` is the actual byte after all additions. `para` and `tile` are the engine's parabola and tile contributions at that same position. `status` bit zero marks original capped selection, bit one marks passing the residual-log screen, and bit five marks reaching the final individual factor-base evaluation after stop checks. Bits two, three and four mark actual stored full, single-large-prime and two-large-prime relations, respectively. Position $i$ maps to $x=i-M$. The independent high-bit scan matched the source's selected positions on every captured polynomial. [Factor-base table](bases.tsv) includes the engine's sentinel row at index zero and the dyadic row at index one. [Complete stored relation coordinates](stored.tsv.gz) records every admitted relation of all eight full stock streams. Values of one in the `lp1` and `lp2` columns represent absent outside factors.

The capture writes a compact sampled corpus and optionally a consecutive group of complete streams to a separate output directory. The two-input corpus and the disjoint six-input confirmation are reproducible with the following invocations from this directory, using the original supplied source and a 64-bit shared FLINT library. The source, header, input label panel and historical work panel are pinned by SHA-256. [Capture driver](capture.py) · [Observer](probe.inc)

```sh
python3 capture.py --source "$VO_SOURCE" --flint "$FLINT_LIB" --output /tmp/vo-grid-sample --full-count 2 --full-output /tmp/vo-grid-full
python3 capture.py --source "$VO_SOURCE" --flint "$FLINT_LIB" --output /tmp/vo-grid-sample --full-first 2 --full-count 6 --full-output /tmp/vo-grid-confirmation
```

On the recorded host the sampled gzip SHA-256 is `da73f3f1964f71cc9ffb46f1d91f78a1aa38ba1085666712f8cf445b500f1526`. The full two-input and six-input gzip hashes are `a89f2b777fe56eb2b4f771d632485bd4f4e21810b8a7737b8b877a6b07b50889` and `2ae1b2a6609005c9730191eafd4f73151662a773c5d47441b834a2fe49c1ef9d`, respectively. Compression library differences can change archive bytes while preserving the TSV contents.
