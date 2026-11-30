# Dyadic coefficients and duplicate square relations

Let the odd discriminant parameter be $D=kN\equiv1\pmod8$. Write $A=2^e M$ with $e\ge1$ and $M$ an odd squarefree product of $s$ distinct primes at which $D$ is a nonzero square. Given $B^2\equiv D\pmod{4A}$, set $C=(B^2-D)/(4A)$ and

$$U=2Ax+B,\qquad F(x)=Ax^2+Bx+C,\qquad U^2-D=4AF(x).$$

A square dependency must include the sign and parity of $AF(x)$ in each row. The factor $4$ is a square. A prime dividing $M$ occurs once in $A$ even when it does not divide $F(x)$. With $e$ odd, the factor $2$ in $A$ also contributes odd parity. For fixed $D$, rows with the same $|U|$ give the same signed integer $U^2-D$.

## Which polynomials are distinct

The numerator uses a residue $B$ modulo $2A$. Adding $2A$ to $B$ translates $x$ by one. Reflection sends $(B,x)$ to $(-B,-x)$. The condition $B^2\equiv D\pmod{4A}$ is unchanged under both operations. For an integer $v$ with $v^2\equiv D\pmod{2^{e+2}}$, the four roots modulo $2^{e+2}$ are $v,-v,v+2^{e+1},-v+2^{e+1}$. This follows because $v$ is odd and, for every other odd solution $b$, precisely one of $b-v$ and $b+v$ is divisible by four. Their product is divisible by $2^{e+2}$, forcing the multiple of four to be divisible by $2^{e+1}$. Both choices differing by $2^{e+1}$ do preserve the square. Thus there are two classes modulo $2^{e+1}$. Fix the class $v\equiv1\pmod4$ to account for reflection, and retain every odd-prime sign choice. CRT gives exactly $2^s$ numerator progressions up to reflection. A fixed pure power of two has one. On a finite interval, replacing $B$ by a translate or its negative requires translating or reflecting the interval as well.

The fixed dyadic representative starts at $v_1=1\pmod4$. If $v_e$ is chosen in $[0,2^{e+1})$, the next representative is

$$v_{e+1}=v_e+2^{e+1}\left(\frac{v_e^2-D}{2^{e+2}}\bmod 2\right).$$

Squaring this expression gives the necessary extra bit because $v_e$ is odd. For each odd prime of $M$, its square root need only be computed once per modulus. CRT combines these roots with $v_e$.

## Where the apparent smoothness gain goes

For even $A$, the derivative $2Ax+B$ is odd. The linear reduction $F(x)\equiv x+C\pmod2$ has one root, which lifts uniquely at every level. Uniform $x$ therefore gives $\Pr(2^j\mid F)=2^{-j}$ for $j\ge1$, and mean $v_2(F)=1$. For conventional odd $A$ with odd $B$, $2Ax+B$ ranges uniformly over odd residues modulo powers of two. The four solutions of $U^2=D\pmod{2^{j+2}}$ give $\Pr(2^j\mid F)=2^{1-j}$ and mean $v_2(F)=2$. These are periodic densities, with separate finite endpoint effects. Moving forced powers into $A$ changes the scale of $F$ and the rows visited. At equal leading scale the even-$A$ reduced polynomial has one fewer expected dyadic valuation bit than the odd-$A$ polynomial.

For $\ell\mid M$, reduction gives $F(x)=Bx+C\pmod\ell$ with $B$ a unit. One simple root lifts uniquely to each power of $\ell$. A split odd prime $\ell\nmid 2AD$ has two simple roots $x=(-B\pm\sqrt D)/(2A)\pmod\ell$. A prime dividing $D$ and coprime to $2A$ gives a repeated root modulo that prime. If its valuation in $D$ is one, every hit has valuation exactly one in $F$.

For fixed $M$, choose any odd $b$ with $b\equiv B\pmod{2M}$ and put $t=(B-b)/(2M)$. The same numerator occurs in the odd-$M$ polynomial, with the exact identity

$$F_{2^eM,B}(x)=2^{-e}F_{M,b}(t+2^e x).$$

Likewise $F_{2A,B+2At}(x)=F_{A,B}(2x+t)/2$ when $F_{A,B}(t)$ is even. A higher dyadic exponent selects a subprogression. Previously unvisited numerators arise when the physical numerator intervals change or a new odd coefficient mask introduces different progressions. Existing experiments compressed dyadically conditioned rows of fixed native polynomials. The present construction can choose the odd part near a different target and give each selected lane its own coordinate interval. [Earlier conditioned-stride experiment](../../window104/stride.md) · [Earlier prime-square implementation](../../tifa104/monic_twoside.md)

