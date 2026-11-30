// Scalar multiple-polynomial quadratic sieve for the public 72–104-bit benchmark.
// With A=q² and B²=kN (mod 4A), (2Ax+B)² ≡ (2q)² Q(x) (mod N).
use std::collections::HashMap;

#[derive(Clone, Copy)]
struct BasePrime {
    p: u64,
    root: u64,
    weight: u16,
}

struct Relation {
    y: u128,
    square: u128,
    factors: Vec<usize>,
    parity: u128,
}

fn gcd(mut a: u128, mut b: u128) -> u128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

fn mul_mod(mut a: u128, mut b: u128, n: u128) -> u128 {
    if let Some(t) = a.checked_mul(b) {
        return t % n;
    }
    let mut out = 0;
    while b != 0 {
        if b & 1 == 1 {
            out += a;
            if out >= n {
                out -= n;
            }
        }
        a += a;
        if a >= n {
            a -= n;
        }
        b >>= 1;
    }
    out
}

fn pow_word(mut a: u64, mut b: u64, p: u64) -> u64 {
    let mut result = 1;
    while b != 0 {
        if b & 1 != 0 {
            result = result * a % p;
        }
        a = a * a % p;
        b >>= 1;
    }
    result
}

fn sqrt_mod(a: u64, p: u64) -> Option<u64> {
    if a == 0 {
        return Some(0);
    }
    if pow_word(a, (p - 1) / 2, p) != 1 {
        return None;
    }
    if p % 4 == 3 {
        return Some(pow_word(a, (p + 1) / 4, p));
    }
    let s = (p - 1).trailing_zeros();
    let d = (p - 1) >> s;
    let mut z = 2;
    while pow_word(z, (p - 1) / 2, p) == 1 {
        z += 1;
    }
    let mut c = pow_word(z, d, p);
    let mut x = pow_word(a, d.div_ceil(2), p);
    let mut t = pow_word(a, d, p);
    let mut m = s;
    while t != 1 {
        let mut i = 1;
        let mut test = t * t % p;
        while test != 1 {
            test = test * test % p;
            i += 1;
        }
        let b = pow_word(c, 1 << (m - i - 1), p);
        x = x * b % p;
        c = b * b % p;
        t = t * c % p;
        m = i;
    }
    Some(x)
}

fn is_prime(n: u64) -> bool {
    if n <= 3 {
        return n >= 2;
    }
    if n % 2 == 0 || n % 3 == 0 {
        return false;
    }
    let mut d = 5;
    while d * d <= n {
        if n % d == 0 || n % (d + 2) == 0 {
            return false;
        }
        d += 6;
    }
    true
}

fn multipliers(n: u128) -> Vec<u64> {
    let primes = [
        3u64, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73,
    ];
    let mut candidates = Vec::new();
    for k in (1..=127u64).step_by(2) {
        if (n as u64).wrapping_mul(k) % 8 != 1
            || k % 9 == 0
            || k % 25 == 0
            || k % 49 == 0
            || k % 121 == 0
        {
            continue;
        }
        let mut score = -0.5 * (k as f64).ln();
        for p in primes {
            let rem = (n % p as u128) as u64 * (k % p) % p;
            let bonus = if rem == 0 {
                1.0
            } else if pow_word(rem, (p - 1) / 2, p) == 1 {
                2.0
            } else {
                0.0
            };
            score += bonus * (p as f64).ln() / (p - 1) as f64;
        }
        candidates.push((score, k));
    }
    candidates.sort_by(|a, b| b.0.total_cmp(&a.0).then(a.1.cmp(&b.1)));
    candidates.into_iter().map(|(_, k)| k).collect()
}

fn base(kn: u128, len: usize) -> Vec<BasePrime> {
    let mut fb = vec![BasePrime {
        p: 2,
        root: 1,
        weight: 4,
    }];
    let mut p = 3;
    while fb.len() < len {
        if is_prime(p) {
            if let Some(root) = sqrt_mod((kn % p as u128) as u64, p) {
                fb.push(BasePrime {
                    p,
                    root,
                    weight: ((p as f64).log2() * 4.0).round() as u16,
                });
            }
        }
        p += 2;
    }
    fb
}

