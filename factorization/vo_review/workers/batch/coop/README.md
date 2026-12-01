# How to use two workers for an 18-product queue

Two independent native VO208 processes finished the warm queue in a median 3.062 s. One native VO208 process using two workers on each integer took 3.174 s. The independent queue finished first in two of the three rotations. When launch and each process's single warm-up are included, the respective medians are 3.522 s and 3.320 s. [All six measured blocks](blocks.tsv) · [Paired times and per-rotation winners](paired.tsv)

| Schedule | Warm queue median, s | Observed range, s | Products/s | Median scored CPU, s | Max sum of child peak RSS, MiB |
|---|---:|---:|---:|---:|---:|
| Two processes, one worker per integer | 3.062 | 3.016–3.248 | 5.879 | 6.018 | 48.83 |
| One process, two workers per integer | 3.174 | 3.172–3.175 | 5.672 | 6.156 | 32.11 |

Each rotation used the same 18 products in the same order for both schedules. The paired cooperative/independent queue time ratios were 1.052, 1.037 and 0.977. These three measurements describe one native compiler build and this fixed queue of balanced 198-, 200- and 206-bit inputs. The sum of child peak RSS can include shared pages more than once. All 108 scored calls and nine warm-ups returned both labelled factors and passed 234 A4 checks, with zero diagnostics. [Protocol](protocol.md) · [Raw receipts](receipts.jsonl.gz) · [Provider and code hashes](pins.json)

The resident driver performs the product check and both A4 tests before emitting each result. The parent's queue timer stops as it reads the final result. The parent also verifies that result against the known labels immediately after the stop. Run `python3 -B compare.py audit` here to recheck all archived outputs and recompute both tables. With the pinned providers and resident driver available, `python3 -B compare.py verify` checks the mounted files and `python3 -B compare.py run` repeats the six timing blocks. [Single-request latency](../../one_input/README.md) · [Larger scheduling comparison](../README.md)
