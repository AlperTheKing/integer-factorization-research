# How much does choosing the solver buy at 130 bits?

On the 60 fixed products, TIFA averaged **2.421 ms** over the 60 input medians. It was the fastest single full implementation across this equal-weight mix. Perfect knowledge of the fastest full implementation for each input lowers the mean to **1.806 ms**, a **1.3402×** speedup. Perfect knowledge of just the smaller factor's width gives **1.936 ms** or **1.2500×** if the same solver must serve all inputs in that width. Both comparisons grant the selector free information.

Reweighting these same products can favor a selector. Even its most favorable input distribution caps the speedup at **1.6692×** against the best single implementation for that distribution. Retaining equal weights within each factor-width stratum tightens the maximum to **1.3743×**. The portfolio here consists of full VO default and scalar, msiqs, general-policy TIFA and FLINT. Every archived call reconstructs both factors and checks both with A4. [Raw timing matrix](calls.tsv.gz) · [Exact rational certificates](selection.json)

| Allowed choices of workload | Information given to the perfect selector | Greatest ratio over this workload family |
|---|---|---:|
| Equal frequencies for all 60 inputs | Individual input's winning solver | 1.3402× |
| Arbitrary frequencies of six widths, uniform within each | Individual input's winning solver | 1.3743× |
| Arbitrary frequencies of six widths, uniform within each | Winning solver on average in that width | 1.3731× |
| Arbitrary frequencies of the 60 inputs | Individual input's winning solver | 1.6692× |

## Checking the upper and lower bounds

Let $t_{ij}$ be the median of three full call times for input $i$ and solver $j$, in integer nanoseconds. Write $b_i=\min_j t_{ij}$. Under relative frequencies $p_i$, the best fixed solver beats the others on the weighted sum. The perfect selector takes $\sum_i p_i b_i$. Their speed ratio is

$$
R(p)=\frac{\min_j\sum_i p_i t_{ij}}{\sum_i p_i b_i}.
$$

Set $y_i=p_i b_i/\sum_k p_k b_k$ and $A_{ij}=t_{ij}/b_i$. Now $R(p)=\min_j\sum_i y_i A_{ij}$ and every probability vector $y$ corresponds to a workload. For any probability weights $z$ on the solvers,

$$
R(p)\le \sum_i y_i\sum_j A_{ij} z_j\le \max_i\sum_j A_{ij}z_j.
$$

Weights of 1.385748% on full default VO and 98.614252% on TIFA, using their exact fractions in the certificate, bound every row by **1890973473908/1132889759849**. Conversely, the workload placing 1047333/2494979 of the calls on input `a/18/1` and the rest on `b/58/1` attains that fraction. The two inequalities certify optimality with rational arithmetic. The solver lottery supplies an upper-bound certificate and requires no runtime implementation. Aggregating the rows of each width gives the two width-constrained calculations. The normalizing denominators use either the sum of per-input minima or the minimum of the solver totals within the width.

This is an application of the standard finite matrix-game formulation of linear programming to measured algorithm selection. The program checks both inequalities on the complete matrix after solving. [Rice, *The Algorithm Selection Problem*](https://docs.lib.purdue.edu/cstech/99/) · [Boyd and Vandenberghe, *Convex Optimization*, §5.2.5](https://stanford.edu/~boyd/cvxbook/bv_cvxbook.pdf#page=244) · [Calculation and verifier](selection.py)

## Sensitivity to the three measured repetitions

If the cost of every input/solver pair can vary independently anywhere between its three observed extrema, replace each matrix numerator by its cell maximum and each row denominator by the lowest observed time across all solvers. These substitutions can only increase the upper bound. An exact solver mixture on this envelope gives a conservative **2.1577×** ceiling throughout those brackets. Future inputs or measurements can lie outside them. The table uses retained single-worker contexts on one host. It cannot bound gains from sharing arithmetic across methods, changing the sieves or introducing new algorithms.

The same calculation on **60 additional products** gives **1.3305×** under equal weighting and **2.2913×** under arbitrary weights on those new inputs. The different maximum illustrates why the first panel's 1.6692× bound is specific to its timing matrix. Under equal weighting the two panels gave similar values. [Confirmation certificates](deadline/selection.json)

Run `python3 -B selection.py` in this directory for the original panel or add `--calls deadline/calls.tsv.gz` for the confirmation panel. The separate deadline experiment selected its threshold before generating the latter products. [Prospective deadline comparison](deadline/README.md) · [Single-process memory measurements](resource/README.md)
