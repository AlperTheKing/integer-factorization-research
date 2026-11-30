# Reordering native ECM levels

Each ECM level uses TIFA 0.5.2’s original precomputed Montgomery plan and its original `mont_ecm_nth_curve` implementation. Each curve keeps its original global sequence index when the level moves to a new position. The provider checks the input width and the order once, tries the levels in the supplied order and stops at the first level that produces a proper divisor. A successful call returns that divisor and its exact cofactor. [Scheduler](level_native.h) · [Build and source pins](level_native-build.json)

| Level | B1 | Global curve IDs | Curves in block |
|---:|---:|---|---:|
| 0 | 50 | 0–1 | 2 |
| 1 | 100 | 2–3 | 2 |
| 2 | 200 | 4–6 | 3 |
| 3 | 400 | 7–10 | 4 |
| 4 | 800 | 11–17 | 7 |
| 5 | 1,600 | 18–25 | 8 |
| 6 | 3,200 | 26–35 | 10 |
| 7 | 6,400 | 36–50 | 15 |
| 8 | 12,800 | 51–67 | 17 |

B2 is 50 times B1 at each level. The allowed pool ends at level 4, 6 or 8 for the study’s 144-, 168- or 192-bit moduli, respectively, following the native general budget. The positive odd input guard supports 132 through 192 bits and computes the pool from the original width-sensitive level iterator. Trial division, p−1 and primality checking are outside the ECM schedule. All curve evaluations make use of GMP operands. The optional output stage is one plus the smallest global curve ID that succeeded in the winning level.

With one worker, curves are tested sequentially in each selected level. With a budget of two workers, the caller creates one helper for the request and both claim curves in ascending ID order. A success stops further claims at or above that ID. Work that already started may finish, and the coordinator waits for both sides before advancing to the next level. If concurrent evaluations yield more than one divisor, the smallest successful curve ID wins. The result and stage are deterministic across worker budgets. Both workers exit the search before returning. [Implementation](level_native.h)

The GMP ABI exports `level_factor(n,p,q,workers,level,stage)`, `level_schedule(n,p,q,workers,levels,count,stage)`, `level_count(n)` and `level_info(level,b1,first,count)`. Factor calls return 1 for a split, 0 for an exhausted sequence and −1 for invalid inputs or internal failure. A null level list is valid for zero requested levels. Duplicate or out-of-budget levels are rejected. The C structure and GMP packing use the same native ABI as the existing resident runner. [Build command](level_native_build.py)

Nine synthetic fixtures at 144, 168 and 192 bits were independently factored curve by curve using a separate unmodified TIFA Montgomery oracle. Its 366 individual curve evaluations predicted all 216 calls to the compiled provider, including empty queues, isolated levels, reversed orders and mixed orders at both worker caps. All 64 successful calls returned the expected smallest curve ID and the exact PARI-proven, A4-accepted factors. All 36 deliberately malformed calls returned the error status. [Independent oracle](level_native_oracle.c) · [Validation](level_native_check.py) · [Per-input evidence](level_native-check.json)
