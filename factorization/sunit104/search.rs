// Fixed-budget experiment on positive, synthetic semiprimes of at most 128 bits.
use std::collections::{HashMap, HashSet};
use std::ffi::{c_char, c_void, CStr, CString};
use std::io::{self, BufRead};
use std::time::Instant;

const D: usize = 12;
const C: usize = D + 1;
const P: usize = 31;
const GENERATORS: [u32; D] = [3, 2, 5, 7, 11, 13, 19, 23, 29, 31, 37, 41];
const PRIMES: [u32; P] = [
    2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97,
    101, 103, 107, 109, 113, 127,
];
type Exponents = [i32; D];

extern "C" {
    fn sunit_log(hex: *const c_char, shift: u32, result: *mut u64);
    fn sunit_reduce(dim: u32, left: *const i64, last: *const u64, out: *mut i64) -> i32;
    fn sunit_context(hex: *const c_char) -> *mut c_void;
    fn sunit_free(context: *mut c_void);
    fn sunit_relation(
        context: *mut c_void,
        primes: *const u32,
        count: u32,
        exps: *const i32,
        modulus: u32,
        diff: *mut i32,
        negative: *mut i32,
        bits: *mut u32,
    ) -> i32;
    fn sunit_split(
        context: *mut c_void,
        primes: *const u32,
        count: u32,
        even: *const i64,
        hex: *mut c_char,
    ) -> i32;
    fn n_is_prime(p: u64) -> i32;
    fn sunit_reference(n: *const c_char, hex: *mut c_char) -> i32;
}

fn scaled_log(hex: &CStr, shift: u32) -> i128 {
    let mut words = [0; 2];
    unsafe { sunit_log(hex.as_ptr(), shift, words.as_mut_ptr()) };
    let value = i128::from(words[0]) | (i128::from(words[1]) << 64);
    assert!(value > 0);
    value
}

fn discrete_log(residue: u32) -> i32 {
    let mut power = 1;
    for index in 0..16 {
        if power == residue {
            return if index >= 8 { index - 16 } else { index };
        }
        power = power * 3 % 17;
    }
    panic!("residue outside the unit group")
}

struct Plan {
    weights: [i64; D],
    rows: [[i64; C]; D],
    steps: [Exponents; D],
    orthogonal: [[f64; C]; D],
    norms: [f64; D],
}

fn dot(a: &[f64; C], b: &[f64; C]) -> f64 {
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}

impl Plan {
    fn new(index: u64, forced: bool, logs: &[i128; D]) -> Self {
        let mut weights: [i64; D] = std::array::from_fn(|j| 1 + j as i64 / 2);
        let mut state = 0x6474e483c12c6ab7u64 ^ index;
        for j in (1..D).rev() {
            state = state.wrapping_mul(6364136223846793005).wrapping_add(1);
            weights.swap(j, ((state >> 32) as usize) % (j + 1));
        }
        let mut left = [[0i64; D]; D];
        let mut last = [[0u64; 2]; D];
        for i in 0..D {
            let mut exponent = [0i64; D];
            exponent[i] = 1;
            if forced {
                exponent[0] = if i == 0 {
                    16
                } else {
                    -i64::from(discrete_log(GENERATORS[i] % 17))
                };
            }
            let mut value = 0i128;
            for j in 0..D {
                left[i][j] = weights[j] * exponent[j];
                value += i128::from(exponent[j]) * logs[j];
            }
            last[i] = [value as u64, (value >> 64) as u64];
        }
        let mut rows = [[0i64; C]; D];
        let success = unsafe {
            sunit_reduce(
                D as u32,
                left.as_ptr().cast(),
                last.as_ptr().cast(),
                rows.as_mut_ptr().cast(),
            )
        };
        assert_eq!(success, 1);
        let mut steps = [[0; D]; D];
        let mut orthogonal = [[0.0; C]; D];
        let mut norms = [0.0; D];
        for i in 0..D {
            let original = rows[i].map(|x| x as f64);
            let mut gs = original;
            for j in 0..i {
                let proj = dot(&original, &orthogonal[j]) / norms[j];
                for k in 0..C {
                    gs[k] -= proj * orthogonal[j][k];
                }
            }
            norms[i] = dot(&gs, &gs);
            assert!(norms[i].is_finite() && norms[i] > 0.0);
            orthogonal[i] = gs;
            for j in 0..D {
                assert_eq!(rows[i][j] % weights[j], 0);
                steps[i][j] = (rows[i][j] / weights[j]).try_into().unwrap();
            }
            let check: i128 = (0..D).map(|j| i128::from(steps[i][j]) * logs[j]).sum();
            assert_eq!(check, i128::from(rows[i][D]));
        }
        Self {
            weights,
            rows,
            steps,
            orthogonal,
            norms,
        }
    }