Two finite signed progressions $(B_i+S_i x)$ with $S_i=2A_i$ can share a numerator up to sign $\sigma$ only when $B_1\equiv\sigma B_2\pmod{\gcd(S_1,S_2)}$. If compatible, CRT gives a unique common class modulo $\mathrm{lcm}(S_1,S_2)$. Intersect that class with the intersection of the two signed numerator intervals to count the repeats exactly. A single duplicate cannot form a productive dependency by itself when the numerator is a unit modulo $N$.

## Exact repeat count for consecutive pure powers

The standalone search folds $B$ into $0<B<S/2$ for $S=2A$ and takes $-W\le x<W$. Its absolute numerators are precisely the positive integers at most $SW$ congruent to $B$ or $-B$ modulo $S$. For a pure dyadic coefficient, the two residues at the next level, with spacing $2S$, reduce to the two residues of the current level. Exactly $W$ of the $2W$ positive numerators at the new level lie below $SW$. This follows by counting the two reflected classes in each complete period and, for odd $W$, the single class in the remaining half period. All of those $W$ are already present. Any earlier, finer grid has a smaller numerator envelope. Consequently $L$ consecutive pure levels contain exactly $(L+1)W$ distinct numerators in $2LW$ physical positions. This is a finite identity independent of $D$.

Sorting by the coefficient size objective below visits a contiguous set of exponents at every prefix because the objective decreases to its minimum and increases beyond it. To append a larger exponent, keep the points outside the old maximum numerator envelope. To append a smaller one, retain precisely the points for which reduced $F$ is odd. Points with even $F$ lift to the already visited larger exponent. The selected parity is computable from $B$ and $C$. These two rules can preserve the physical order of first appearances. For the standalone pure solver, comparisons at duplicate numerators also give the same odd part of $|F|$, the same capped odd-prime sieve scores and the same residual after division. Its existing collector rejects repeated $|U|$. Applying the proof to other scoring rules requires checking their input invariants. [Standalone scorer and collector](family.rs)

A finite overlap replay used the first balanced input of the first training seed at each of six widths, the same coordinate spans and a full 64-polynomial allowance. At each width nine pure levels repeated exactly 44.44% of coordinates. Anchored schedules repeated 5.45–11.44%. These counts give the geometry through the entire allowance, including polynomials a successful search could skip. The checker counts signed intersections by CRT and also directly enumerates the union at 72 and 80 bits. [Schedule replay](math_overlap.py) · [All counts](math_overlap.tsv)

## Choosing the coefficient scale

For a symmetric real coordinate window of radius $W$ centered on the minimum of $F$, the maximum absolute value over the window is

$$\max\{D/(4A),\ AW^2-D/(4A)\}.$$

It is minimized by $A_*=\sqrt{D/2}/W$. Normalize this maximum by its value at the optimum and put $r=A/A_*$. The relative cost is $h(r)=\max(1/r,2r-1/r)$. Among two available coefficients $a$ and $2a$ with $a\le A_*\le 2a$, they tie at $a/A_*=\sqrt{3/8}$. The worst such rounding penalty is $\sqrt{8/3}$ in maximum norm. For an actual finite integer window and a specific $B$, its exact maximum occurs at an endpoint or at a closest admissible integer to $-B/(2A)$. Maximum norm is a geometric criterion. It does not predict elapsed time or relation yield on its own.

Silverman used square leading coefficients in MPQS. Alford and Pomerance gave the smooth-coefficient CRT sign construction, Gray updates, and discussed duplicates among polynomials in §§4–5. The algebra here specializes those approaches and the repository's dyadic conditioning to an even leading coefficient. [Silverman, *The Multiple Polynomial Quadratic Sieve*](https://doi.org/10.1090/S0025-5718-1987-0866119-8) · [Alford and Pomerance, *Implementing the self initializing quadratic sieve on a distributed network*](https://math.dartmouth.edu/~carlp/implementing.pdf)

An independent integer-only program exhaustively inspected 1,026 coefficient root sets, 92,610 signed norm identities, 29,106 adjacent-exponent identities and 395,982 finite signed lane intersections. It also compared valuation root counts at powers of two and of odd coefficient primes with direct enumeration. [Verifier](math_check.py) · [Counts](math_checks.tsv)

~~~sh
python3 -B math_check.py /tmp/dyadic-math-checks.tsv
cmp math_checks.tsv /tmp/dyadic-math-checks.tsv
~~~
