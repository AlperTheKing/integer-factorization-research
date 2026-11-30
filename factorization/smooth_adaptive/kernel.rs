//! Scalar bounded valuations on positive GMP integers; 2 is handled separately.
mod interval;
use interval::Interval;
use std::ffi::{c_int, c_ulong, c_void};
use std::mem::MaybeUninit;
use std::slice;
use std::sync::{mpsc, Arc};
use std::thread;

const COUNT: usize = 168;
const TABLE_BITS: u64 = (1u64 << 57) - 1;
const FAST_LIMBS: usize = 64;

#[repr(C)]
pub struct Mpz {
    alloc: c_int,
    size: c_int,
    limbs: *mut u64,
}
#[link(name = "gmp")]
unsafe extern "C" {
    fn __gmpz_init(x: *mut Mpz);
    fn __gmpz_clear(x: *mut Mpz);
    fn __gmpz_set(x: *mut Mpz, y: *const Mpz);
    fn __gmpz_set_ui(x: *mut Mpz, y: c_ulong);
    fn __gmpz_gcd(x: *mut Mpz, y: *const Mpz, z: *const Mpz);
    fn __gmpz_divexact(x: *mut Mpz, y: *const Mpz, z: *const Mpz);
    fn __gmpz_mul_ui(x: *mut Mpz, y: *const Mpz, z: c_ulong);
    fn __gmpz_mul(x: *mut Mpz, y: *const Mpz, z: *const Mpz);
    fn __gmpz_divexact_ui(x: *mut Mpz, y: *const Mpz, z: c_ulong);
    fn __gmpz_remove(x: *mut Mpz, y: *const Mpz, z: *const Mpz) -> c_ulong;
    fn __gmpz_scan1(x: *const Mpz, from: c_ulong) -> c_ulong;
    fn __gmpz_tdiv_q_2exp(x: *mut Mpz, y: *const Mpz, b: c_ulong);
    fn __gmpz_fdiv_ui(x: *const Mpz, m: c_ulong) -> c_ulong;
    fn __gmpz_ui_pow_ui(x: *mut Mpz, p: c_ulong, e: c_ulong);
    fn __gmpz_import(
        x: *mut Mpz,
        n: usize,
        order: c_int,
        size: usize,
        endian: c_int,
        nails: usize,
        src: *const c_void,
    );
}
#[link(name = "sa_ref")]
unsafe extern "C" {
    fn sa_ref_new(kind: u32) -> *mut c_void;
    fn sa_ref_free(state: *mut c_void);
    fn sa_ref_extract(
        state: *mut c_void,
        n: *const Mpz,
        e: *mut u32,
        r: *mut Mpz,
        cap: u32,
    ) -> c_int;
}

struct Z(Mpz);
// GMP owns the allocation. This wrapper is move-only and thread-local unless immutably shared.
unsafe impl Send for Z {}
unsafe impl Sync for Z {}
impl Z {
    fn new() -> Self {
        let mut x = MaybeUninit::uninit();
        unsafe {
            __gmpz_init(x.as_mut_ptr());
            Self(x.assume_init())
        }
    }
    fn p(&self) -> *const Mpz {
        &self.0
    }
    fn m(&mut self) -> *mut Mpz {
        &mut self.0
    }
    fn set(&mut self, b: u64) {
        unsafe { __gmpz_set_ui(self.m(), b) }
    }
    fn copy(&mut self, x: *const Mpz) {
        unsafe { __gmpz_set(self.m(), x) }
    }
    fn multiply(&mut self, b: u64) {
        unsafe { __gmpz_mul_ui(self.m(), self.p(), b) }
    }
    fn quo(&mut self, b: u64) {
        unsafe { __gmpz_divexact_ui(self.m(), self.p(), b) }
    }
    fn from_wide(&mut self, x: u128) {
        if x <= u64::MAX as u128 {
            self.set(x as u64);
        } else {
            let words = [x as u64, (x >> 64) as u64];
            unsafe { __gmpz_import(self.m(), 2, -1, 8, 0, 0, words.as_ptr().cast()) }
        }
    }
}
impl Drop for Z {
    fn drop(&mut self) {
        unsafe { __gmpz_clear(self.m()) }
    }
}

