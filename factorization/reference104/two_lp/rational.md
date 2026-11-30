# Factoring a two-large-prime residual using its known roughness

Suppose trial division in the quadratic sieve has left an odd residual n=pq with P<p≤q. Then q/p=n/p²<n/P². If small coprime positive integers u,v have u/v close to q/p, put k=uv. The integer x=up+vq is close to √(4kn) because

    (up+vq)²−4kn=(up−vq)².

More precisely, the distance from √(4kn) to x is (up−vq)²/(up+vq+√(4kn)). For odd k, both u and v are odd. The congruence (up−1)(vq−1)≡0 modulo 4 gives x≡1+kn modulo 4. For even k, coprimality of u and v makes x odd. When the resulting difference equals y², gcd(x−y,n) can yield a proper factor. The implementation checks exact divisibility at the interface. Every miss continues into the existing tiny ECM and recursive fallback. This is a bounded use of the rational approximations in Lehman's factorization method. Hart also studies fast difference-of-squares searches over multiples. [Lehman's original paper](https://doi.org/10.1090/S0025-5718-1974-0340163-2) · [Hart's paper](https://doi.org/10.1017/S1446788712000146)

The portable Rust prepass considers products uv≤32, 1≤v≤u, with ratio at most min(32,⌊n/P²⌋+2). The ratio bound, guard n<2⁴⁵ and limit of four compatible x per k set the workload. A compile-time table merges k values arising from different pairs. A 64-bit square residue mask removes impossible differences before an integer square root. The square root uses binary64 for its starting estimate and corrects with integer products. The target 4kn is below 2⁵². Both this target and the first four candidate squares fit in 64 bits. For example n=1009·3023 admits x=6050 for k=3, with x²−12n=16 and gcd(6046,n)=3023. [Source and integer tests](rational.rs) · [Integration and build](rational_build.py)

## Reporting thresholds

The same experiment decouples the threshold for inspecting a candidate from the largest residual that its final arithmetic classifier will accept. The tightest policy uses L for the first and second filters and a final two-prime product bound of LP. The coarse-only policy widens the second filter to LP. The clipped policy uses min(2P²,LP) for both filters. The ordinary one-LP and two-LP variants keep their respective original reporting settings. Each policy can miss usable relations at a reporting filter. The subsequent checks of reconstructed congruences, returned product and the two A4 verdicts remain in the complete path. [Predeclared policies](protocol.md) · [Upstream collector and native controls](native.md)
