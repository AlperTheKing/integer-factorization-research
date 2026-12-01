const B1_POWERS: [u64; 15] = [32, 27, 25, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47];
const BABIES: [u64; 4] = [1, 7, 11, 13];

#[derive(Copy, Clone, Debug)]
struct Jacob {
    x: u64,
    y: u64,
    z: u64,
}

// All logged residues are nonzero modulo N. A full batch gcd therefore
// splits into at least one individually proper gcd.
struct Signals {
    product: u64,
    terms: Vec<u64>,
}
impl Signals {
    fn new(m: Montgomery) -> Self {
        Self {
            product: m.one,
            terms: Vec::with_capacity(160),
        }
    }
    fn record(&mut self, m: Montgomery, v: u64) {
        if v != 0 {
            self.product = m.mul(self.product, v);
            self.terms.push(v);
        }
    }
    fn take(&mut self, m: Montgomery) -> Option<u64> {
        let g = gcd(self.product, m.n);
        let d = if g == m.n {
            Some(
                self.terms
                    .iter()
                    .map(|&x| gcd(x, m.n))
                    .find(|&d| d > 1 && d < m.n)
                    .expect("nonzero batch terms with full gcd have a separating term"),
            )
        } else {
            (g > 1).then_some(g)
        };
        self.terms.clear();
        self.product = m.one;
        d
    }
}
struct Curve {
    m: Montgomery,
    exceptional: Signals,
}
impl Curve {
    fn new(n: u64) -> Self {
        let m = Montgomery::new(n);
        Self {
            m,
            exceptional: Signals::new(m),
        }
    }
    fn start(&self) -> Jacob {
        Jacob {
            x: self.m.encode(3),
            y: self.m.encode(5),
            z: self.m.one,
        }
    }
    fn infinity(&self) -> Jacob {
        Jacob {
            x: self.m.one,
            y: self.m.one,
            z: 0,
        }
    }
    fn double(&mut self, p: Jacob) -> Jacob {
        if p.z == 0 || p.y == 0 {
            return self.infinity();
        }
        let m = self.m;
        self.exceptional.record(m, p.y);
        let twice = |a| m.add(a, a);
        let yy = m.mul(p.y, p.y);
        let xx = m.mul(p.x, p.x);
        let s = twice(twice(m.mul(p.x, yy)));
        let slope = m.add(twice(xx), xx);
        let x = m.sub(m.mul(slope, slope), twice(s));
        Jacob {
            x,
            y: m.sub(
                m.mul(slope, m.sub(s, x)),
                twice(twice(twice(m.mul(yy, yy)))),
            ),
            z: twice(m.mul(p.y, p.z)),
        }
    }
    fn plus(&mut self, p: Jacob, q: Jacob) -> Jacob {
        if p.z == 0 {
            return q;
        }
        if q.z == 0 {
            return p;
        }
        let m = self.m;
        let (z1, z2) = (m.mul(p.z, p.z), m.mul(q.z, q.z));
        let (u1, u2) = (m.mul(p.x, z2), m.mul(q.x, z1));
        let s1 = m.mul(p.y, m.mul(z2, q.z));
        let s2 = m.mul(q.y, m.mul(z1, p.z));
        let h = m.sub(u2, u1);
        let r = m.sub(s2, s1);
        if h == 0 {
            if r == 0 {
                return self.double(p);
            }
            self.exceptional.record(m, r);
            return self.infinity();
        }
        self.exceptional.record(m, h);
        let hh = m.mul(h, h);
        let h3 = m.mul(hh, h);
        let t = m.mul(u1, hh);
        let x = m.sub(m.sub(m.mul(r, r), h3), m.add(t, t));
        Jacob {
            x,
            y: m.sub(m.mul(r, m.sub(t, x)), m.mul(s1, h3)),
            z: m.mul(h, m.mul(p.z, q.z)),
        }
    }
    fn times(&mut self, p: Jacob, k: u64) -> Jacob {
        if k == 0 {
            return self.infinity();
        }
        let mut r = p;
        for bit in (0..k.ilog2()).rev() {
            r = self.double(r);
            if (k >> bit) & 1 != 0 {
                r = self.plus(r, p);
            }
        }
        r
    }
    fn coordinate(&self, p: Jacob, cubed: bool) -> (u64, u64) {
        let m = self.m;
        let (a, b) = (p.x, m.mul(p.z, p.z));
        if cubed {
            let cube = |v| m.mul(m.mul(v, v), v);
            (cube(a), cube(b))
        } else {
            (a, b)
        }
    }
    fn giant_table(&mut self, q: Jacob, cube_indices: bool) -> [Jacob; 20] {
        let step = self.times(q, if cube_indices { 27000 } else { 30 });
        let mut table = [step; 20];
        let (mut delta, mut second, third) = if cube_indices {
            (
                self.times(step, 7),
                self.times(step, 12),
                self.times(step, 6),
            )
        } else {
            (step, step, step)
        };
        for k in 1..20 {
            table[k] = self.plus(table[k - 1], delta);
            if cube_indices && k < 19 {
                delta = self.plus(delta, second);
                if k < 18 {
                    second = self.plus(second, third);
                }
            }
        }
        table
    }
}

fn first_curve(n: u64, arm: usize) -> (Option<u64>, &'static str, usize) {
    let initial = gcd(n, 6);
    if initial > 1 {
        return ((initial < n).then_some(initial), "discriminant", 0);
    }
    let mut ec = Curve::new(n);
    let mut q = ec.start();
    for e in B1_POWERS {
        q = ec.times(q, e);
        if q.z == 0 {
            break;
        }
    }
    if let Some(d) = ec.exceptional.take(ec.m) {
        return (Some(d), "stage1", 0);
    }
    if q.z == 0 {
        return (None, "stage1_infinity", 0);
    }
    let babies = BABIES.map(|k| {
        let r = ec.times(q, if arm == 2 { k.pow(3) } else { k });
        ec.coordinate(r, arm == 0)
    });
    let giants = ec.giant_table(q, arm == 2);
    if let Some(d) = ec.exceptional.take(ec.m) {
        return (Some(d), "table", 0);
    }
    let m = ec.m;
    for r in giants {
        let (x, z) = ec.coordinate(r, arm == 0);
        for (v, w) in babies {
            ec.exceptional.record(m, m.sub(m.mul(x, w), m.mul(v, z)));
        }
    }
    match ec.exceptional.take(m) {
        Some(d) => (Some(d), "comparison", 80),
        None => (None, "miss", 80),
    }
}