fn mark(scores: &mut [u16], r: u64, step: u64, weight: u16, half: usize) {
    let start = (r + (half as u64 % step)) % step;
    for i in (start as usize..scores.len()).step_by(step as usize) {
        scores[i] += weight;
    }
}

fn score_odd(scores: &mut [u16], a: u64, b: u64, c: i128, fb: &[BasePrime], half: usize) {
    for &BasePrime { p, root, weight } in &fb[1..] {
        // q exceeds every factor-base prime, so 2A has an inverse.
        let inv = pow_word(2 * (a % p) % p, p - 2, p);
        let first = (root + p - b % p) * inv % p;
        let second = (2 * p - root - b % p) * inv % p;
        let count = if first == second { 1 } else { 2 };
        for &r in &[first, second][..count] {
            mark(scores, r, p, weight, half);
            if p > 37 || root == 0 {
                continue;
            }
            let derivative = (2 * (a % p) * r + b % p) % p;
            let inv_derivative = pow_word(derivative, p - 2, p);
            let mut rr = r;
            let mut modulus = p;
            while modulus * p <= 4096 {
                let xr = rr as i128;
                let t = (a as i128 * xr * xr + b as i128 * xr + c) / modulus as i128;
                let digit = (-t).rem_euclid(p as i128) as u64 * inv_derivative % p;
                rr += digit * modulus;
                modulus *= p;
                mark(scores, rr, modulus, weight, half);
            }
        }
    }
}

fn try_dependency(
    n: u128,
    mut mask: u128,
    relation: &Relation,
    saved: &[Relation],
    fb: &[BasePrime],
) -> Option<u128> {
    let mut left = relation.y;
    let mut right = relation.square;
    let mut exps = vec![0usize; fb.len() + 1];
    for &j in &relation.factors {
        exps[j] += 1;
    }
    while mask != 0 {
        let j = mask.trailing_zeros() as usize;
        mask &= mask - 1;
        let r = &saved[j];
        left = mul_mod(left, r.y, n);
        right = mul_mod(right, r.square, n);
        for &i in &r.factors {
            exps[i] += 1;
        }
    }
    for (idx, &e) in exps.iter().enumerate() {
        debug_assert_eq!(e % 2, 0);
        if idx != 0 {
            for _ in 0..e / 2 {
                right = mul_mod(right, fb[idx - 1].p as u128, n);
            }
        }
    }
    let d = gcd(left.abs_diff(right), n);
    if d > 1 && d < n {
        return Some(d);
    }
    let d = gcd(left + right, n);
    (d > 1 && d < n).then_some(d)
}

struct Matrix {
    pivots: Vec<Option<(u128, u128)>>,
    saved: Vec<Relation>,
}

impl Matrix {
    fn add(&mut self, r: Relation, fb: &[BasePrime], n: u128) -> Option<u128> {
        let mut row = r.parity;
        let mut mask = 0;
        while row != 0 {
            let j = row.trailing_zeros() as usize;
            if let Some((v, combo)) = self.pivots[j] {
                row ^= v;
                mask ^= combo;
            } else {
                mask ^= 1u128 << self.saved.len();
                self.pivots[j] = Some((row, mask));
                self.saved.push(r);
                return None;
            }
        }
        try_dependency(n, mask, &r, &self.saved, fb)
    }
}

#[derive(Clone, Copy)]
enum Job {
    Factor(u128),
    Sieve { q: u64, a: u64, b: u64, c: i128 },
}

fn next_job(kn: u128, n: u128, cursor: &mut u64) -> Job {
    let root = loop {
        *cursor += 2;
        let q = *cursor;
        if !is_prime(q) {
            continue;
        }
        if let Some(root) = sqrt_mod((kn % q as u128) as u64, q) {
            if root == 0 {
                if n % q as u128 == 0 {
                    return Job::Factor(q as u128);
                }
            } else {
                break root;
            }
        }
    };
    let q = *cursor;
    let a = q * q;
    let delta = (kn % a as u128) as i128 - (root as i128).pow(2);
    let digit =
        (delta / q as i128).rem_euclid(q as i128) as u64 * pow_word(2 * root % q, q - 2, q) % q;
    let mut b = root + digit * q;
    if b % 2 == 0 {
        b = a - b;
    }
    let c = ((b as i128).pow(2) - kn as i128) / (4 * a as i128);

    Job::Sieve { q, a, b, c }
}

