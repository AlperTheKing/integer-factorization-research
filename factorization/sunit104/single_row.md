# How far away is the first factor-producing singleton?

We can compute the exact distance to an individual factor-producing row in two directions, using the known factors of the published synthetic inputs as an oracle. Across all 80 inputs, even the best case with $|d|\le32768$ requires $v\ge835{,}256{,}803{,}086{,}888$. Conversely, limiting $v$ to 64 requires $d\ge941{,}519{,}778{,}769{,}775{,}241$ in the best case across the same inputs. The two global minima may occur on different inputs. These numbers apply to a **single primitive unit row**, and have no prime smoothness restrictions. The factor labels are needed to calculate the minima. [Exact witnesses for every input](single-row.tsv) · [Implementation](single_row.py)

Let $N=pq$ with distinct odd primes, $u=Nv+d>0$, $v>0$, and $0<|d|$, with $\gcd(d,vN)=1$. Then $u$ and $|d|$ are coprime. For $ud$ to be a positive square, $d=y^2$ and $u=x^2$ for coprime positive integers $x>y$. A factor-producing row gives opposite choices of signs for $x/y$ at $p$ and $q$.

**Minimum denominator at a fixed radius.** Given $d\le D$, enumerate $1\le y\le\lfloor\sqrt D\rfloor$ coprime to $N$. By the Chinese remainder theorem there is a unique residue $r$ that is $1$ at $p$ and $-1$ at $q$. Exactly two residue classes, $x\equiv\pm r y\pmod N$, give a nontrivial split. In each class take the first integer $x>y$ with $\gcd(x,y)=1$. It exists because adding $N$ traverses every residue mod $y$. For a fixed $y$ the positive denominator $(x^2-y^2)/N$ is strictly increasing in $x$. Minimizing over the two signs and every permitted $y$ therefore gives the exact least denominator, even when arbitrarily large denominators are allowed.

**Minimum offset at a fixed denominator cap.** Since $(x-y)(x+y)=Nv$ and each of $p,q$ divides exactly one of these terms, the unordered factors have the form $pa,qb$ with $ab=v$. Conversely such a pair with matching parity gives $x=(pa+qb)/2$ and $y=|pa-qb|/2$. Reject zero or nonunit $y$. Enumerating every positive $(a,b)$ with $ab\le V$ proves the minimum of $d=y^2$ for that cap, even with arbitrarily large offsets.

For $D=4096$ the minimum denominator among all 80 inputs was the same as for $D=32768$. On the eight 128-bit inputs, the minimum denominator for radius 4096 was 1,245,222,668,657,914,674,158,078,025,087,239. For $V=4$ the smallest offset across all 80 inputs was the same as at $V=64$. These exact finite-panel minima permit much stronger conclusions about one-row methods than a failed search in a single rectangle. Several rows can combine under different conditions. [Unrestricted subset calculation](determinant.md)

The code independently enumerates the integers $x,y$ and recomputes the gcds on five toy semiprimes at three combinations of bounds. Every reported full-panel witness is checked against its defining integer identity, its coprimality and both prime factors. Run the following from the repository root with a fresh destination.

~~~sh
python3 -B factorization/sunit104/single_row.py /tmp/single-row.tsv
~~~
