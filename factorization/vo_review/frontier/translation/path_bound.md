# What a translated copy can preserve under any sibling ordering

Fix a native polynomial family with leading parameter A, common discriminant D = kN and W positions per polynomial. Give each ordinary tier-sieve mark its prime label and count both copies if the native code paints coincident roots twice. Take an edge between two distinct archived polynomials. Its weight is the largest number of labels and positions in common after freely translating or reflecting and translating the first row, clipping both to the finite W-position window. The maximum is symmetric because each allowed transformation has an inverse of the same kind. The exact edge weights come from modular root intersections. [All pair counts and direct checks](oracle/README.md)

For a path visiting all the polynomials in a family once, the first row must be constructed, and the sum of the edge weights bounds the marks recoverable from the immediately preceding row. Every selected edge could attain its count if identifying, moving and correcting the individual marks cost nothing. A feasible path therefore bounds the optimal count from below. The program constructs a degree-two acyclic path, improves it by reversing segments, and also checks the original order. Reordering can change when factorization terminates. This analysis evaluates the full archived set in every order. [Path construction](paths.py)

## An independently checkable upper bound

Adjoin one auxiliary vertex, giving its edges weight zero. Any Hamilton path extends to a cycle through that vertex. Assign integer potentials h(v) to the real vertices and zero to the auxiliary vertex, and add h(u)+h(v) to each edge weight. Every such cycle gains exactly twice the sum of the potentials. Removing the auxiliary vertex leaves a spanning tree and removes two auxiliary edges with distinct real endpoints. Hence for every choice of potentials the original path weight is at most the sum of

* the maximum spanning tree weight on real vertices with the modified weights,
* the two greatest real vertex potentials,
* minus twice the sum of all real potentials.

The code chooses potentials using degree violations, keeps the tightest bound found, and stores them with the explicit feasible path. The certificate only needs the one final spanning tree calculation for each family. A one-vertex family would transfer zero marks. [Per-family path and potential certificates](paths.tsv)

## A divisibility obstruction

Write x for a source coordinate relative to the sieve midpoint. An overlapping affine copy in the target has coordinate εx+δ, with ε equal to +1 or −1. On the published even windows, |δ| ≤ W. Let B and B′ be the source and target coefficients, and put H = 2Aδ + B′ − εB. The square arguments in the two polynomials then obey

$$2A(εx+δ)+B′=ε(2Ax+B)+H.$$

For an odd painted prime p coprime to AD, both arguments must be signed square roots of D modulo p. If H is zero modulo p, both root classes align. Otherwise a single root class can align only if H² ≡ 4D modulo p. These two cases are disjoint. At a ramified p dividing D, both native copies are at the same root and both require p dividing H. This argument follows the usual root representation of SIQS; the same underlying roots govern the incremental updates studied by Alford and Pomerance. [Alford and Pomerance](https://math.dartmouth.edu/~carlp/implementing.pdf)

Distinct archived siblings have B′ different from ±B modulo 2A, checked for every pair, so H is nonzero as an integer for either orientation. Also H² − 4D is nonzero because the discriminant has distinct large prime divisors of odd valuation. Set U = 2AW + |B′ − εB|. The product of the distinct fully aligned painted primes divides H and is at most F = floor(U/gcd(2A,B′ − εB)). The painted primes are coprime to 2A, so removing this gcd is valid. The product of distinct singly aligned primes divides H² − 4D and is at most G = floor((U²+4|D|)/gcd(2A,(B′−εB)²−4D)). A necessary condition for choosing many such primes is therefore that the product of the smallest possible primes fits these same budgets.

Concretely, let r(L) be the largest j for which the product of the j smallest eligible primes fits L, and let C(j) sum ceil(W/p) over those j primes. The number of shared in-window marks is at most C(r(FG))+C(r(F)). The first term credits one branch for every compatible prime and the second credits a second branch for every fully aligned prime. This bound uses only coefficients and the factor base. It can be loose because alignment constraints and window edges further restrict the marks. Every exact pair maximum in both orientations is checked against it. [Integer-bound verifier](divisor_bound.py) · [Checks by input](divisor_bounds.tsv)
