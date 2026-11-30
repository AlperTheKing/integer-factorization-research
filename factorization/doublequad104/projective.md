# What congruences can decide for rational slopes

The integer-translate experiment restricts both members to have slope denominator one. Here each member can instead be any primitive integer combination of the two basis polynomials. We require the determinant of the two coefficient columns to have absolute value one. This allows arbitrarily large numerators and denominators. On all 24 public semiprimes, some candidates for a factor-producing pair satisfy every finite congruence obstruction. Their existence over the integers requires a separate condition. [Integer-translate experiment](gap.md)

## An exact integral test

Let $N=pq$ for distinct odd primes. Before Gauss reduction the two basis polynomials are $x-m$ and $x^2+N-m^2$. The discriminant of their linear combination with coefficients $(u,v)$ is

$$
D(u,v)=(u+2mv)^2-4Nv^2 .
$$

The shear $(u,v)\mapsto(u+2mv,v)$ and all transformations in the basis reduction are unimodular. Thus the associated integral discriminant form is equivalent to $x^2-4Ny^2$. A change of orientation can be absorbed by changing the sign of a column, which gives the same projective slope. [Basis construction](pencil.md)

For a pair of columns $v,w$ forming a unimodular basis, write $A=D(v)$, $C=D(w)$ and $B=D(v+w)-A-C$. Then $B^2-4AC=16N$. An equal-field pair requires $AC=Y^2>0$. The two integers $(B-2Y)/4$ and $(B+2Y)/4$ have product $N$. If the signs at the two prime factors differ, these integers must be $p,q$ or $-p,-q$, in either order. Hence

$$
B=\pm2(p+q),\qquad AC=(p-q)^2 .
$$

Conversely take any signed divisor $A$ of $(p-q)^2$, put $C=(p-q)^2/A$, and choose either sign of $B$. Reject positive square $A$, which also makes $C$ a square. Negative $A,C$ and positive nonsquare $A,C$ give irreducible quadratics when the columns are recovered. A degree drop would give a nonnegative square discriminant.

**There is a matching pair for this target exactly when $Q(x,y)=Ax^2+Bxy+Cy^2$ represents $+1$ over the integers.** A unimodular transform of $x^2-4Ny^2$ represents 1. In the other direction, a vector representing 1 is primitive. Complete it to an integral basis of determinant one. In that basis $Q=[1,B',C']$ and its discriminant makes $B'$ even. A shear by $-B'/2$ gives $[1,0,-4N]$. Inverting these basis changes recovers the two columns. Their discriminants satisfy the equal-field condition, and the gcds with $(B\pm2Y)/4$ split the input. Changing the sign of $B$ preserves representation of 1. The count below fixes $B>0$ and keeps $A,C$ ordered. The target enumeration uses the supplied factor labels.

## The local test

First require $\gcd(A,B,C)=1$. Over each ring of $r$-adic integers, it suffices to decide whether $Q$ represents 1. A representing vector is primitive and extends to a determinant-one basis. Its cross coefficient can be eliminated by a shear, including at 2 where that coefficient is even. The discriminant then fixes the last coefficient to $-4N$.

* At $r=p,q$, the coefficient $A$ is a unit since $\gcd(pq,p-q)=1$. Modulo $r$ the form is $A$ times a square of a linear form. It represents 1 exactly if $A$ is a nonzero quadratic residue. When this holds, $A$ is a square unit over the $r$-adic integers, giving a representation with $y=0$.
* At an odd prime $r$ outside $pq$, $Q$ modulo $r$ is a nondegenerate binary quadratic form. The split form represents each nonzero value by a product, and the nonsplit form does so by the finite-field norm. At a vector representing 1 at least one derivative is nonzero, giving a lift over the $r$-adic integers.
* At 2, $B$ is divisible by 4 and $AC$ is even. Primitivity forces exactly one of $A,C$ to be odd. Call it $e$ and interchange the coordinates if needed. Completing the square over the 2-adic integers gives $ex^2-(4N/e)y^2$. To represent 1, $x$ must be odd, forcing $e\equiv1\pmod4$. Conversely choose $y=0$ or 1 so that $1/e+(4N/e^2)y^2\equiv1\pmod8$. Every such unit is a 2-adic square, supplying $x$.

The discriminant is positive, so there is also a real representation of 1. The surviving candidates therefore represent 1 modulo every positive integer, by prime-power lifting and the Chinese remainder theorem. Producing an integral vector requires solving the global representation problem.

## Counts on the public panels

As a positive control, take $N=87=3\cdot29$. The two columns $(19,1),(20,1)$ have determinant $-1$. Substitution in the principal form gives $[13,64,52]$. The vector $(-1,1)$ represents 1 since $13-64+52=1$. The product of the column discriminants is $13\cdot52=26^2$, and $(64\pm52)/4$ gives 29 and 3. The control exercises the full integral test and the two gcds.

| Necessary condition | Ordered candidates remaining across 24 moduli |
|---|---:|
| Signed $A$, with positive squares excluded | 32,744 |
| Primitive form | 12,364 |
| Also a quadratic residue at $p$ | 6,516 |
| Also a quadratic residue at $q$ | 5,180 |
| Also passes at 2 | 3,122 |

The 24 values of $(p-q)^2$ have 17,172 positive divisors in total, counted separately for each input. The final set has 1,416 positive $A$ and 1,706 negative $A$. Every modulus has at least one surviving target. Additional congruence checks cannot distinguish these targets from the principal form. A subsequent ray-class calculation established integral representability for 2,456 targets. A continued-fraction calculation gives a lower bound on the size of the corresponding coefficients. [Enumeration](projective.py) · [Per-modulus counts](projective-counts.tsv) · [Integral witnesses](global_oracle.md) · [Coefficient heights](convergent.md)

Run the positive control and regenerate the per-modulus counts from the project root.

~~~sh
python3 -B factorization/doublequad104/projective.py --example
python3 -B factorization/doublequad104/projective.py factorization/rust104/replication_inputs.tsv |
  diff factorization/doublequad104/projective-counts.tsv -
~~~