fn limbs(x: &Mpz) -> &[u64] {
    if x.size == 0 {
        &[]
    } else {
        unsafe { slice::from_raw_parts(x.limbs, x.size.unsigned_abs() as usize) }
    }
}
fn nbits(x: &Mpz) -> usize {
    let words = limbs(x);
    words.last().map_or(0, |v| {
        (words.len() - 1) * 64 + (64 - v.leading_zeros() as usize)
    })
}
fn inv_word(p: u64) -> u64 {
    let mut x = 1u64;
    for _ in 0..6 {
        x = x.wrapping_mul(2u64.wrapping_sub(p.wrapping_mul(x)));
    }
    x
}

// Multiplication by 2^-64 modulo an odd modulus preserves all capped valuations.
struct Scale {
    value: u64,
    neg_inverse: u64,
    weights: [u64; FAST_LIMBS],
}
impl Scale {
    fn new(value: u64) -> Self {
        let mut w = [1; FAST_LIMBS];
        for j in 1..w.len() {
            w[j] = ((u128::from(w[j - 1]) << 64) % u128::from(value)) as u64;
        }
        Self {
            value,
            neg_inverse: inv_word(value).wrapping_neg(),
            weights: w,
        }
    }
    fn sample(&self, n: &Mpz) -> u64 {
        let w = limbs(n);
        if w.len() == 1 {
            return w[0];
        }
        if w.len() > FAST_LIMBS {
            return unsafe { __gmpz_fdiv_ui(n, self.value) };
        }
        let mut sum = u128::from(w[0]);
        for (&limb, &weight) in w[1..].iter().zip(&self.weights[1..]) {
            sum += u128::from(limb) * u128::from(weight);
        }
        let lo = sum as u64;
        let u = lo.wrapping_mul(self.neg_inverse);
        (sum >> 64) as u64
            + ((u128::from(u) * u128::from(self.value)) >> 64) as u64
            + u64::from(lo != 0)
    }
}
struct Prime {
    p: u64,
    inv: u64,
    limit: u64,
    log_lower: u32,
    power: Option<Box<Scale>>,
    cap: u32,
    big: Z,
}
struct Block {
    start: usize,
    end: usize,
    scale: Scale,
}
struct Section {
    start: usize,
    end: usize,
    initial: Vec<Block>,
    squared: Vec<Block>,
    primorial: Z,
}
struct Plan {
    primes: Vec<Prime>,
    sections: Vec<Section>,
}
impl Section {
    fn blocks(primes: &[Prime], start: usize, end: usize, cap: u32) -> Vec<Block> {
        let mut result = Vec::new();
        let mut i = start;
        while i < end {
            let begin = i;
            let mut v = 1;
            while i < end {
                let f = primes[i].p.pow(cap);
                if v > TABLE_BITS / f {
                    break;
                }
                v *= f;
                i += 1;
            }
            result.push(Block {
                start: begin,
                end: i,
                scale: Scale::new(v),
            });
        }
        result
    }
    fn new(primes: &[Prime], start: usize, end: usize, method: u32) -> Self {
        let mut primorial = Z::new();
        primorial.set(1);
        if method == 0 {
            for p in &primes[start..end] {
                primorial.multiply(p.p)
            }
        }
        Self {
            start,
            end,
            initial: if method <= 2 {
                Self::blocks(primes, start, end, 1)
            } else {
                Vec::new()
            },
            squared: if method >= 3 {
                Self::blocks(primes, start, end, 2)
            } else {
                Vec::new()
            },
            primorial,
        }
    }
}
impl Plan {
    fn new(method: u32) -> Self {
        let mut primes = Vec::with_capacity(COUNT);
        let mut power = Z::new();
        for p in 2..=997u64 {
            if (2..).take_while(|j| j * j <= p).any(|j| p % j == 0) {
                continue;
            }
            let mut v = p;
            let mut cap = 1;
            while v <= TABLE_BITS / p {
                v *= p;
                cap += 1
            }
            let mut big = Z::new();
            big.set(p);
            let log_lower = if method >= 3 {
                unsafe {
                    __gmpz_ui_pow_ui(power.m(), p, 256);
                }
                (nbits(&power.0) - 1) as u32
            } else {
                0
            };
            primes.push(Prime {
                p,
                inv: inv_word(p),
                limit: u64::MAX / p,
                log_lower,
                power: (method >= 3 && p != 2).then(|| Box::new(Scale::new(v))),
                cap,
                big,
            });
        }
        assert_eq!(primes.len(), COUNT);
        let sections = vec![
            Section::new(&primes, 1, COUNT, method),
            Section::new(&primes, 1, 84, method),
            Section::new(&primes, 84, COUNT, method),
        ];
        Self { primes, sections }
    }
}

