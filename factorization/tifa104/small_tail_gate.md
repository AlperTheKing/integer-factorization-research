# Finding early SIQS relations with the native score and omitted prime powers

On 40 generated balanced 80-bit products, a scalar scan using the native TIFA score recovered a factor in the same 38 windows as the exhaustive bounded two-large-prime study. Identifying candidates alone averaged **82.83 µs**. The combined TIFA 0.5.2 solver completed the same factorizations in **84.09 µs**. The two remaining windows had zero nullity even with every qualifying relation included. [Per-input factors](small_tail_gate-fresh-factors.tsv) · [Paired timings](small_tail_gate-timing-summary.tsv) · [Exhaustive reference](square_tail.md)

## Selection rule

For a physical coordinate $x$, write $z=(1+q_2)x$, $F=(Az+2B)z+C$ and $u=Az+B$. Then $u^2-AF=kN$. Let $S$ be the integer log score from the native sieve and $O$ the product of prime powers dividing $|F|$ for primes omitted from the score. These include the skipped small primes and the factor-base primes dividing $A$. The scan emits the coordinate when $|F|\le O\,2^{S+28}$. Here $2^{28}=16384^2$ is the largest product of two primes bounded by 16,384. If the outside part contains a square, even an exactly stripped residual can exceed that limit while its parity support still qualifies. The native score also rounds logs and credits a sieved prime at its first hit. Consequently this filter can miss relations. [Independent scalar score calculation](small_tail_gate.rs) · [Bounded parity classes](square_tail-caps.tsv)

On the eight archived 80-bit discovery cases, candidate counts cover all 450,000 positions. The last column counts proper verified factors recovered through the bounded graph. A cap of one or two credits at most that many powers of each omitted prime. [All 24 rules, by input](small_tail_gate-cases.tsv)

| Selection | Candidate positions | Bounded rows retained | Inputs split |
|---|---:|---:|---:|
| Native TIFA score threshold | 857 | 632 | 0/8 |
| Native threshold lowered by eight | 6,658 | 1,913 | 0/8 |
| Local 28-bit rule, native score alone | 3,746 | 1,409 | 0/8 |
| Local 28-bit rule, one omitted power | 16,843 | 3,365 | 3/8 |
| Local 28-bit rule, up to two omitted powers | 23,796 | 4,246 | 5/8 |
| Local 26-bit rule, all omitted powers | 25,934 | 4,680 | 7/8 |
| **Local 28-bit rule, all omitted powers** | **37,217** | **5,310** | **8/8** |
| Exactly stripped residual at most $2^{28}$ | 38,098 | 5,388 | 8/8 |
| Fully factored bounded-class oracle | 5,397 | 5,397 | 8/8 |

## Forty-case check and measured cost

The 28-bit all-powers rule was fixed after viewing the eight discovery cases and before evaluating this rule on the existing 40-case panel. Each fresh input contributes twelve half-intervals of 6,000 positions. Among the 2,880,000 positions the gate forwarded 253,197 (8.79%) and retained 34,697 of the 35,161 qualifying relations (98.68%). The fresh class limits every external prime to 16,384 and allows at most two outside primes of odd multiplicity. Independent FLINT factorizations supplied the parity labels. For a productive dependency the verifier multiplied the signed $AF$ over its coordinates, checked the exact integer square, and recovered a proper factor by gcd. The labels also verified both factors of each control call. The native observer and independent reconstruction agreed on all 40,694 low-threshold scores, all their coordinate sets, and all 480 per-half maximum scores. [Fresh inputs](square_tail-stage-inputs.tsv) · [Native score checks](small_tail_gate-score-check.tsv) · [Rank and factor verifier](small_tail_gate_fresh.py)

Counting through the gate’s own first factor, or through the full window on both unsuccessful cases, required 2,013,929 visits versus 2,001,397 under the exhaustive bounded oracle. Sixteen stopping positions moved later, by at most 2,229 positions each. Those prefixes incurred 4,190,420 odd-prime-power marks and emitted 171,924 candidate indices. The timed Rust stage pays for clearing the omitted-prime product array, applying those scalar marks, advancing the quadratic recurrence at every position, extracting its 2-adic valuation, checking the inequality and writing candidate indices. A separate implementation checks counts and position checksums on each timed call. [Timing kernel](small_tail_gate_scan.rs) · [Input-level work and stops](small_tail_gate-fresh-factors.tsv)

The timing gives the scan the native scores, projected odd-prime-power progressions, polynomial coefficients and exact stopping position in advance. Relation verification, matrix construction, factor extraction and the two fallback factorizations are excluded from its time. The eight paired rounds alternated arm order. The mean of per-input median times was 84.085 µs for complete TIFA and 82.825 µs for the scan. Their ratio was 1.015, with a paired 95% bootstrap interval of 0.984–1.050. This implementation spends 98.5% of the mean complete-solver time on candidate selection alone. The ratio measures this stage on one machine. [Raw timings](small_tail_gate-times.tsv) · [Timing summary](small_tail_gate-timing-summary.tsv)

## Reproduction

Run in this directory. Build the FLINT parity oracle and native capture as described in the existing cofactor and square-tail studies. For the fresh check, the archived native frames regenerate exactly the full residual stream. Supply the complete combined 0.5.2 balanced driver, the official narrow `siqs.tuning` file and the native capture executable. The local paired run used rustc 1.100.1 on arm64 with one worker and both LLVM vectorizers disabled in the timing kernel. [Builds and reference paths](square_tail.md) · [FLINT oracle](cofactor.md)

```sh
rustc --edition=2021 -O square_tail.rs -o /tmp/rough80
rustc --edition=2021 -O small_tail_gate.rs -o /tmp/gate80
rustc --edition=2021 -O -C no-vectorize-loops -C no-vectorize-slp \
  small_tail_gate_scan.rs -o /tmp/scan80
python3 -B small_tail_gate.py /tmp/gate80 /tmp/rough80 "$oracle" /tmp/discovery-gate.tsv

panel=/tmp/local-gate-panel
out=/tmp/local-gate-results
mkdir -p "$panel" "$out"
gzip -cd square_tail-stage-native.txt.gz > "$panel/native.txt"
cp square_tail-stage-inputs.tsv "$panel/inputs.tsv"
cp square_tail-stage-certificates.tsv "$panel/certificates.tsv"
/tmp/rough80 --all-narrow < "$panel/native.txt" > "$panel/rough.txt"
for action in prepare verify-scores measure
do
  python3 -B small_tail_gate_fresh.py "$action" "$panel" "$out" /tmp/gate80 \
    "$oracle" /tmp/scan80 "$base" "$grid" --capture "$capture" || exit
done
```
