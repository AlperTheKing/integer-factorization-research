# Polynomial families on 18 fresh balanced semiprimes

The q9 selector `alpha8` gave the lowest one-worker mean time, **443.21 ms**, versus **446.86 ms** for the previous q9 implementation. Their paired time ratio was 1.0082 (95% interval 1.0020–1.0140). At two workers `fit8` had the lowest observed mean, **242.89 ms** versus **244.26 ms** for q9, with an interval including equality. The factor count q in the polynomial coefficient mattered more. Reducing q from nine to seven increased mean time to 556.47 and 306.68 ms. All 18 input medians favored q9 over q7 at both caps. [Frozen methods](protocol.md) · [Width-specific results and nested costs](results_summary.tsv)

| Method | One worker, ms | Two workers, ms | Process CPU one/two, ms | Maximum block RSS one/two, MiB |
|---|---:|---:|---:|---:|
| q6 | 705.37 | 407.30 | 704.80 / 724.49 | 18.59 / 16.22 |
| q7 | 556.47 | 306.68 | 555.91 / 567.53 | 18.80 / 16.48 |
| q8 | 481.24 | 262.31 | 480.86 / 490.66 | 18.48 / 16.83 |
| q9, previous deferred | 446.86 | 244.26 | 446.51 / 458.03 | 18.56 / 19.05 |
| q10 | 446.20 | 250.48 | 445.83 / 461.13 | 18.83 / 19.64 |
| q9, closest of eight (`fit8`) | 448.85 | 242.89 | 448.50 / 460.79 | 18.56 / 19.08 |
| q9, log norm and prime penalty (`alpha8`) | 443.21 | 243.51 | 442.85 / 455.58 | 18.52 / 19.03 |
| q9, shifted target (`tilt8`) | 445.23 | 246.70 | 444.86 / 453.09 | 18.58 / 19.05 |
| Ordinary msiqs | 460.94 | 255.11 | 460.57 / 467.36 | 15.27 / 13.80 |
| Balanced TIFA | 502.55 | 271.61 | 502.14 / 506.74 | 52.52 / 50.84 |

The eight-proposal score using the actual polynomial scale and the primes dividing A improved the scalar mean by 1.27% in ratio terms compared with choosing the proposal closest to the target. At two workers that comparison was inconclusive. Moving the final-prime target to the stationary real log norm gave no further speedup over `alpha8`. The q10 scalar mean was close to q9; its two-worker mean was 6.22 ms slower. [All prespecified comparisons](results_ratios.tsv)

| Reference divided by candidate time | One worker, paired 95% interval | Two workers, paired 95% interval |
|---|---:|---:|
| q9 / q6 | 0.6335 (0.6286–0.6391) | 0.5997 (0.5942–0.6057) |
| q9 / q7 | 0.8030 (0.7971–0.8089) | 0.7965 (0.7899–0.8033) |
| q9 / q8 | 0.9285 (0.9245–0.9327) | 0.9312 (0.9259–0.9370) |
| q9 / q10 | 1.0015 (0.9968–1.0063) | 0.9752 (0.9665–0.9846) |
| q9 / fit8 | 0.9956 (0.9900–1.0010) | 1.0056 (0.9960–1.0165) |
| fit8 / alpha8 | 1.0127 (1.0064–1.0186) | 0.9975 (0.9884–1.0064) |
| q9 / alpha8 | 1.0082 (1.0020–1.0140) | 1.0031 (0.9939–1.0116) |
| alpha8 / tilt8 | 0.9955 (0.9881–1.0035) | 0.9871 (0.9795–0.9949) |
| q9 / tilt8 | 1.0036 (0.9988–1.0089) | 0.9901 (0.9806–1.0000) |
| stock / q9 | 1.0315 (1.0291–1.0338) | 1.0444 (1.0379–1.0506) |
| stock / alpha8 | 1.0400 (1.0338–1.0458) | 1.0477 (1.0374–1.0569) |
| stock / fit8 | 1.0269 (1.0200–1.0338) | 1.0503 (1.0432–1.0578) |
| tifa / alpha8 | 1.1339 (1.1180–1.1494) | 1.1154 (1.0974–1.1333) |
| tifa / fit8 | 1.1196 (1.1063–1.1333) | 1.1182 (1.1041–1.1336) |

Compared with ordinary msiqs, the scalar `alpha8` ratio was 1.0400; most of that advantage already appeared in the previous q9 implementation's 1.0315 ratio. At two workers the best observed `fit8` mean gave a 1.0503 ratio against ordinary msiqs, and the earlier q9 gave 1.0444. Two-worker scaling for `alpha8` was 1.8201 (1.8097–1.8315), with 2.87% more process CPU time per input. For `fit8` it was 1.8479 (1.8398–1.8562), with 2.74% more CPU. These are fixed-arm results. Each width has six inputs; the nine principal family contrasts and other exploratory intervals are unadjusted for multiplicity. [Worker scaling](results_scaling.tsv)

All 1,080 measured and 180 warm-up calls returned the independently PARI-proved pair. Each input passed exact product and distinctness checks and both genuine A4 v2 prime-first decisions at 2⁻¹²⁸, yielding 2,160 status-2 verdicts on measured inputs. The generator excluded 51 prior products and their 102 known prime factors and used 48 new prime factors. The previous q9 control was the identical earlier binary. Disjoint native QA separately verified the q6–q10 geometry; direct selector QA followed 6,480 eligible proposals across 810 families. [Factor labels](panel_inputs.tsv) · [Complete coverage](results_coverage.tsv) · [Actual selector checks](choose_check.json) · [Native geometry](native-check.tsv)

Peak RSS and CPU are process measurements on this machine. Raw output records include the paired A4 decisions and nested backend/A4 timings. Recompute the stratified bootstrap with `python3 analysis.py` and verify raw lines, pairs and every reported point ratio with `python3 results_check.py`. To rerun, regenerate the certified panel with `python3 panel.py`, build the pinned family and selection releases, and invoke `python3 bench.py --freeze` followed by `python3 bench.py --run`, passing the policy evidence listed in the pins to `--evidence` both times and using a new scratch directory. [Raw 180 blocks](bench_raw.jsonl.gz) · [Measurement pins](bench_pins.json) · [Formal calls](bench_calls.tsv.gz)