fn valuation(mut word: u64, p: &Prime, cap: u32) -> u32 {
    let mut e = 0;
    while e < cap {
        let q = word.wrapping_mul(p.inv);
        if q > p.limit {
            break;
        }
        word = q;
        e += 1;
    }
    e
}

fn word_finish(mut n: u64, primes: &[Prime], exp: &mut [u32]) -> u64 {
    for (p, e) in primes.iter().zip(exp) {
        if n == 1 {
            break;
        }
        loop {
            let q = n.wrapping_mul(p.inv);
            if q > p.limit {
                break;
            }
            n = q;
            *e += 1;
        }
    }
    n
}

struct Workspace {
    paths: [u64; 3],
    rem: Z,
    scratch: Z,
    product: Z,
}
impl Workspace {
    fn new() -> Self {
        Self {
            paths: [0; 3],
            rem: Z::new(),
            scratch: Z::new(),
            product: Z::new(),
        }
    }
    fn direct(&mut self, sec: &Section, primes: &[Prime], odd: &Mpz, exp: &mut [u32]) -> bool {
        self.rem.copy(odd);
        unsafe {
            __gmpz_gcd(self.scratch.m(), odd, sec.primorial.p());
        }
        if nbits(&self.scratch.0) == 1 {
            return true;
        }
        for b in &sec.initial {
            let w = b.scale.sample(&self.scratch.0);
            for i in b.start..b.end {
                let p = &primes[i];
                if w.wrapping_mul(p.inv) <= p.limit {
                    let e = unsafe { __gmpz_remove(self.rem.m(), self.rem.p(), p.big.p()) };
                    let Ok(e) = u32::try_from(e) else {
                        return false;
                    };
                    exp[i] = e;
                }
            }
        }
        true
    }

    // First extract the observed support in a word of distinct primes. Then
    // repartition only hits into products whose squares fit in a word. Each
    // subgroup spends the remaining bits on equal higher multiplicities.
    fn packed(&mut self, sec: &Section, primes: &[Prime], odd: &Mpz, exp: &mut [u32]) -> bool {
        self.rem.copy(odd);
        for b in &sec.initial {
            if self.rem.0.size == 1 {
                let r = word_finish(
                    limbs(&self.rem.0)[0],
                    &primes[b.start..sec.end],
                    &mut exp[b.start..sec.end],
                );
                self.rem.set(r);
                break;
            }
            let sample = b.scale.sample(&self.rem.0);
            let mut active = [0usize; 16];
            let mut count = 0;
            for i in b.start..b.end {
                let p = &primes[i];
                if sample.wrapping_mul(p.inv) <= p.limit {
                    active[count] = i;
                    count += 1
                }
            }
            let mut start = 0;
            while start < count {
                let mut s = 1;
                let mut j = start;
                while j < count && s <= (u32::MAX as u64) / primes[active[j]].p {
                    s *= primes[active[j]].p;
                    j += 1;
                }
                if j == start + 1 {
                    let i = active[start];
                    let p = &primes[i];
                    let e = unsafe { __gmpz_remove(self.rem.m(), self.rem.p(), p.big.p()) };
                    let Ok(e) = u32::try_from(e) else {
                        return false;
                    };
                    exp[i] = e;
                } else {
                    let mut cap = 2;
                    let mut m = s * s;
                    while m <= u64::MAX / s {
                        m *= s;
                        cap += 1;
                    }
                    let w = unsafe { __gmpz_fdiv_ui(self.rem.p(), m) };
                    let mut divisor = 1;
                    for &i in &active[start..j] {
                        let p = &primes[i];
                        let e = valuation(w, p, cap);
                        if e == cap {
                            let full =
                                unsafe { __gmpz_remove(self.rem.m(), self.rem.p(), p.big.p()) };
                            let Ok(full) = u32::try_from(full) else {
                                return false;
                            };
                            exp[i] = full;
                        } else {
                            exp[i] = e;
                            divisor *= p.p.pow(e);
                        }
                    }
                    if divisor > 1 {
                        self.rem.quo(divisor)
                    }
                }
                start = j;
            }
        }
        true
    }
}

