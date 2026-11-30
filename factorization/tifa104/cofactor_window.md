# Physical score windows on a fixed SIQS trajectory

The diagnostic selected all eight 80-bit and all eight 120-bit semiprimes in the [joint input panel](joint_holdout-inputs.tsv). Each input first ran to a verified complete factorization to count every physical half-fill. A second complete run captured the first $\lceil h/4\rceil$ halves of that input, where $h$ is its first-run count. The two passes agreed on every half's direction, valid length, threshold and polynomial coefficients throughout. Both runs used the joint package's balanced policy, with the official grid at 80 bits and built-in parameters at 120 bits. All 32 factorizations matched the certified labels with zero fallbacks. [Per-input counts](cofactor_window-counts.tsv)

| Input bits | All half-fills | Captured | Valid bytes checked | At native threshold | Threshold − 4 | Threshold − 8 |
|---|---:|---:|---:|---:|---:|---:|
| 80 | 287 | 75 | 450,000 | 857 | 2,340 | 6,658 |
| 120 | 1,560 | 392 | 11,760,000 | 4,630 | 11,246 | 27,407 |

The hook runs immediately after an actual fill and before a native scan. A resumed scan of a partially consumed half produces no new record. For every valid byte, a second scalar sieve sums the original prime weights in a 32-bit accumulator. It uses the active roots, both occurrences when roots coincide, and the same skipped factor-base indices. For position $i$ let $S_i$ be this sum, $T$ the native threshold, and $b_i$ the physical unsigned byte. The diagnostic verified $b_i=(T-S_i)\bmod 256$ at all 12,210,000 positions. For each offset $d\in\{0,4,8\}$ it also checked that bit 7 of $(b_i-d)\bmod256$ equals the strict decision $S_i>T-d$. Equality to the threshold is rejected. The observed maxima were 50 at native threshold 30 on the smaller inputs and 73 at threshold 45 on the larger ones.

The three streams select raw sieve survivors before the subsequent native filters. They measure what the original search polynomials offered in an early window. A live solver using a new threshold can change its subsequent trajectory and runtime. No timings were collected here.

## Reproduction

From this directory, run the following command with an unused output directory. The script verifies the package sources and the official grid. The candidate map records the zero-based index within the half, signed sieve coordinate, physical byte, exact sum, three selection bits, and signed $u,Q,a$. The relation $u^2-aQ=kN$ and $\gcd(u,N)=1$ are checked exactly for every emitted candidate. [Capture driver](cofactor_window.py) · [Wide score reconstruction](cofactor_window.c)

```sh
python3 -B cofactor_window.py /private/tmp/asal-hasse104-tifa-build1 \
  /private/tmp/tifa104-expanded-lib /private/tmp/tifa104-extend-v1 \
  /private/tmp/tifa104-tune-study/trained/grid/siqs.tuning \
  /opt/homebrew/opt/gmp /private/tmp/asal-flint-dev/prefix /opt/homebrew/opt/mpfr \
  /private/tmp/tifa104-cofactor-extra
```

The output files `stock.txt`, `low4.txt` and `low8.txt` each contain one context per input and one `B` record per captured half, including empty halves. The first number after `B` is the 1-based physical half number and the second is the following row count. A row carries signed hexadecimal $u,Q,a$. The files `counts.tsv`, `halves.tsv` and `candidates.tsv.gz` retain the index and byte-level evidence. Compare the uncompressed contents with the published hashes. [Output hashes](cofactor_window-hashes.tsv)
