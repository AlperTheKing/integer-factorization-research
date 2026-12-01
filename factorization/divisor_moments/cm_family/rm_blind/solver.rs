// Reduced Mumford pairs on the odd quintic, over the input ring Z/NZ.
// A nonunit pivot returns its gcd. A gcd equal to N means global degeneracy.
type Poly = Vec<u64>;
type Div = (Poly, Poly);
type Op<T> = Result<T, u64>;
pub const M: u128 = 442720643463713815200;

#[derive(Clone, Copy)]
struct Ring(u64);

fn gcd(mut a: u64, mut b: u64) -> u64 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}
impl Ring {
    fn add(self, a: u64, b: u64) -> u64 {
        let c = a + b;
        if c >= self.0 {
            c - self.0
        } else {
            c
        }
    }
    fn sub(self, a: u64, b: u64) -> u64 {
        if a >= b {
            a - b
        } else {
            self.0 - (b - a)
        }
    }
    fn mul(self, a: u64, b: u64) -> u64 {
        ((a as u128 * b as u128) % self.0 as u128) as u64
    }
    fn sq(self, x: u64) -> u64 {
        self.mul(x, x)
    }
    fn inv(self, x: u64) -> Op<u64> {
        if x == 1 {
            return Ok(1);
        }
        let (mut r, mut s) = (self.0, x);
        let (mut a, mut b) = (0i128, 1i128);
        while s != 0 {
            let q = r / s;
            (r, s) = (s, r % s);
            (a, b) = (b, a - q as i128 * b);
        }
        if r == 1 {
            Ok(a.rem_euclid(self.0 as i128) as u64)
        } else {
            Err(r)
        }
    }
    fn trim(self, mut p: Poly) -> Poly {
        while p.last() == Some(&0) {
            p.pop();
        }
        p
    }
    fn sum(self, a: &[u64], b: &[u64], subtract: bool) -> Poly {
        self.trim(
            (0..a.len().max(b.len()))
                .map(|i| {
                    let x = a.get(i).copied().unwrap_or(0);
                    let y = b.get(i).copied().unwrap_or(0);
                    if subtract {
                        self.sub(x, y)
                    } else {
                        self.add(x, y)
                    }
                })
                .collect(),
        )
    }
    fn scale(self, a: &[u64], v: u64) -> Poly {
        self.trim(a.iter().map(|&x| self.mul(x, v)).collect())
    }
    fn prod(self, a: &[u64], b: &[u64]) -> Poly {
        if a.is_empty() || b.is_empty() {
            return vec![];
        }
        let mut out = vec![0; a.len() + b.len() - 1];
        for (i, &x) in a.iter().enumerate() {
            for (j, &y) in b.iter().enumerate() {
                out[i + j] = self.add(out[i + j], self.mul(x, y));
            }
        }
        self.trim(out)
    }
    fn qr(self, a: &[u64], b: &[u64]) -> Op<(Poly, Poly)> {
        let &top = b.last().ok_or(self.0)?;
        if a.len() < b.len() {
            return Ok((vec![], a.to_vec()));
        }
        let inverse = self.inv(top)?;
        let mut rem = a.to_vec();
        let mut quotient = vec![0; a.len() - b.len() + 1];
        while rem.len() >= b.len() {
            let shift = rem.len() - b.len();
            let x = self.mul(rem[rem.len() - 1], inverse);
            quotient[shift] = x;
            for (i, &y) in b.iter().enumerate() {
                rem[shift + i] = self.sub(rem[shift + i], self.mul(x, y));
            }
            while rem.last() == Some(&0) {
                rem.pop();
            }
        }
        Ok((self.trim(quotient), rem))
    }
    fn exact(self, a: &[u64], b: &[u64]) -> Op<Poly> {
        let (q, r) = self.qr(a, b)?;
        if r.is_empty() {
            Ok(q)
        } else {
            Err(self.0)
        }
    }
    fn monic(self, a: &[u64]) -> Op<Poly> {
        Ok(self.scale(a, self.inv(*a.last().ok_or(self.0)?)?))
    }
    fn bezout(self, a: &[u64], b: &[u64]) -> Op<(Poly, Poly, Poly)> {
        let (mut old, mut current) = (a.to_vec(), b.to_vec());
        let (mut s, mut next_s) = (vec![1], vec![]);
        let (mut t, mut next_t) = (vec![], vec![1]);
        while !current.is_empty() {
            let (q, rem) = self.qr(&old, &current)?;
            let ss = self.sum(&s, &self.prod(&q, &next_s), true);
            let tt = self.sum(&t, &self.prod(&q, &next_t), true);
            (old, current) = (current, rem);
            (s, next_s) = (next_s, ss);
            (t, next_t) = (next_t, tt);
        }
        let unit = self.inv(*old.last().ok_or(self.0)?)?;
        Ok((
            self.scale(&old, unit),
            self.scale(&s, unit),
            self.scale(&t, unit),
        ))
    }
}

