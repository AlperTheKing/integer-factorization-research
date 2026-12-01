// Fixed small good reductions of the curve with (s,t)=(1,5).
type Elem = (i64, i64);

struct Field {
    p: i64,
    nonsquare: i64,
    roots: Vec<i64>,
}
impl Field {
    fn new(p: i64) -> Self {
        let mut roots = vec![0; p as usize];
        for y in 0..p {
            roots[(y * y % p) as usize] += 1;
        }
        let nonsquare = (2..p).find(|&d| roots[d as usize] == 0).unwrap();
        Self {
            p,
            nonsquare,
            roots,
        }
    }
    fn red(&self, x: i64) -> i64 {
        x.rem_euclid(self.p)
    }
    fn mul(&self, (a, b): Elem, (c, d): Elem) -> Elem {
        (
            self.red(a * c + self.nonsquare * b * d),
            self.red(a * d + b * c),
        )
    }
    fn add(&self, (a, b): Elem, (c, d): Elem) -> Elem {
        (self.red(a + c), self.red(b + d))
    }
    fn scale(&self, a: i64, (b, c): Elem) -> Elem {
        (self.red(a * b), self.red(a * c))
    }
    fn f(&self, x: Elem, c: i64) -> Elem {
        let xx = self.mul(x, x);
        let quartic = self.add(self.add(self.mul(xx, xx), self.scale(-5, xx)), (c, 0));
        let l1 = self.add(self.scale(-3, x), (-1, 0));
        let l2 = self.add(x, (3, 0));
        self.mul(self.mul(l1, l2), quartic)
    }
    fn count_curves(&self) -> (i64, i64) {
        let p = self.p;
        // The even sextic has 1+chi(-3) rational points at infinity.
        let mut cp = self.roots[self.red(-3) as usize];
        let mut cp2 = 2;
        let mut extension_roots = vec![0; p as usize * p as usize];
        for a in 0..p {
            for b in 0..p {
                let (c, d) = self.mul((a, b), (a, b));
                extension_roots[(c * p + d) as usize] += 1;
            }
        }
        for a in 0..p {
            cp += self.roots[self.f((a, 0), 44).0 as usize];
            for b in 0..p {
                let (y, z) = self.f((a, b), 44);
                let norm = self.red(y * y - self.nonsquare * z * z);
                let roots = extension_roots[(p * y + z) as usize];
                assert_eq!(roots, self.roots[norm as usize]);
                cp2 += roots;
            }
        }
        (cp, cp2)
    }
    fn mumford_count(&self) -> i64 {
        let p = self.p;
        // Send the rational Weierstrass point x=v to infinity via u=1/(x-v).
        // y^2*u^6 = ((v^2-1)u+v) * ((v*u+1)^4 - t*(v*u+1)^2*u^2 + c*u^4).
        let (v, t, c): (i64, i64, i64) = (-3, 5, 44);
        let quartic = [
            1,
            4 * v,
            6 * v * v - t,
            4 * v.pow(3) - 2 * t * v,
            v.pow(4) - t * v * v + c,
        ];
        let mut f = [0; 6];
        for (i, &coef) in quartic.iter().enumerate() {
            f[i] += v * coef;
            f[i + 1] += (v * v - 1) * coef;
        }
        assert_ne!(self.red(f[5]), 0);
        let mut total = 1; // unique degree-zero representative
        for x in 0..p {
            let fx = f.iter().rev().fold(0, |y, coef| self.red(y * x + coef));
            total += self.roots[fx as usize];
        }
        let mut inverses = vec![0; p as usize];
        for x in 1..p {
            inverses[x as usize] = (1..p).find(|y| x * y % p == 1).unwrap();
        }
        for u0 in 0..p {
            for u1 in 0..p {
                // Remainder r0+r1*x modulo x^2+u1*x+u0.
                let (mut r0, mut r1) = (0, 0);
                for coef in f.iter().rev() {
                    (r0, r1) = (self.red(coef - r1 * u0), self.red(r0 - r1 * u1));
                }
                if r1 == 0 {
                    total += self.roots[r0 as usize];
                }
                for v1 in 1..p {
                    let v0 = self.red((r1 + u1 * v1 * v1) * inverses[(2 * v1 % p) as usize]);
                    if self.red(v0 * v0 - u0 * v1 * v1) == r0 {
                        total += 1;
                    }
                }
            }
        }
        total
    }
    fn check_smooth(&self) {
        let (v, t, c): (i64, i64, i64) = (-3, 5, 44);
        // Two distinct linear roots, two distinct nonzero roots of X^2-tX+c
        // for X=x^2, and no intersection of those two sets of x-roots.
        for value in [
            2 * v,
            v * v - 1,
            c,
            t * t - 4 * c,
            v.pow(4) - t * v * v + c,
            1 - t * v * v + c * v.pow(4),
        ] {
            assert_ne!(self.red(value), 0);
        }
    }
}
fn main() {
    println!("p\tC(p)\tC(p^2)\tJ from counts\tJ from Mumford");
    for (p, cp0, cp20, order) in [(13, 18, 210, 254), (97, 66, 9270, 6716)] {
        let f = Field::new(p);
        f.check_smooth();
        let (cp, cp2) = f.count_curves();
        let jac = (cp * cp + cp2) / 2 - p;
        let divisors = f.mumford_count();
        assert_eq!((cp, cp2, jac, divisors), (cp0, cp20, order, order));
        println!("{p}\t{cp}\t{cp2}\t{jac}\t{divisors}");
    }
    let f = Field::new(97);
    let (x, z, v, t, n) = (0, 65, -3, 5, -20);
    assert_eq!(f.red(x * x * z * z - v * v * (x * x + z * z) + 1), 0);
    let rhs = f
        .red(n * (x * x + z * z - t) * (x * z - v * (x + z) + 1))
        .pow(2)
        % 97;
    let product = |c| f.red(f.f((x, 0), c).0 * f.f((z, 0), c).0);
    assert_eq!(
        (rhs, product(v * v * t - 1), product(v * t - 1)),
        (12, 12, 69)
    );
    assert_eq!(6716, 4 * 23 * 73);
    assert_eq!(254, 2 * 127);
    for r in [73, 127] {
        let roots: Vec<_> = (0..r).filter(|&u| (u * u) % r == 2).collect();
        assert_eq!(roots.len(), 2);
        for u in roots {
            assert_ne!((9 + 2) % r, 0);
            assert_ne!((9 - 2) % r, 0);
            assert_eq!((9 + 2 * u) % r == 0 || (9 - 2 * u) % r == 0, r == 73);
        }
    }
}
