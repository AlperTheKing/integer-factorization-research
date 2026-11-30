# Using a sieve root to distinguish two signs on an elliptic curve

One ordinary sieve row and two tripled elliptic points split **63,143 = 233 × 271**. The row alone has odd exponent at 7. Comparing the two elliptic x-coordinates alone gives the entire modulus. The sieve supplies a modular square root that fixes the second point's y-coordinate, and the two signed differences recover the factors. The example was constructed by looking for divisors of the rational x-coordinate difference. A bounded search on 132 ordinary 72–104-bit semiprimes found zero opportunities for this signed comparison, even with every required square root granted. [Scalar Rust witness checker](elliptic_sign.rs) · [Exact census](elliptic_sign.json)

## Extraction and its limitation

Fix a rational elliptic curve $E:y^2=f(x)=x^3+Ax+B$ and a rational point $P$. Suppose a signed quadratic-sieve relation satisfies $u^2\equiv d s^2\pmod N$ and $s$ is a unit. It gives $r=u/s\bmod N$, a square root of $d$. For an integer $t$ with $f(t)=h^2d$, the same root constructs a second point $Q=(t,hr)$ modulo $N$. This uses the arithmetic value returned by the sieve. The quadratic-sieve relation and the use of x-coordinate collisions in ECM are classical. [Pomerance on square congruences](https://websites.math.leidenuniv.nl/algebra/sieving.pdf) · [Lenstra on elliptic factorization](https://pages.cs.wisc.edu/~cs812-1/Lenstra1987.pdf) · [Zimmermann and Dodson on the ECM continuation, §3](https://members.loria.fr/PZimmermann/papers/ecm.pdf)

Take $d$ nonsquare over the rationals. In $K=\mathbb Q(\sqrt d)$ write $Q_0=(t,h\sqrt d)$. The nonidentity automorphism $\sigma$ sends $Q_0$ to $-Q_0$. Multiplication by an integer commutes with $\sigma$. For finite multiples this gives $[b]Q_0=(X_b,C_b h\sqrt d)$ with $X_b,C_b$ rational. Write $[a]P=(U_a,V_a)$. Assume good odd reduction at both factors of $N=pq$ and that the displayed denominators and $2V_aC_bh$ are units. If $X_b=U_a\bmod N$, the curve equation gives

$$
(C_b h r-V_a)(C_b h r+V_a)=0\pmod N.
$$

At each prime exactly one sign vanishes. The two gcds with $N$ give complementary factors when the signs differ across the two primes. Equivalently $V_a/(C_bh)$ gives a second square root of $d\bmod N$. The elliptic calculation provides the second root, and the stored sieve row provides the first.

**A regular sign split always requires divisibility of a nonzero, explicitly specified integer.** If $X_b=U_a$ holds already in characteristic zero, then $[a]P=\pm[b]Q_0$. Applying $\sigma$ gives the opposite sign, hence $2[a]P=O$. A finite such endpoint has $V_a=0$. Consequently an eligible pair satisfies $U_a-X_b\ne0$ in $\mathbb Q$; the needed modular collision requires $N$ to divide its numerator in lowest terms. If that numerator shares just one prime with $N$, the unsigned x-coordinate gcd already gives a factor. The argument applies separately to every member of a fixed catalog of points and scalars. It leaves open input-dependent constructions that arrange modular divisibility at low cost.

## A single-row witness

Use $E:y^2=x^3-x+1$, $P=(0,1)$, $t=2$, $f(2)=7$ and $N=63143$. All denominators used below are units modulo $N$.

$$
625^2-6N=7\cdot41^2,\qquad r=625/41\bmod N=36977.
$$

The row's squareclass is 7, so only an even multiplicity gives a square using this row alone, with a trivial square-root gcd. For $Q_0=(2,\sqrt7)$ the multiples are

$$
[3]P=(56,419),\qquad
[3]Q_0=\left(-2582/2209,\;(29677/103823)\sqrt7\right).
$$

Their x-coordinate difference has numerator $126286=2N$. On substituting $r$, the second y-coordinate is 55,407 modulo $N$. The gcds of $55407-419$ and $55407+419$ with $N$ equal 233 and 271. The Rust program accepts only the integer, row and curve parameters. It computes both multiples directly over the composite residue ring. The Python checker independently computes the rational multiples before reduction. [Witness data](elliptic_sign.json) · [Rational-arithmetic implementation](elliptic_sign.py)

## Exact searches and the stronger control

On all 1,540 products of distinct primes in $[53,353]$, use $2\le t\le64$ with nonsquare $f(t)$ and $a=b=3$. For each of the multipliers $1,2,3,5,6,7$, test 32 consecutive $u$ starting at $\lfloor\sqrt{kN}\rfloor+1$. The diagnostic attaches a row when the positive squarefree part of $u^2-kN$ agrees with that of $f(t)$, and restricts to unit denominators and nonzero endpoint ordinates at the factors. Exact factorization of these tiny norms was granted for matching. The 1,416 attached row–point combinations occurred on 750 products. The unsigned collision on attached rows split 80 products. The signed test added the one witness above. Scanning the unsigned collisions on every available $t$ split 714 products, including the witness at $t=7$. The signed comparison therefore added zero inputs to this stronger control across the census. The prime labels served only to generate the test set and verify each proper signed result. [Census and filter definitions](elliptic_sign.py)

On the fixed public panel of 132 balanced 72–104-bit products, extend the catalog to every $2\le t\le256$ with nonsquare $f(t)$ and independently choose $1\le a,b\le12$. Three of the 255 candidate $t$ had square $f(t)$ and were excluded. For each remaining pair the necessary x-coordinate condition was tested directly, granting availability of an appropriate sieve row for every $t$. Among **4,790,016** input–point–scalar combinations there were **zero** proper unsigned x-gcds and **zero** saturated collisions with regular coordinates. The fixed catalog cannot speed this benchmark by signed recovery. The experiment measured identities and coverage; it makes no latency or mathematical priority claim. [132-input manifest](../../reference104/matched_new-inputs.tsv) · [Counts and reproduction code](elliptic_sign.py)

~~~sh
rustc --edition=2021 -O -C target-cpu=generic -C no-vectorize-loops \
  -C no-vectorize-slp elliptic_sign.rs -o /tmp/elliptic-sign
/tmp/elliptic-sign 63143 6 625 7 41 2 1
python3 -B elliptic_sign.py
~~~