struct Curve {
    r: Ring,
    v: u64,
    t: u64,
    norm: u64,
    f: Poly,
}
impl Curve {
    fn from_mark(n: u64, s: u64, x: u64, y: u64) -> Op<(Self, Div)> {
        let r = Ring(n);
        let s2 = r.sq(s);
        let inv = r.inv(r.sub(s2, 2))?;
        let v = r.mul(r.add(s2, 2), inv);
        let vv = r.sq(v);
        let v4 = r.sq(vv);
        let norm = r.mul(
            r.mul(4, s),
            r.mul(r.add(r.sq(s2), 4), r.mul(r.sq(inv), inv)),
        );
        let xx = r.sq(x);
        let l = r.mul(r.sub(r.mul(v, x), 1), r.sub(x, v));
        let target = r.sub(r.add(r.mul(r.sq(y), r.inv(l)?), 1), r.sq(xx));
        let t = r.mul(target, r.inv(r.sub(vv, xx))?);
        let c = r.sub(r.mul(vv, t), 1);
        let top = r.add(r.sub(v4, r.mul(t, vv)), c);
        for z in [
            r.mul(2, v),
            r.sub(vv, 1),
            r.add(vv, 1),
            norm,
            c,
            r.sub(r.sq(t), r.mul(4, c)),
            top,
            r.add(r.sub(1, r.mul(t, vv)), r.mul(c, v4)),
        ] {
            let d = gcd(z, n);
            if d != 1 {
                return Err(d);
            }
        }
        let f = r.prod(
            &[v, r.sub(vv, 1)],
            &[
                1,
                r.mul(4, v),
                r.sub(r.mul(6, vv), t),
                r.sub(r.mul(4, r.mul(v, vv)), r.mul(2, r.mul(t, v))),
                top,
            ],
        );
        let u = r.inv(r.sub(x, v))?;
        let w = r.mul(y, r.mul(u, r.sq(u)));
        Ok((
            Self { r, v, t, norm, f },
            (vec![r.sub(0, u), 1], r.trim(vec![w])),
        ))
    }
    fn image(&self, x: u64, y: u64) -> Op<Div> {
        let r = self.r;
        let v = self.v;
        let vv = r.sq(v);
        let xx = r.sq(x);
        let z = r.mul(r.sub(r.mul(vv, xx), 1), r.inv(r.sub(xx, vv))?);
        let u = r.monic(&r.trim(vec![1, r.mul(2, v), r.sub(vv, z)]))?;
        if u.len() != 3 {
            return Err(r.0);
        }
        let k = r.mul(self.norm, r.mul(r.sub(r.add(xx, z), self.t), r.inv(y)?));
        let w = r
            .qr(
                &r.trim(vec![0, 0, r.mul(k, r.sub(x, v)), r.mul(k, r.sub(1, vv))]),
                &u,
            )?
            .1;
        Ok((u, w))
    }
    fn compose(&self, (u, v): &Div, (uu, vv): &Div) -> Op<Div> {
        if u.len() == 1 {
            return Ok((uu.clone(), vv.clone()));
        }
        if uu.len() == 1 {
            return Ok((u.clone(), v.clone()));
        }
        let r = self.r;
        let (a, aa, ab) = r.bezout(u, uu)?;
        let (d, c, e) = r.bezout(&a, &r.sum(v, vv, false))?;
        let top = r.exact(&r.prod(u, uu), &r.prod(&d, &d))?;
        if top.len() == 1 {
            return Ok((vec![1], vec![]));
        }
        let pair = r.sum(
            &r.prod(&r.prod(&aa, u), vv),
            &r.prod(&r.prod(&ab, uu), v),
            false,
        );
        let sum = r.sum(
            &r.prod(&c, &pair),
            &r.prod(&e, &r.sum(&r.prod(v, vv), &self.f, false)),
            false,
        );
        let mut w = r.qr(&r.exact(&sum, &d)?, &top)?.1;
        let mut top = top;
        while top.len() > 3 {
            top = r.monic(&r.exact(&r.sum(&self.f, &r.prod(&w, &w), true), &top)?)?;
            w = r.qr(&r.scale(&w, r.0 - 1), &top)?.1;
        }
        Ok((top, w))
    }
    fn times(&self, p: &Div, k: u128) -> Op<Div> {
        assert!(k > 0);
        let mut q = p.clone();
        for bit in (0..k.ilog2()).rev() {
            q = self.compose(&q, &q)?;
            if k & (1u128 << bit) != 0 {
                q = self.compose(&q, p)?;
            }
        }
        Ok(q)
    }
    fn compare(&self, one: &Div, two: &Div) -> Option<(u64, &'static str)> {
        let r = self.r;
        if one.0.len() != two.0.len() {
            return None;
        }
        let differences = |neg: bool| {
            let u = r.sum(&one.0, &two.0, true);
            let w = r.sum(&one.1, &two.1, !neg);
            u.into_iter().chain(w).collect::<Vec<_>>()
        };
        for neg in [false, true] {
            let d = differences(neg).into_iter().fold(r.0, gcd);
            if d > 1 && d < r.0 {
                return Some((d, "signed-endpoint"));
            }
        }
        for neg in [false, true] {
            for x in differences(neg) {
                let d = gcd(x, r.0);
                if d > 1 && d < r.0 {
                    return Some((d, "coefficient"));
                }
            }
        }
        None
    }
}
enum Attempt {
    Hit(u64, &'static str),
    Stop(&'static str),
    Retry,
}
fn run_mark(n: u64, s: u64, x: u64, y: u64, rm: bool) -> Attempt {
    let (c, p) = match Curve::from_mark(n, s, x, y) {
        Ok(value) => value,
        Err(d) if d < n => return Attempt::Hit(d, "setup"),
        Err(_) => return Attempt::Retry,
    };
    macro_rules! stage {
        ($code:expr,$tag:expr) => {
            match $code {
                Ok(value) => value,
                Err(d) if d < n => return Attempt::Hit(d, $tag),
                Err(_) => return Attempt::Stop("degenerate"),
            }
        };
    }
    let q = stage!(c.times(&p, M), "stage-one");
    if q.0.len() == 1 {
        return Attempt::Stop("identity");
    }
    let giant = stage!(c.times(&q, 79), "giant");
    let baby = if rm {
        let psi = stage!(c.image(x, y), "image");
        stage!(c.times(&psi, 23 * M), "rm-baby")
    } else {
        stage!(c.times(&q, 23), "scalar-baby")
    };
    match c.compare(&giant, &baby) {
        Some((d, tag)) => Attempt::Hit(d, tag),
        None => Attempt::Stop("miss"),
    }
}
fn splitmix(st: &mut u64) -> u64 {
    *st = st.wrapping_add(0x9e3779b97f4a7c15);
    let mut z = *st;
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
    z ^ (z >> 31)
}
fn uniform(st: &mut u64, n: u64) -> u64 {
    let lower = n.wrapping_neg() % n;
    loop {
        let x = splitmix(st);
        if x >= lower {
            return x % n;
        }
    }
}
pub fn screen(n: u64, rm: bool) -> (Option<u64>, &'static str) {
    assert!(n > 6 && n < 1 << 61 && n % 2 == 1);
    let mut st = n ^ 0x818a4d6b7f2c0583;
    for _ in 0..2 {
        let (s, x, y) = (
            uniform(&mut st, n),
            uniform(&mut st, n),
            uniform(&mut st, n),
        );
        match run_mark(n, s, x, y, rm) {
            Attempt::Hit(d, tag) => return (Some(d), tag),
            Attempt::Stop(tag) => return (None, tag),
            Attempt::Retry => (),
        }
    }
    (None, "unusable")
}
pub fn replay() -> (Option<u64>, &'static str) {
    let n = 125159;
    let (c, _) = Curve::from_mark(n, 74536, 89166, 29926).unwrap();
    assert_eq!(c.t, 29319);
    match run_mark(n, 74536, 89166, 29926, true) {
        Attempt::Hit(d, tag) => (Some(d), tag),
        Attempt::Stop(tag) => (None, tag),
        Attempt::Retry => (None, "unusable"),
    }
}