impl Workspace {
    fn certified(
        &mut self,
        sec: &Section,
        primes: &[Prime],
        odd: &Mpz,
        exp: &mut [u32],
        use_interval: bool,
    ) -> bool {
        let words = limbs(odd);
        if words.len() == 1 {
            self.paths[0] += 1;
            self.rem.set(word_finish(
                words[0],
                &primes[sec.start..sec.end],
                &mut exp[sec.start..sec.end],
            ));
            return true;
        }
        let target = ((nbits(odd) - 64) as u64) * 256;
        let mut score = 0u64;
        let mut inverse = 1u64;
        let mut interval = Interval::new();
        for block in &sec.squared {
            let r = block.scale.sample(odd);
            for i in block.start..block.end {
                let p = &primes[i];
                let q1 = r.wrapping_mul(p.inv);
                if q1 > p.limit {
                    continue;
                }
                let mut e = 1;
                if q1.wrapping_mul(p.inv) <= p.limit {
                    let s = p.power.as_ref().unwrap().sample(odd);
                    e = valuation(s, p, p.cap);
                    if e == p.cap {
                        let full = unsafe { __gmpz_remove(self.scratch.m(), odd, p.big.p()) };
                        let Ok(full) = u32::try_from(full) else {
                            return false;
                        };
                        e = full;
                    }
                }
                exp[i] = e;
                inverse = inverse.wrapping_mul(p.inv.wrapping_pow(e));
                score += u64::from(p.log_lower) * u64::from(e);
                if use_interval {
                    let mut left = e;
                    while left >= p.cap {
                        interval.push(p.power.as_ref().unwrap().value);
                        left -= p.cap;
                    }
                    if left > 0 {
                        interval.push(p.p.pow(left));
                    }
                }
            }
            if score >= target {
                self.paths[0] += 1;
                let r = words[0].wrapping_mul(inverse);
                let rest =
                    word_finish(r, &primes[block.end..sec.end], &mut exp[block.end..sec.end]);
                self.rem.set(rest);
                return true;
            }
        }
        if use_interval {
            if let Some(q) = interval.recover(words, words[0].wrapping_mul(inverse)) {
                self.paths[1] += 1;
                self.rem.from_wide(q);
                return true;
            }
        }
        // Full support has now been scanned; a cofactor of any width is legal.
        // Pack exact prime powers before resorting to multiprecision multiplication.
        self.paths[2] += 1;
        self.product.set(1);
        let mut packed = 1;
        for i in sec.start..sec.end {
            let e = exp[i];
            if e == 0 {
                continue;
            }
            let p = &primes[i];
            if e > p.cap {
                unsafe {
                    __gmpz_ui_pow_ui(self.scratch.m(), p.p, u64::from(e));
                    __gmpz_mul(self.product.m(), self.product.p(), self.scratch.p());
                }
            } else {
                let v = p.p.pow(e);
                if packed > u64::MAX / v {
                    self.product.multiply(packed);
                    packed = 1;
                }
                packed *= v;
            }
        }
        if packed != 1 {
            self.product.multiply(packed)
        }
        unsafe {
            __gmpz_divexact(self.rem.m(), odd, self.product.p());
        }
        true
    }
    fn work(
        &mut self,
        method: u32,
        plan: &Plan,
        section: usize,
        odd: &Mpz,
        exp: &mut [u32],
    ) -> bool {
        let sec = &plan.sections[section];
        match method {
            0 => self.direct(sec, &plan.primes, odd, exp),
            1 => self.packed(sec, &plan.primes, odd, exp),
            3 | 4 => self.certified(sec, &plan.primes, odd, exp, method == 4),
            _ => false,
        }
    }
}

