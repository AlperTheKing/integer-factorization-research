// rustc -O check.rs -o /tmp/rm_equal_check && /tmp/rm_equal_check
type Poly = Vec<i64>; // coefficients in ascending order, no trailing zero
type Divisor = (Poly, Poly); // Mumford u, v with y = v modulo u

struct Curve {
    p: i64,
    v: i64,
    t: i64,
    n: i64,
    f: Poly,
    inverse: Vec<i64>,
}

impl Curve {
    fn red(&self, a: i64) -> i64 {
        a.rem_euclid(self.p)
    }
    fn inv(&self, a: i64) -> i64 {
        let x = self.red(a);
        assert_ne!(x, 0);
        self.inverse[x as usize]
    }
    fn poly(&self, a: Vec<i64>) -> Poly {
        let mut a: Vec<_> = a.into_iter().map(|x| self.red(x)).collect();
        while a.last() == Some(&0) {
            a.pop();
        }
        a
    }
    fn add(&self, a: &Poly, b: &Poly, c: i64) -> Poly {
        self.poly(
            (0..a.len().max(b.len()))
                .map(|i| a.get(i).unwrap_or(&0) + c * b.get(i).unwrap_or(&0))
                .collect(),
        )
    }
    fn mul(&self, a: &Poly, b: &Poly) -> Poly {
        let mut v = vec![0; a.len() + b.len()];
        for (i, x) in a.iter().enumerate() {
            for (j, y) in b.iter().enumerate() {
                v[i + j] += x * y;
            }
        }
        self.poly(v)
    }
    fn eval(&self, a: &Poly, x: i64) -> i64 {
        a.iter().rev().fold(0, |y, c| self.red(y * x + c))
    }
    fn qr(&self, a: &Poly, b: &Poly) -> (Poly, Poly) {
        let mut r = a.clone();
        let mut q = vec![0; a.len()];
        let inv = self.inv(*b.last().unwrap());
        while r.len() >= b.len() {
            let shift = r.len() - b.len();
            let lead = self.red(r.last().unwrap() * inv);
            q[shift] = lead;
            for (i, x) in b.iter().enumerate() {
                r[i + shift] -= lead * x;
            }
            r = self.poly(r);
        }
        (self.poly(q), r)
    }
    fn exact(&self, a: &Poly, b: &Poly) -> Poly {
        let (q, r) = self.qr(a, b);
        assert!(r.is_empty());
        q
    }
    fn monic(&self, a: &Poly) -> Poly {
        self.mul(a, &vec![self.inv(*a.last().unwrap())])
    }
    fn new(p: i64, s: i64, t: i64) -> Self {
        let mut c = Self {
            p,
            v: 0,
            t,
            n: 0,
            f: vec![],
            inverse: vec![0; p as usize],
        };
        c.inverse[1] = 1;
        for i in 2..p {
            c.inverse[i as usize] = p - (p / i) * c.inverse[(p % i) as usize] % p;
        }
        let d = c.inv(s * s - 2);
        let v = c.red((s * s + 2) * d);
        c.v = v;
        c.n = c.red(4 * s * (s.pow(4) + 4) * d.pow(3));
        let constant = c.red(v * v * t - 1);
        for z in [
            2 * v,
            v * v - 1,
            constant,
            t * t - 4 * constant,
            v.pow(4) - t * v * v + constant,
            1 - t * v * v + constant * v.pow(4),
        ] {
            assert_ne!(c.red(z), 0);
        }
        // Set X=1/(x-v), Y=y X^3, moving the branch point (v,0) to infinity.
        c.f = c.mul(
            &vec![v, v * v - 1],
            &vec![
                1,
                4 * v,
                6 * v * v - t,
                4 * v.pow(3) - 2 * t * v,
                v.pow(4) - t * v * v + constant,
            ],
        );
        assert_eq!(c.f.len(), 6);
        c
    }
    fn validate(&self, (u, w): &Divisor) {
        assert_eq!(*u.last().unwrap(), 1);
        assert!(u.len() <= 3 && w.len() < u.len());
        assert!(self
            .qr(&self.add(&self.f, &self.mul(w, w), -1), u)
            .1
            .is_empty());
    }
    fn plus_point(&self, (u, w): &Divisor, x: i64, y: i64) -> Divisor {
        let line = vec![self.red(-x), 1];
        let at = self.eval(u, x);
        let wy = self.eval(w, x);
        let result = if at == 0 && self.red(wy + y) == 0 {
            let uu = self.exact(u, &line);
            let ww = self.qr(w, &uu).1;
            (uu, ww)
        } else {
            let k = if at != 0 {
                self.red((y - wy) * self.inv(at))
            } else {
                let h = self.exact(&self.add(&self.f, &self.mul(w, w), -1), u);
                self.red(self.eval(&h, x) * self.inv(2 * y))
            };
            let uu = self.mul(u, &line);
            let ww = self.add(w, u, k);
            if uu.len() <= 3 {
                (uu, ww)
            } else {
                let red = self.monic(&self.exact(&self.add(&self.f, &self.mul(&ww, &ww), -1), &uu));
                let neg = self.add(&vec![], &ww, -1);
                let rem = self.qr(&neg, &red).1;
                (red, rem)
            }
        };
        self.validate(&result);
        result
    }
    fn image(&self, x: i64, y: i64) -> Option<Divisor> {
        // Here x,y are on the original sextic. Its two correspondence images
        // have z²=W and ordinate n(x²+W-t)((x-v)z+1-vx)/y.
        let v = self.v;
        let den = self.red(x * x - v * v);
        if y == 0 || den == 0 {
            return None;
        }
        let square = self.red((v * v * x * x - 1) * self.inv(den));
        if self.red(v * v - square) == 0 {
            return None;
        }
        let u = self.monic(&self.poly(vec![1, 2 * v, v * v - square]));
        let scale = self.red(self.n * (x * x + square - self.t) * self.inv(y));
        let w = self
            .qr(
                &self.poly(vec![0, 0, scale * (x - v), scale * (1 - v * v)]),
                &u,
            )
            .1;
        let out = (u, w);
        self.validate(&out);
        Some(out)
    }
    fn curve_counts(&self) -> (i64, i64) {
        let p = self.p;
        let mut roots = vec![0; p as usize];
        for i in 0..p {
            roots[self.red(i * i) as usize] += 1;
        }
        let d = (2..p).find(|&i| roots[i as usize] == 0).unwrap();
        let mut n1 = 1;
        let mut n2 = 1; // one rational infinity on the odd model
        for a in 0..p {
            n1 += roots[self.eval(&self.f, a) as usize];
            for b in 0..p {
                let (y, z) = self.f.iter().rev().fold((0, 0), |(x, w), coef| {
                    (self.red(x * a + d * w * b + coef), self.red(x * b + w * a))
                });
                n2 += roots[self.red(y * y - d * z * z) as usize];
            }
        }
        (n1, n2)
    }
    fn curve_start_law(
        &self,
        total: usize,
        stage: u128,
        x: i64,
        y: i64,
    ) -> ([usize; 4], [usize; 4]) {
        assert_eq!(self.red(y * y), self.eval(&self.f, x));
        let e = (stage % total as u128) as usize;
        let identity = (vec![1], vec![]);
        let mut projective = [0; 4];
        let mut affine = [0; 4];
        let mut divisor = identity.clone();
        for k in 0..total {
            if divisor.0.len() <= 2 {
                let order = total / gcd(total, k * e % total);
                let cell = [1, 71, 73, 5183].iter().position(|&r| r == order).unwrap();
                projective[cell] += 1;
                // The X=0 points in the odd model are original sextic infinities.
                // The odd-model infinity itself corresponds to (v,0).
                if divisor.0 != [0, 1] {
                    affine[cell] += 1;
                }
            }
            divisor = self.plus_point(&divisor, x, y);
            assert_eq!(divisor == identity, k + 1 == total);
        }
        println!("p={} full generator odd ({x},{y}), post-orders [1,71,73,5183] whole C={projective:?} original affine={affine:?}",self.p);
        (projective, affine)
    }
    fn witness(
        &self,
        x: i64,
        y: i64,
        total: usize,
        h: usize,
        stage: u128,
        i: usize,
        j: usize,
    ) -> Option<Local> {
        assert_eq!(self.red(y * y), self.eval(&self.f, x));
        let ox = self.red(self.v + self.inv(x));
        let oy = self.red(y * self.inv(self.red(x.pow(3))));
        let image = self.image(ox, oy)?;
        let identity = (vec![1], vec![]);
        let mut multiples = vec![identity.clone()];
        loop {
            let next = self.plus_point(multiples.last().unwrap(), x, y);
            if next == identity {
                break;
            }
            multiples.push(next);
            assert!(multiples.len() <= total);
        }
        let order = multiples.len();
        assert_eq!(total % order, 0);
        let e = (stage % (order as u128)) as usize;
        if order / (gcd(e, order)) != h {
            return None;
        }
        let lambda = multiples.iter().position(|d| d == &image).unwrap();
        assert_eq!(lambda * lambda % order, 2 % order);
        let scalar_index = e * i % order;
        let rm_index = e * j % order * lambda % order;
        let target = &multiples[scalar_index];
        let rm = &multiples[rm_index];
        let matched = target == rm || target == &multiples[(order - rm_index) % order];
        println!("p={} odd P=({x},{y}) original=({ox},{oy}) ord(P)={order} M mod ord(P)={e} psi(P)=[{lambda}]P h={h} match={matched} scalar={target:?} RM={rm:?}",self.p);
        Some(Local {
            ox,
            oy,
            scalar: target.0[0],
            rm: rm.0[0],
            matched,
        })
    }
}
struct Local {
    ox: i64,
    oy: i64,
    scalar: i64,
    rm: i64,
    matched: bool,
}
fn gcd(mut a: usize, mut b: usize) -> usize {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}
fn crt(p: i64, q: i64, a: i64, b: i64) -> i64 {
    (0..q).map(|k| a + p * k).find(|x| x % q == b).unwrap()
}
fn run(h: usize, stage: u128, ij: (usize, usize), data: [(i64, i64, i64, i64, i64, i64); 2]) {
    let [p, q] = data.map(|row| row.0);
    let output = data.map(|(prime, s, t, group_order, x, y)| {
        let curve = Curve::new(prime, s, t);
        let (n1, n2) = curve.curve_counts();
        assert_eq!((n1 * n1 + n2) / 2 - prime, group_order);
        println!("p={prime} C1={n1} C2={n2} J={group_order}");
        curve
            .witness(x, y, group_order as usize, h, stage, ij.0, ij.1)
            .expect(
                "specified point has wrong post-stage order or is outside the correspondence chart",
            )
    });
    let [left, right] = output;
    assert_ne!(left.matched, right.matched);
    let pack = |a, b| crt(p, q, a, b);
    let scalar = pack(left.scalar, right.scalar);
    let rm = pack(left.rm, right.rm);
    let factor = gcd((p * q) as usize, scalar.abs_diff(rm) as usize);
    assert_eq!(factor, if left.matched { p } else { q } as usize);
    println!(
        "N={} s={} t={} old x={} old y={} scalar.u0={} RM.u0={} gcd={factor}",
        p * q,
        pack(data[0].1, data[1].1),
        pack(data[0].2, data[1].2),
        pack(left.ox, right.ox),
        pack(left.oy, right.oy),
        scalar,
        rm
    );
}
fn main() {
    run(
        119,
        1,
        (11, 1),
        [(13, 3, 7, 238, 6, 5), (19, 1, 4, 476, 1, 2)],
    );
    let stage = (1u128..=47).fold(1, |m, i| m / gcd((m % i) as usize, i as usize) as u128 * i);
    run(
        5183,
        stage,
        (79, 23),
        [
            (257, 6, 21, 14 * 5183, 1, 114),
            (487, 25, 99, 46 * 5183, 1, 219),
        ],
    );
    let counts = [
        (257, 6, 21, 72562, 1, 114, [2, 2, 2, 276]),
        (487, 25, 99, 238418, 3, 178, [2, 12, 8, 470]),
    ]
    .map(|(p, s, t, total, x, y, expected)| {
        let (full, affine) = Curve::new(p, s, t).curve_start_law(total, stage, x, y);
        assert_eq!(full, expected);
        assert_eq!(affine, expected);
        full
    });
    let all = 282 * 492;
    let same: usize = counts[0].iter().zip(counts[1]).map(|(p, q)| p * q).sum();
    assert_eq!(
        (all, all - same, 282 * counts[1][3]),
        (138744, 8980, 132540)
    );
}
