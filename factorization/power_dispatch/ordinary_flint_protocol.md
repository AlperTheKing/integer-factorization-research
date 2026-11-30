# Unconditional integers with matched full FLINT completion

Use all 32 scored integers in each of the existing K and L panels. Each panel includes eight uniform integers of each binary width 192, 196, 200 and 204. Preserve even numbers, primes, powers, and every earlier timing outcome. K and L timings from previous backends informed this comparison. The input distribution remains the one frozen before those experiments. Compare seven complete programs in the same rotations.

| Method | Entry points and completion |
|---|---|
| Direct FLINT | Stock complete FLINT in the pinned native driver. |
| Smooth28 FLINT | Stock FLINT smooth-factor search at 28 bits followed by full FLINT on its remaining component. |
| Direct PARI | The pinned native driver's full PARI factoring arm. |
| Direct TIFA | The same general TIFA 0.5.2 complete interface and fallback policy as the preceding TIFA comparison. |
| Power screen then FLINT | The pinned native driver's scalar Rust power screen and stock FLINT on the resulting base. |
| Residual search then PARI | The primary Rust dispatch. Its normal nonpower fallback or unresolved nonpower pieces use PARI. |
| Residual search then FLINT | Identical Rust screen, divisor return and split of the integer. Full FLINT handles every unresolved integer or split piece with the known multiplicity. The native option only loads the PARI runtime when the chosen mode requires it. |

Use the same one-worker cap, inputs, seed per panel/rotation, three rotations, and final A4 and exact product checks on all arms. Shuffle individual (input, method) pairs jointly. Use a freshly initialized native process warmed on the same integer 3 for each request. The external scoring clock covers the integer transfer and computation through receipt of the complete answer line. Record native clocks, setup, RSS and reported split for completed calls. Inputs taking longer than three seconds remain in every relevant denominator as right-censored. Technical failures invalidate comparisons for that arm on the affected subset. Run the entire fixed roster with 1,344 scored requests once the preceding TIFA audit and I/J analysis finish. Compare the residual probe status, returned divisor and number of pieces to the independent prior native observations on all finished residual calls.

Report the mean per-input median external and native times by panel and width. Propagate three-second censoring as lower and upper limits. For fully observed contrasts report 95% percentile intervals from 5,000 paired stratified bootstrap samples, with the original number of inputs resampled independently within each width. These descriptive intervals do not adjust for comparing several conventional methods. The primary front-end contrast uses residual→FLINT versus power screen→FLINT. Additional comparisons include residual→FLINT versus direct FLINT and the fastest direct conventional arm on each panel. [Uniform inputs](ordinary_protocol.md) · [FLINT leaf adapter and checks](flint_leaf_build.py) · [TIFA completion behavior](tifa_protocol.md)