struct Sieve<'a> {
    n: u128,
    half: usize,
    large: u64,
    fb: &'a [BasePrime],
}

impl Sieve<'_> {
    fn collect(&self, job: Job, scores: &mut [u16]) -> Vec<(u128, Relation)> {
        let Job::Sieve { q, a, b, c } = job else {
            return Vec::new();
        };
        let Self { n, half, large, fb } = *self;
        let lp_score = 4 * (large.ilog2() + 1) as u16;
        let mut rows = Vec::new();
        scores.fill(0);
        score_odd(scores, a, b, c, fb, half);
        let x0 = -(half as i128);
        let mut value = a as i128 * x0 * x0 + b as i128 * x0 + c;
        let mut dy = a as i128 * (2 * x0 + 1) + b as i128;
        for (i, &score) in scores.iter().enumerate() {
            let y = value;
            value += dy;
            dy += 2 * a as i128;
            if y == 0 {
                continue;
            }
            let abs = y.unsigned_abs();
            let twos = abs.trailing_zeros();
            let mut rem = abs >> twos;
            if 4 * (rem.ilog2() as u16) > score + lp_score + 8 {
                continue;
            }
            let mut factors = Vec::new();
            let mut parity = 0u128;
            if y < 0 {
                factors.push(0);
                parity ^= 1;
            }
            for _ in 0..twos {
                factors.push(1);
            }
            parity ^= ((twos % 2) as u128) << 1;
            for (j, p) in fb.iter().enumerate().skip(1) {
                if rem == 1 {
                    break;
                }
                let modulus = p.p as u128;
                while rem % modulus == 0 {
                    rem /= modulus;
                    factors.push(j + 1);
                    parity ^= 1u128 << (j + 1);
                }
            }
            if rem > large as u128 {
                continue;
            }
            let x = i as i128 - half as i128;
            let r = Relation {
                y: (2 * a as i128 * x + b as i128).unsigned_abs() % n,
                square: 2 * q as u128,
                factors,
                parity,
            };

            rows.push((rem, r));
        }
        rows
    }
}

struct Collector {
    partial: HashMap<u64, Relation>,
    matrix: Matrix,
}

impl Collector {
    fn add(&mut self, n: u128, fb: &[BasePrime], rem: u128, mut r: Relation) -> Option<u128> {
        if rem != 1 {
            let s = rem.isqrt();
            if s * s == rem {
                r.square *= s;
            } else if let Some(prev) = self.partial.remove(&(rem as u64)) {
                r.y = mul_mod(r.y, prev.y, n);
                r.square = mul_mod(mul_mod(r.square, prev.square, n), rem, n);
                r.factors.extend(prev.factors);
                r.parity ^= prev.parity;
            } else {
                self.partial.insert(rem as u64, r);
                return None;
            }
        }
        if let Some(d) = self.matrix.add(r, fb, n) {
            return Some(d);
        }

        None
    }
    fn accept(&mut self, sieve: &Sieve, job: Job, rows: Vec<(u128, Relation)>) -> Option<u128> {
        if let Job::Factor(d) = job {
            return Some(d);
        }
        rows.into_iter()
            .find_map(|(rem, r)| self.add(sieve.n, sieve.fb, rem, r))
    }
}

