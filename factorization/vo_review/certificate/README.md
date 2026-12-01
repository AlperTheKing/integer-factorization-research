# A sufficient certificate for rejecting an oversized cofactor

Across 6,147 positions of three synthetic quadratic polynomials, the integer certificate rejected 5,643 positions. Independent complete division found **zero eligible cofactors among the rejects**. The diagnostic also reproduced 18 cases where the fixed three-bit log margin discarded an eligible cofactor. This finite experiment checks a replacement sufficient condition. It gives no estimate of the false-rejection rate of any production SIQS corpus. [Rust verifier](check.rs) · [Counts by family](counts.tsv)

## Required information and proof

Let $Q>0$ be the residual after the small-prime stage. Supposing all allowed remaining factor-base primes are either scored or explicitly accounted for as unstripped exceptions, let $C$ be the result of fully stripping all of them. A cofactor $C>L$ cannot pass the size policy. The following three inputs justify a rejection.

1. The integer score $S$ is a certified **upper bound** for the sum of the weights of the distinct scored primes dividing $Q$. Every scored prime has positive integer weight. Surplus credits are harmless. An unknown or possibly wrapped byte, and in this implementation the saturation sentinel 255, defers to further testing. A wrapped byte can look small, so this precondition requires independent saturation tracking or a proof that the accumulation fits.
2. A Boolean exception marker is clear. Its construction must flag every $p^2\mid Q$ for a scored prime $p$ and every unstripped, unscored factor-base prime dividing $Q$, including primes in $A$. Extra markers only defer decisions. The diagnostic marks lifts of polynomial roots modulo $p^2$ and the unstripped $A$-prime roots. Small-prime stripping leaves divisibility by all these other primes unchanged.
3. An unsaturated integer bound $B(S)$ is available for the radical. For weights $w=\operatorname{round}(\log_2 p)$, take $U(w)=\lfloor\sqrt{2^{2w+1}-1}\rfloor\ge p$. Start the score-indexed table at 1. For each scored prime once, in descending score order, replace the entry at $s\ge w$ by the larger of its old value and $U(w)B(s-w)$. This bounds every subset product with total weight at most $s$. All entries clip at a chosen cap, and reading a capped bound defers. Exact prime values could tighten the same recurrence.

With these conditions met, every removed scored prime occurs once and the product removed from $Q$ is at most $B(S)$. Consequently $C\ge\lceil Q/B(S)\rceil$. The verifier certifies rejection exactly when $B(S)<\lceil Q/L\rceil$, equivalently $Q>L B(S)$. This comparison uses integer division and excludes rounding errors in a logarithm. An input that the certificate cannot reject needs the ordinary downstream tests. The test does not certify primality, smoothness, or existence of a usable relation.

## Finite experiment

Use $Q_0(x)=2Ax^2+2Bx+C_0$ with $(A,B,C_0)$ equal to $(43,1,17^6)$, $(37,11,5079763)$ and $(67,13,-12864731)$. Evaluate every integer $-1024\le x\le1024$, take the absolute value, and fully strip the primes through 13. The scoring set contains the primes from 17 through 97 for which the polynomial has a root, excluding $A$. Ground truth fully removes the scored primes and the remaining $A$-prime and checks the cofactor against $L=10000$. The product cap is 4,096. For every position the verifier compares the sieved score and exception marks against direct divisibility and checks a second, deliberately inflated score. Unknown/saturated scores always defer.

At $x=0$ in the first family, $Q=17^6=24,137,569$ has just one distinct scored prime of weight 4. The upstream integer log approximation gives 24. Thus $24-4=20$ exceeds $\operatorname{round}(\log_2 10000)+3=16$ and the fixed-margin rule rejects, even though the fully stripped cofactor is 1. The repeated-prime marker defers this case. The implementation counted 202 exception deferrals and 44 capped bounds across the three finite families. A quadratic sieve would incur costs for the additional marks, table and downstream work. This experiment did not modify a factoring implementation or time that overhead.

```sh
rustc --edition 2024 -D warnings -C overflow-checks=yes -O check.rs -o /tmp/vo-score-certificate
/tmp/vo-score-certificate | diff - counts.tsv
```

## Recorded guard witnesses

The same criterion has also been tested in the original engine on 16 labelled 130- and 160-bit products. The reference adapter recomputes divisibility and scores for proposed rejects and checks the ordered, canonicalized relations against a bypassed-filter control. [In-engine timing and relation comparison](in_engine/README.md)

Two standalone Rust tests also check the exact post-strip integers in [the counterexample records](../filter/cases.json). In VO128, the score deficit was 24 against a guard threshold of 23. The factor $23^2$ sets the exception and full stripping leaves $3019\le7712$. In VO208, the deficit was 27 against a threshold of 20. The factor $941^2$ sets the exception and full stripping leaves $83417\le157580$. The tests verify the listed valuations, the guard comparison, and the certificate's actual deferral before any score-table access. The [recorded engine replay](../filter/replay.txt) documents what the original guard did. The replacement runs here as a standalone diagnostic.

```sh
rustc --edition 2024 --test -D warnings -C overflow-checks=yes check.rs -o /tmp/vo-score-tests
/tmp/vo-score-tests
```
