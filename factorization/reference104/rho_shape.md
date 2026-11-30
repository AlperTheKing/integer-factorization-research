# Bounded Brent walks before a complete general-input solver

Training selected a zero-step prefix at all three input widths. Every fixed positive budget increased average completion time on both independent panels. An 8,191-transition walk split every product containing a 20-bit prime in the two panels. Its complete times on that family were 140.5 versus 142.4 µs on B and 151.1 versus 148.3 µs on C. On the equally weighted mixture the same prefix took 14.6% and 14.0% longer than direct retained TIFA. [Training choices](rho_shape-training.tsv) · [Complete results by width and hidden shape](rho_shape-summary.tsv)

| Method | B, µs | C, µs | Early splits on B / C |
|---|---:|---:|---:|
| Direct retained TIFA | 542.14 | 552.89 | — |
| 511 transitions | 549.70 | 560.89 | 2 / 2 |
| 2,047 transitions | 565.26 | 574.05 | 19 / 13 |
| 8,191 transitions | 621.34 | 630.46 | 34 / 30 |
| Trained Brent rule (bypass) | 541.82 | 551.91 | — |
| Earlier width-only routing rule | 548.10 | 552.28 | 8 / 14 |
| Independently trained ECM budget | 567.89 | 576.79 | — |

Each value is the mean of 96 per-input medians, measured on one Apple M5 Max software thread. Each arm ran seven times on each confirmation input. The 95% paired bootstrap intervals for direct time divided by trained Brent-rule time were [0.9986, 1.0025] on B and [0.9991, 1.0049] on C. The earlier width-only routing rule uses one Edwards curve before the retained solver at 128 bits. The independent ECM budget uses budgets fitted to the same training panel. All 12,864 timed outputs across the three panels matched both certified factors. No call required the external recovery solver. [Training observations](rho_shape-train-cases.tsv.gz) · [Panel B observations](rho_shape-confirm_b-cases.tsv.gz) · [Panel C observations](rho_shape-confirm_c-cases.tsv.gz) · [ECM experiment](shape_budget_study.py)

## Method

The scalar Rust prefix iterates $y\leftarrow y^2+1\pmod N$ from 2. Successive anchors are the states at indices $0,1,3,7,\ldots$. For each anchor it groups at most 64 successive differences, tests their product with one gcd and recovers individual differences on saturation. Every transition counts against the selected budget. If a proper divisor is found, exact division gives the other factor. A miss calls the retained TIFA 0.5.2 general-input service. The regular complete-service driver checks both returned primes and their product. The method receives only the integer. [Brent's cycle-finding algorithm](https://maths-people.anu.edu.au/brent/pub/pub051.html) · [Rust prefix](rho_shape.rs) · [Complete-service integration](rho_shape_build.py)

Let $B=2^{64}$. The arithmetic stores $xB^2\bmod N$ in two limbs and cancels one low limb at a time using $-N^{-1}\bmod B$. Each cancellation of a product digit $d$ has the form $(t+xd+mN)/B$, where $0\le d,m<B$. For $x<N$ and $t<2N$ the result is strictly less than $2N$. If $N<2^{127}$ the intermediate quotient fits in two limbs at each step and needs only the final normalization. For full-width $N$, each step records the carry above bit 127 and subtracts $N$ if needed. The previous quotient then remains below $N$. Scaling by a power of two preserves gcds with odd $N$. Per-call storage includes 64 two-limb differences (1,024 bytes) and constant-size arithmetic state. The prefix uses no input-independent lookup tables. Python integers independently checked 35,370 multiplication/addition/gcd triples and 2,212 bounded walks, including near $2^{128}$ and saturation on small moduli. [Independent arithmetic and walk checks](rho_shape_check.py)

## Panels

Each panel contains eight certified products at every combination of total width (96, 112 or 128 bits) and smaller-prime width (20, 26, 32 or half the total width). Training uses only seed 669701 from the previous shape experiment. At each total width the minimum mean training time over the equally weighted shape groups selects one of bypass, 511, 2,047 or 8,191 transitions. The confirmation includes the independently selected ECM-budget rule and the earlier width-only policy in the same comparison. Each execution starts with an excluded warmup value and applies the original common tuning grid at 96 bits and built-in parameters at greater widths. The factoring clock includes dispatch, prefix calls on failures, the complete solver finish and the shared FLINT primality and product checks. [Training inputs and prior policy](hybrid_shape-inputs.tsv) · [Original protocol](rho_shape-protocol.json)

The primary confirmation uses panels B (seed 670913) and C (seed 671379). One integration smoke call used the first 96-bit, 20-bit-factor input from the originally planned panel A before fitting the budget. The entire panel A was removed and replaced with panel C before examining any training or confirmation timings used for policy selection. The two retained panels were evaluated after fitting and freezing the policy. [Amendment](rho_shape-confirmation.json) · [Panel B](shape_budget-inputs.tsv) · [Panel C](rho_shape-c-inputs.tsv)

## Reproduction

Build the native retained and independently fitted ECM services with the linked build programs. The commands below use the same scalar Rust flags and check the frozen files at each stage. Supply a new output directory for the build and for the study. `GRID` is the trained `siqs.tuning` file, `PARI_DYLIB` is the PARI shared library and `ECM_CFG` is the independently fitted budget configuration. [Retained service builder](hybrid_shape_build.py) · [ECM service builder](shape_budget_build.py) · [Freeze](rho_shape-freeze.json) · [Sealed choices and confirmation inputs](rho_shape-seal.json)

```sh
python3 -B rho_shape_build.py "$RETAINED_BUILD" "$FLINT_PREFIX" "$GMP_PREFIX" "$MPFR_PREFIX" "$RHO_BUILD"
python3 -B rho_shape_check.py "$RHO_BUILD/check.dylib"
for stage in freeze train fit seal confirm summary
do
    python3 -B rho_shape_study.py "$stage" "$RHO_BUILD" "$GRID" "$PARI_DYLIB" "$STUDY_DIR" \
        --ecm-build "$ECM_BUILD" --ecm-cfg "$ECM_CFG" || exit 1
done
```
