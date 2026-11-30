# Oriented composition of two partial SIQS relations

The single-thread TIFA 0.5.2 candidate changes how a matching pair of partial relations represents its numerator. The stock SIQS source obtains each integer \(u_i=a_ix_i+b_i\) and its reduced norm \(g_i\), with \(u_i^2-D=a_i g_i\) and \(D=kN\). Its large-cofactor table matches the same residual integer \(r\) on both rows, skips identical absolute input numerators, divides the combined right side by \(r^2\), and multiplies \(u_1u_2\) by the GMP representative of \(r^{-1}\bmod N\). The filter admits residuals up to 15,000,000, including composite residuals. [Pinned archive and overlays](oriented_build.json)

Given \(u_1\equiv s u_2\bmod r\) for \(s\in\{1,-1\}\), set

\[
W=(u_1u_2-sD)/r,\qquad V=(u_1-su_2)/r.
\]

Both quotients are integers because \(u_1^2\equiv u_2^2\equiv D\bmod r\). Multiplication gives

\[
r^2(W^2-DV^2)=(u_1^2-D)(u_2^2-D).
\]

For \(\gcd(u_1,r)=1\), the same root congruence proves \(\gcd(D,r)=1\), hence \(\gcd(N,r)=1\). Therefore \(W\equiv u_1u_2 r^{-1}\bmod N\), including its sign. Every selected dependency obtains the same product of residues and the same gcd as upstream. A unit root modulo a prime has precisely the two possible orientations, with the signs coinciding modulo two. A composite residual can also have mixed signs on its prime-power factors. The candidate tests both orientations and falls back to the original inversion on mixed signs or on potential nonunits. If inversion then fails, it skips the relation as upstream does. [Scalar implementation](oriented.rs)

## Duplicate keys

Stock tests the two original input numerators for equal absolute values before attempting a merge. On a serial retry the deduplicator also hashes the absolute accepted numerator as an unreduced integer. For an oriented row the candidate saves \(sr\) in a four-byte slot. Before the first such retry it reconstructs \(Z=rW+sD\) and replaces the stored numerator with the exact old integer \(Z\cdot\operatorname{invmod}(r,N)\). It then releases the slot array and uses the stock merge for subsequent rows. With multiple configured workers the stock merge is used from the beginning, including when duplicate filtering is enabled immediately. [Raw-key restoration and differential assertions](oriented.h)

## Checks

The synthetic fixture exhausts every pair of roots for each \(2\le r\le100\), seven input moduli and four multipliers, including signed numerators and nonunit residuals. Of its 5,588 cases, 2,841 took an oriented branch. The remaining 2,747 preserved the untouched output on fallback. A separate diagnostic executable checked the integer norm identity, modular equivalence, and restoration to the exact GMP integer on every one of 1,367 live merges on four uniform-panel requests. One self-pair was skipped. Stock, release and diagnostic builds each reproduced the four independent factor labels and A4 results with zero PARI completions. These four requests exercised the restoration arithmetic through the differential check. Their normal solver paths did not require the retry. [Fixture](oriented_fixture.c) · [Verified counts](oriented_check.json)

The release executable uses the stock driver interface and emits the same columns. The separate checked executable appends the eight branch counters in the build receipt. The complete smoothness stage comprised 5.75% of pooled K/L wall time and final extraction 1.06%. The change affects portions of those stages. No end-to-end performance conclusion follows from branch coverage. [Measured stage budgets](internal_budget.tsv)