// The numeric witness for this choice consists only of the input's own residues.
// One third of the fixed squarefree word blocks forms a deterministic probe.
fn choose_carry(plan: &Plan, n: &Mpz) -> bool {
    if nbits(n) < 640 {
        return false;
    }
    let mut hits = 0;
    let mut repeated = 0;
    for b in plan.sections[0].initial.iter().skip(1).step_by(3) {
        let w = b.scale.sample(n);
        for p in &plan.primes[b.start..b.end] {
            if w.wrapping_mul(p.inv) <= p.limit {
                hits += 1;
                if hits > 6 {
                    return false;
                }
                if unsafe { __gmpz_fdiv_ui(n, p.p.pow(3)) } == 0 {
                    repeated += 1
                }
            }
        }
    }
    hits > 0 && 2 * repeated >= hits
}

struct Job {
    input: usize,
    exp: usize,
    residual: usize,
}
struct Worker {
    jobs: mpsc::SyncSender<Option<Job>>,
    done: mpsc::Receiver<bool>,
    join: Option<thread::JoinHandle<()>>,
}
impl Worker {
    fn new(plan: Arc<Plan>, method: u32) -> Option<Self> {
        let (jobs, rx) = mpsc::sync_channel::<Option<Job>>(0);
        let (tx, done) = mpsc::sync_channel(0);
        let join = thread::Builder::new()
            .spawn(move || {
                let mut work = Workspace::new();
                while let Ok(Some(job)) = rx.recv() {
                    // The controlling thread waits for done before mutating input or
                    // consuming this private output. Each worker owns its exponent buffer.
                    let input = unsafe { &*(job.input as *const Mpz) };
                    let exp = unsafe { slice::from_raw_parts_mut(job.exp as *mut u32, COUNT) };
                    let ok = work.work(method, &plan, 2, input, exp);
                    if ok {
                        unsafe { __gmpz_set(job.residual as *mut Mpz, work.rem.p()) }
                    }
                    if tx.send(ok).is_err() {
                        break;
                    }
                }
            })
            .ok()?;
        Some(Self {
            jobs,
            done,
            join: Some(join),
        })
    }
}
impl Drop for Worker {
    fn drop(&mut self) {
        let _ = self.jobs.send(None);
        if let Some(h) = self.join.take() {
            let _ = h.join();
        }
    }
}