    fn center(&self, target: i128, anchor: i32, logs: &[i128; D]) -> Exponents {
        let last = target - i128::from(anchor) * logs[0];
        let mut digits = Vec::new();
        let mut value = last.unsigned_abs();
        loop {
            digits.push((value & 65535) as i128 * last.signum());
            value >>= 16;
            if value == 0 {
                break;
            }
        }
        // Keep the integer residual exact even when the original target exceeds 53 bits.
        let mut residual = [0i128; C];
        for (pos, digit) in digits.into_iter().enumerate().rev() {
            for x in &mut residual {
                *x *= 65536;
            }
            residual[D] += digit;
            if pos == 0 {
                residual[0] -= i128::from(anchor) * i128::from(self.weights[0]);
            }
            for i in (0..D).rev() {
                let proj = dot(&residual.map(|x| x as f64), &self.orthogonal[i]) / self.norms[i];
                assert!(proj.is_finite() && proj.abs() < (i64::MAX as f64));
                let multiple = proj.round() as i128;
                for j in 0..C {
                    residual[j] -= multiple * i128::from(self.rows[i][j]);
                }
            }
        }
        let e = std::array::from_fn(|i| {
            let w = i128::from(self.weights[i]);
            assert_eq!(residual[i] % w, 0);
            (-residual[i] / w).try_into().unwrap()
        });
        let vertical: i128 = (0..D).map(|i| i128::from(e[i]) * logs[i]).sum();
        assert_eq!(target - vertical, residual[D]);
        e
    }
}

struct Family {
    logs: [i128; D],
    plans: Vec<Plan>,
}

impl Family {
    fn new(bits: u32, forced: bool) -> Self {
        let logs =
            GENERATORS.map(|p| scaled_log(&CString::new(format!("{p:x}")).unwrap(), 3 * bits / 5));
        let plans = (0..4).map(|s| Plan::new(s, forced, &logs)).collect();
        Self { logs, plans }
    }
}

struct Context(*mut c_void);
impl Drop for Context {
    fn drop(&mut self) {
        unsafe { sunit_free(self.0) };
    }
}

#[derive(Default)]
struct Counts {
    tried: usize,
    smooth: usize,
    rank: usize,
    dependencies: usize,
    min_cofactor_bits: Option<u32>,
    factor: Option<u128>,
}

fn parse_factor(buffer: &[c_char]) -> u128 {
    let data = unsafe { CStr::from_ptr(buffer.as_ptr()) };
    u128::from_str_radix(data.to_str().unwrap(), 16).unwrap()
}

struct Collector {
    ctx: Context,
    forced_mod: u32,
    positions: [usize; D],
    seen: HashSet<Exponents>,
    pivots: [Option<(u32, [i64; P])>; 32],
    counts: Counts,
}

impl Collector {
    fn inspect(&mut self, e: Exponents) -> bool {
        if !self.seen.insert(e) {
            return false;
        }
        self.counts.tried += 1;
        let mut full = [0i32; P];
        for i in 0..D {
            full[self.positions[i]] = e[i];
        }
        let mut diff = [0i32; P];
        let (mut negative, mut bits) = (0, 0);
        let status = unsafe {
            sunit_relation(
                self.ctx.0,
                PRIMES.as_ptr(),
                P as u32,
                full.as_ptr(),
                self.forced_mod,
                diff.as_mut_ptr(),
                &mut negative,
                &mut bits,
            )
        };
        assert!(
            status >= 0,
            "relation arithmetic or forced congruence failed"
        );
        if bits > 0 {
            self.counts.min_cofactor_bits =
                Some(self.counts.min_cofactor_bits.map_or(bits, |b| b.min(bits)));
        }
        if status == 0 {
            return false;
        }
        self.counts.smooth += 1;
        let mut row = diff.map(i64::from);
        let mut mask = negative as u32;
        for (i, &v) in row.iter().enumerate() {
            mask |= ((v & 1) as u32) << (i + 1);
        }
        while mask != 0 {
            let column = mask.trailing_zeros() as usize;
            if let Some((previous, prev_row)) = &self.pivots[column] {
                mask ^= previous;
                for (value, &add) in row.iter_mut().zip(prev_row) {
                    *value = value.checked_add(add).unwrap();
                }
            } else {
                self.pivots[column] = Some((mask, row));
                self.counts.rank += 1;
                return false;
            }
        }
        self.counts.dependencies += 1;
        let mut buffer = [0; 40];
        let split = unsafe {
            sunit_split(
                self.ctx.0,
                PRIMES.as_ptr(),
                P as u32,
                row.as_ptr(),
                buffer.as_mut_ptr(),
            )
        };
        assert!(split >= 0);
        if split == 1 {
            self.counts.factor = Some(parse_factor(&buffer));
        }
        split == 1
    }
}

