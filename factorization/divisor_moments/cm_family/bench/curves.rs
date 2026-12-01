// The Jacobian formulas follow the fixed-curve pilot. General doubling includes A*Z^4.
struct MarkedCurve<const CM: bool> {
    m: Montgomery,
    a: u64,
    exceptional: Signals,
}
impl<const CM: bool> MarkedCurve<CM> {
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
        let triple_xx = m.add(twice(xx), xx);
        let slope = if CM {
            triple_xx
        } else {
            m.add(triple_xx, m.mul(self.a, m.fourth(p.z)))
        };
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

    fn coordinate(&self, p: Jacob) -> (u64, u64) {
        let m = self.m;
        let z2 = m.mul(p.z, p.z);
        if CM {
            let cube = |x| m.mul(m.mul(x, x), x);
            (cube(p.x), cube(z2))
        } else {
            (p.x, z2)
        }
    }
    fn search(&mut self, mut q: Jacob) -> (Option<u64>, &'static str) {
        for e in B1_POWERS {
            q = self.times(q, e);
            if q.z == 0 {
                break;
            }
        }
        if let Some(d) = self.exceptional.take(self.m) {
            return (Some(d), "stage1");
        }
        if q.z == 0 {
            return (None, "stage1_infinity");
        }
        let babies = BABIES.map(|j| {
            let r = self.times(q, j);
            self.coordinate(r)
        });
        let step = self.times(q, 30);
        let mut giants = [step; 20];
        for j in 1..giants.len() {
            giants[j] = self.plus(giants[j - 1], step);
        }
        if let Some(d) = self.exceptional.take(self.m) {
            return (Some(d), "table");
        }
        let m = self.m;
        for g in giants {
            let (x, z) = self.coordinate(g);
            for (v, w) in babies {
                self.exceptional.record(m, m.sub(m.mul(x, w), m.mul(z, v)));
            }
        }
        (self.exceptional.take(m), "comparison")
    }
}

fn draw_residue(state: &mut u64, n: u64) -> u64 {
    let cutoff = n.wrapping_neg() % n;
    loop {
        let w = random(state);
        if w >= cutoff {
            return w % n;
        }
    }
}

fn sample<const CM: bool>(m: Montgomery, state: &mut u64) -> (Jacob, u64, u64) {
    let x = m.encode(draw_residue(state, m.n));
    let y = m.encode(draw_residue(state, m.n));
    let a = if CM {
        0
    } else {
        m.encode(draw_residue(state, m.n))
    };
    let b = m.sub(m.sub(m.mul(y, y), m.mul(m.mul(x, x), x)), m.mul(a, x));
    (Jacob { x, y, z: m.one }, a, b)
}

fn discriminant<const CM: bool>(m: Montgomery, a: u64, b: u64) -> u64 {
    if CM {
        return b;
    }
    let a3 = m.mul(m.mul(a, a), a);
    let aa = m.add(a3, a3);
    m.add(m.add(aa, aa), m.mul(m.encode(27), m.mul(b, b)))
}
fn seed(n: u64, index: usize) -> u64 {
    n ^ 0x72658310ea942db7 ^ (index as u64).wrapping_mul(0x9e3779b97f4a7c15)
}

fn screen<const CM: bool>(n: u64, cap: usize) -> (Option<u64>, usize, &'static str) {
    let g = gcd(6, n);
    if g > 1 {
        return ((g < n).then_some(g), 0, "small");
    }
    let m = Montgomery::new(n);
    let mut curve = MarkedCurve::<CM> {
        m,
        a: 0,
        exceptional: Signals::new(m),
    };
    for index in 0..cap {
        let mut state = seed(n, index);
        let base = loop {
            let (q, a, b) = sample::<CM>(m, &mut state);
            let d = gcd(n, discriminant::<CM>(m, a, b));
            if d == n {
                continue;
            }
            if d > 1 {
                return (Some(d), index + 1, "discriminant");
            }
            curve.a = a;
            break q;
        };
        let (divisor, stage) = curve.search(base);
        if divisor.is_some() {
            return (divisor, index + 1, stage);
        }
    }
    (None, cap, "miss")
}
