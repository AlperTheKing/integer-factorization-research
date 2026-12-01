# A fixed TIFA time allowance followed by VO208

In a separate live test of this deadline, starting a TIFA child for each input and reaping it before any fallback took **4.286 ms** per complete call. Direct TIFA took **2.327 ms** and direct default VO **2.893 ms** in that same interleaved test. The hybrid returned all 180 pairs correctly. Launch averaged 1.125 ms per attempt, already larger than the savings available in the model below. This implementation lost to the better fixed method by a factor of **1.84** in elapsed time. [Live measurements, cancellation protocol and raw calls](live.md)

A deadline of **632,541 ns** minimized the modeled time on the earlier 60 inputs. We froze that value, generated 60 more 130-bit products from two other seeds and collected **1,260** new calls on the same single-worker implementations. Every call returned the correct pair with two passing A4 checks. The table reports the mean across all three repeats of every input.

| Policy or implementation | Mean complete time per input |
|---|---:|
| TIFA general, measured | 2.289 ms |
| Full VO default, measured | 2.871 ms |
| Full VO scalar, measured | 2.975 ms |
| Serial msiqs, measured | 3.472 ms |
| FLINT, measured | 7.424 ms |
| TIFA until the deadline, then full VO, projected by replay | 2.098 ms |

TIFA finished inside the allowance on **77 of 180** observed calls. For each of the other 103 the replay charged the entire allowance and a complete VO call from the same input and repetition. The predicted speedup against the best measured fixed implementation was **1.0911×**. The paired 95% descriptive bootstrap interval was 1.0505–1.1382. The two confirmation groups separately gave 1.1257× and 1.0610×. This interval reflects sample variability within the chosen widths. [Frozen protocol](protocol.md) · [Raw component times](calls.tsv.gz) · [Per-width results](results.json)

The modeled saving was **191 µs per submitted input**, or **334 µs per abandoned call** if all extra overhead falls on timeouts. Monitoring, cancellation and starting the fallback must fit within that budget to retain an average gain on this mix. All 60 calls with an 18- or 28-bit smaller prime completed within the allowance. None of the 90 calls with a 48-, 58- or 65-bit smaller prime did. The latter paid for both the abandoned attempt and the successful VO call. The cost model assumes both contexts are already available.

## What makes a longer deadline pay?

Let $T$ and $V$ denote the full TIFA and VO times on the same draw. In the replay, a deadline $d$ costs $C(d)=E[\min(T,d) + V\,\mathbf{1}_{T>d}]$. Extending it from $a$ to $b$ changes the mean cost by

$$
C(b)-C(a)=\int_a^b \Pr(T>u)\,du-E[V\,\mathbf{1}_{a<T\le b}].
$$

The integral is the extra time spent on attempts still running. The second term is the VO work avoided by additional completions. This identity follows by subtracting the two capped costs for each draw and averaging. It requires no independence of $T$ and $V$. In a finite table the integral increases linearly between observed TIFA finishes, while the saved VO total changes only at a finish. Testing zero and all observed finish times therefore gives an exact training optimum.

On the confirmation panel, moving from zero allowance (direct VO) to the frozen allowance spent **0.4663 ms** on TIFA and avoided **1.2391 ms** of VO per submitted input on average. Comparing that difference to the stronger direct TIFA baseline gives the smaller 0.1911 ms budget above. Time-limited strategies have a long history in randomized algorithms. Luby, Sinclair and Zuckerman analyze repeated runs of one Las Vegas algorithm with fresh randomness. The present calculation switches once between two measured implementations on the same integer. [Luby, Sinclair and Zuckerman (1993)](https://people.eecs.berkeley.edu/~sinclair/vegas.pdf)

## Reproduce

Generate the confirmation inputs with `python3 -B fixtures_confirm.py` using the FLINT environment specified in the parent study. Run the [existing driver](../bench.py) with the original library arguments plus `--inputs inputs.tsv --protocol protocol.md --out .` from this directory. Recompute the frozen deadline from the earlier raw data and verify all recorded confirmation outputs with `python3 -B replay.py`. [Input labels](inputs.tsv) · [Library hashes](build.json)