fn poly<const COUNT: bool>(n: u128, k: u64, workers: usize, work: &mut Work) -> Option<u128> {
    let bits = n.ilog2() + 1;
    let half = if bits < 84 {
        512usize
    } else if bits < 96 {
        768
    } else {
        1024
    };
    let len = (34 + (bits.saturating_sub(72) as usize) * 9 / 4).min(116);
    let kn = n * k as u128;
    let fb = base(kn, len);
    for p in &fb {
        if p.root == 0 && n % p.p as u128 == 0 {
            return Some(p.p as u128);
        }
    }
    let maxp = fb.last().unwrap().p;
    let large = maxp * maxp;
    let mut q = (kn.isqrt() / (2 * half) as u128).isqrt() as u64;
    q = q.max(maxp + 1) | 1;

    let sieve = Sieve {
        n,
        half,
        large,
        fb: &fb,
    };
    let mut collector = Collector {
        partial: HashMap::new(),
        matrix: Matrix {
            pivots: vec![None; fb.len() + 1],
            saved: Vec::new(),
        },
    };
    let mut scores = vec![0u16; 2 * half];
    let limit = 2048;
    if workers == 1 {
        for _ in 0..limit {
            let job = next_job(kn, n, &mut q);
            if COUNT {
                work.scheduled += 1;
                work.consumed += 1;
            }
            let rows = sieve.collect(job, &mut scores);
            if let Some(d) = collector.accept(&sieve, job, rows) {
                return Some(d);
            }
        }
        return None;
    }
    // The calling thread handles the first polynomial of each batch. The other
    // workers each own a score buffer. Merge all rows in original polynomial order.
    std::thread::scope(|scope| {
        let mut senders = Vec::new();
        let mut receivers = Vec::new();
        let shared = &sieve;
        for _ in 1..workers {
            let (send, receive) = std::sync::mpsc::channel::<Job>();
            let (output, input) = std::sync::mpsc::channel();
            senders.push(send);
            receivers.push(input);
            scope.spawn(move || {
                let mut scores = vec![0u16; 2 * shared.half];
                while let Ok(job) = receive.recv() {
                    if output.send(shared.collect(job, &mut scores)).is_err() {
                        break;
                    }
                }
            });
        }
        for offset in (0..limit).step_by(workers) {
            let count = (limit - offset).min(workers);
            if COUNT {
                work.scheduled += count;
                work.consumed += 1;
            }
            let jobs: Vec<_> = (0..count).map(|_| next_job(kn, n, &mut q)).collect();
            for (&job, sender) in jobs[1..].iter().zip(&senders) {
                sender.send(job).unwrap();
            }
            let rows = sieve.collect(jobs[0], &mut scores);
            if let Some(d) = collector.accept(&sieve, jobs[0], rows) {
                return Some(d);
            }
            for (&job, receiver) in jobs[1..].iter().zip(&receivers) {
                if COUNT {
                    work.consumed += 1;
                }
                let rows = receiver.recv().unwrap();
                if let Some(d) = collector.accept(&sieve, job, rows) {
                    return Some(d);
                }
            }
        }
        None
    })
}

/// Return a verified proper divisor in the scalar benchmark's supported size range.
/// Exhausted multiplier attempts are reported as None to the caller.
pub fn split(n: u128) -> Option<u128> {
    split_parallel(n, 1)
}

/// Share one number's consecutive MPQS polynomials among up to 32 total threads.
/// Independent score arrays feed the same ordered relation collector as the scalar path.
pub fn split_parallel(n: u128, workers: usize) -> Option<u128> {
    run::<false>(n, workers, &mut Work::default())
}

#[derive(Default, Debug)]
pub struct Work {
    pub scheduled: usize,
    pub consumed: usize,
}

/// Audited copy of the same operation. Includes speculative polynomials in the
/// last parallel batch. The default time-measurement entry points omit counters.
#[allow(dead_code)]
pub fn split_counted(n: u128, workers: usize) -> (Option<u128>, Work) {
    let mut work = Work::default();
    let divisor = run::<true>(n, workers, &mut work);
    (divisor, work)
}

fn run<const COUNT: bool>(n: u128, workers: usize, work: &mut Work) -> Option<u128> {
    let workers = workers.clamp(1, 32);
    if n < 4 || n >= (1u128 << 105) {
        return None;
    }
    if n % 2 == 0 {
        return Some(2);
    }
    let root = n.isqrt();
    if root * root == n {
        return Some(root);
    }
    for p in [
        3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89,
        97, 101, 103, 107, 109, 113, 127,
    ] {
        if n % p == 0 {
            return (p < n).then_some(p);
        }
    }
    if n < 1u128 << 32 {
        for d in (129..=root).step_by(2) {
            if n % d == 0 {
                return Some(d);
            }
        }
        return None;
    }
    for k in multipliers(n).into_iter().take(3) {
        if let Some(d) = poly::<COUNT>(n, k, workers, work) {
            assert!(d > 1 && d < n && n % d == 0);
            return Some(d);
        }
    }
    None
}
