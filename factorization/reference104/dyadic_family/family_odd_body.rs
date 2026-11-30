struct Anchor {
    index: usize,
    next_prime: u64,
}

struct Jobs<'a> {
    n: u128,
    k: u64,
    fb: &'a [Base],
    anchors: Vec<Anchor>,
    cursor: usize,
    pending: Option<Job>,
}

impl<'a> Jobs<'a> {
    fn new(n: u128, k: u64, half: usize, fb: &'a [Base], _: Family) -> Self {
        let target = ((n as f64) * (k as f64) / 2.).sqrt() / half as f64;
        let eligible: Vec<usize> = (fb.len() / 2..fb.len()).filter(|&i| fb[i].r != 0).collect();
        let count = eligible.len().min(16);
        assert!(count >= 2);
        let anchors = (0..count)
            .map(|i| {
                let index = eligible[i * (eligible.len() - 1) / (count - 1)];
                let target_q = (target / fb[index].p as f64).sqrt();
                Anchor {
                    index,
                    next_prime: (target_q as u64).max(3) | 1,
                }
            })
            .collect();
        Self {
            n,
            k,
            fb,
            anchors,
            cursor: 0,
            pending: None,
        }
    }

    fn next(&mut self) -> Option<Job> {
        if let Some(job) = self.pending.take() {
            return Some(job);
        }
        let index = self.cursor;
        self.cursor = (self.cursor + 1) % self.anchors.len();
        let anchor = &mut self.anchors[index];
        let base = self.fb[anchor.index];
        let (q, root_q) = loop {
            let q = anchor.next_prime;
            anchor.next_prime += 2;
            if q == base.p || !prime(q) {
                continue;
            }
            let z = (self.n % u128::from(q)) as u64 * (self.k % q) % q;
            if let Some(root) = root(z, q) {
                if root != 0 {
                    break (q, root);
                }
            }
        };
        let q2 = q * q;
        let square = (self.n % u128::from(q2)) * u128::from(self.k) % u128::from(q2);
        let delta = (square as i128 - i128::from(root_q).pow(2)) / i128::from(q);
        let digit = delta.rem_euclid(i128::from(q)) as u64 * inv(2 * root_q % q, q) % q;
        let lift = root_q + digit * q;
        let odd_b = if lift % 2 == 0 { q2 - lift } else { lift };
        let a = q2 * base.p;
        let inverse = inv(2 * q2 % base.p, base.p);
        let roots = [base.r, base.p - base.r].map(|r| {
            let j = (r + base.p - odd_b % base.p) % base.p * inverse % base.p;
            let b = folded(odd_b + 2 * q2 * j, a);
            Job {
                a,
                b,
                c: coefficient(self.n, self.k, a, b),
                scale: 2 * q,
                odd: vec![anchor.index + 2],
            }
        });
        let [left, right] = roots;
        assert_ne!(left.b, right.b);
        self.pending = Some(right);
        Some(left)
    }
}