struct Context {
    method: u32,
    routes: [u64; 2],
    plan: Arc<Plan>,
    odd: Z,
    work: Workspace,
    worker: Option<Worker>,
    other_residual: Z,
    other_exp: Box<[u32; COUNT]>,
    refs: [*mut c_void; 2],
}
impl Context {
    fn new(method: u32) -> Option<Self> {
        if method > 4 {
            return None;
        }
        let mut refs = [std::ptr::null_mut(); 2];
        if method == 2 {
            refs[0] = unsafe { sa_ref_new(10) };
            refs[1] = unsafe { sa_ref_new(11) };
            if refs.iter().any(|p| p.is_null()) {
                for p in refs {
                    if !p.is_null() {
                        unsafe { sa_ref_free(p) }
                    }
                }
                return None;
            }
        }
        Some(Self {
            method,
            routes: [0; 2],
            plan: Arc::new(Plan::new(method)),
            odd: Z::new(),
            work: Workspace::new(),
            worker: None,
            other_residual: Z::new(),
            other_exp: Box::new([0; COUNT]),
            refs,
        })
    }
    fn extract(&mut self, n: *const Mpz, exp: &mut [u32], residual: *mut Mpz, cap: u32) -> bool {
        if self.method == 2 {
            let use_carry = choose_carry(&self.plan, unsafe { &*n }) as usize;
            self.routes[use_carry] += 1;
            if n == residual {
                self.odd.copy(n);
                return unsafe {
                    sa_ref_extract(
                        self.refs[use_carry],
                        self.odd.p(),
                        exp.as_mut_ptr(),
                        residual,
                        cap,
                    )
                } == 1;
            }
            return unsafe {
                sa_ref_extract(self.refs[use_carry], n, exp.as_mut_ptr(), residual, cap)
            } == 1;
        }
        exp.fill(0);
        let twos = unsafe { __gmpz_scan1(n, 0) };
        let Ok(twos32) = u32::try_from(twos) else {
            return false;
        };
        exp[0] = twos32;
        unsafe { __gmpz_tdiv_q_2exp(self.odd.m(), n, twos) };
        if cap == 1 || nbits(&self.odd.0) <= 64 {
            if !self.work.work(self.method, &self.plan, 0, &self.odd.0, exp) {
                return false;
            }
            unsafe {
                __gmpz_set(residual, self.work.rem.p());
            }
        } else {
            if self.worker.is_none() {
                self.worker = Worker::new(Arc::clone(&self.plan), self.method);
            }
            let Some(worker) = self.worker.as_ref() else {
                return false;
            };
            self.other_exp.fill(0);
            let job = Job {
                input: self.odd.p() as usize,
                exp: self.other_exp.as_mut_ptr() as usize,
                residual: self.other_residual.m() as usize,
            };
            if worker.jobs.send(Some(job)).is_err() {
                return false;
            }
            let ok = self.work.work(self.method, &self.plan, 1, &self.odd.0, exp);
            if worker.done.recv() != Ok(true) || !ok {
                return false;
            }
            exp[84..].copy_from_slice(&self.other_exp[84..]);
            // Each half stripped only its own prime set from the same odd input.
            unsafe {
                __gmpz_divexact(self.work.product.m(), self.odd.p(), self.work.rem.p());
                __gmpz_divexact(residual, self.other_residual.p(), self.work.product.p());
            }
        }
        true
    }
}
impl Drop for Context {
    fn drop(&mut self) {
        self.worker.take();
        for &p in &self.refs {
            if !p.is_null() {
                unsafe {
                    sa_ref_free(p);
                }
            }
        }
    }
}

#[no_mangle]
pub extern "C" fn sa_new(method: u32) -> *mut c_void {
    Context::new(method).map_or(std::ptr::null_mut(), |s| Box::into_raw(Box::new(s)).cast())
}
#[no_mangle]
pub unsafe extern "C" fn sa_free(ctx: *mut c_void) {
    if !ctx.is_null() {
        unsafe {
            drop(Box::from_raw(ctx.cast::<Context>()));
        }
    }
}
#[no_mangle]
pub unsafe extern "C" fn sa_extract(
    ctx: *mut c_void,
    n: *const Mpz,
    exp: *mut u32,
    residual: *mut Mpz,
    workers: u32,
) -> c_int {
    if ctx.is_null()
        || n.is_null()
        || exp.is_null()
        || residual.is_null()
        || !matches!(workers, 1 | 2)
    {
        return 0;
    }
    if unsafe { (*n).size } <= 0 {
        return 0;
    }
    // Work in initialized Rust-owned memory. The caller may provide uninitialized exponent slots.
    let mut result = [0; COUNT];
    let ok = unsafe { &mut *ctx.cast::<Context>() }.extract(n, &mut result, residual, workers);
    if ok {
        unsafe {
            std::ptr::copy_nonoverlapping(result.as_ptr(), exp, COUNT);
        }
    }
    i32::from(ok)
}

/// Serial diagnostics: low-word escapes, interval escapes, full-division finishes, square routes and carry routes.
#[no_mangle]
pub unsafe extern "C" fn sa_serial_stats(ctx: *const c_void, out: *mut u64) {
    if ctx.is_null() || out.is_null() {
        return;
    }
    let c = unsafe { &*ctx.cast::<Context>() };
    let v = [
        c.work.paths[0],
        c.work.paths[1],
        c.work.paths[2],
        c.routes[0],
        c.routes[1],
    ];
    unsafe {
        std::ptr::copy_nonoverlapping(v.as_ptr(), out, 5);
    }
}