fn move_step(e: &Exponents, step: &Exponents, sign: i32) -> Exponents {
    std::array::from_fn(|j| e[j] + sign * step[j])
}

fn search(n: u128, hex: &CStr, family: &Family, forced: bool) -> Counts {
    // Known base factors can be returned immediately. Every benchmark input is coprime to the base.
    if let Some(p) = PRIMES.iter().copied().find(|&p| n % u128::from(p) == 0) {
        assert_ne!(u128::from(p), n, "expected a composite");
        return Counts {
            factor: Some(u128::from(p)),
            ..Counts::default()
        };
    }
    let bits = u128::BITS - n.leading_zeros();
    let target = scaled_log(hex, 3 * bits / 5);
    let anchor = if forced {
        discrete_log((n % 17) as u32)
    } else {
        0
    };
    let ctx = Context(unsafe { sunit_context(hex.as_ptr()) });
    assert!(!ctx.0.is_null());
    let mut col = Collector {
        ctx,
        forced_mod: if forced { 17 } else { 1 },
        positions: GENERATORS.map(|p| PRIMES.binary_search(&p).unwrap()),
        seen: HashSet::new(),
        pivots: [None; 32],
        counts: Counts::default(),
    };
    'plans: for plan in &family.plans {
        let center = plan.center(target, anchor, &family.logs);
        if col.inspect(center) {
            break;
        }
        for step in &plan.steps {
            for sign in [-1, 1] {
                if col.inspect(move_step(&center, step, sign)) {
                    break 'plans;
                }
            }
        }
        for i in 0..D {
            for j in 0..i {
                for si in [-1, 1] {
                    let e = move_step(&center, &plan.steps[i], si);
                    for sj in [-1, 1] {
                        if col.inspect(move_step(&e, &plan.steps[j], sj)) {
                            break 'plans;
                        }
                    }
                }
            }
        }
    }
    col.counts
}

fn main() {
    let arg = std::env::args()
        .nth(1)
        .expect("usage: search baseline|ordinary|forced");
    assert!(["baseline", "ordinary", "forced"].contains(&arg.as_str()));
    let forced = arg == "forced";
    let mut cache = HashMap::<u32, Family>::new();
    println!("n_hex\tbits\tarm\ttried\tsmooth\trank\tdependencies\tmin_cofactor_bits\tnative\tp_hex\tq_hex\tsetup_ns\tsearch_ns\tservice_ns");
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let hex = CString::new(line.trim()).unwrap();
        let n = u128::from_str_radix(hex.to_str().unwrap(), 16).unwrap();
        let bits = u128::BITS - n.leading_zeros();
        let begin = Instant::now();
        let mut setup_ns = 0;
        let mut search_ns = 0;
        let mut result = Counts::default();
        if arg != "baseline" {
            let family = cache.entry(bits).or_insert_with(|| {
                let start = Instant::now();
                let family = Family::new(bits, forced);
                setup_ns = start.elapsed().as_nanos();
                family
            });
            let start = Instant::now();
            result = search(n, &hex, family, forced);
            search_ns = start.elapsed().as_nanos();
        }
        let native = result.factor.is_some();
        let factor = result.factor.unwrap_or_else(|| {
            let mut buffer = [0; 40];
            let code = unsafe { sunit_reference(hex.as_ptr(), buffer.as_mut_ptr()) };
            assert_eq!(code, 1, "reference failed at {n:x}");
            parse_factor(&buffer)
        });
        assert!(factor > 1 && factor < n && n % factor == 0);
        let quotient = n / factor;
        let (p, q) = (factor.min(quotient), factor.max(quotient));
        if native {
            // The reference certifies both word primes in its native call.
            let (a, b) = (u64::try_from(p).unwrap(), u64::try_from(q).unwrap());
            assert!(a != b && unsafe { n_is_prime(a) != 0 && n_is_prime(b) != 0 });
        }
        let time = begin.elapsed().as_nanos();
        println!("{n:x}\t{bits}\t{arg}\t{}\t{}\t{}\t{}\t{}\t{}\t{p:x}\t{q:x}\t{setup_ns}\t{search_ns}\t{time}",
            result.tried, result.smooth, result.rank, result.dependencies,
            result.min_cofactor_bits.unwrap_or(0), u8::from(native));
    }
}
