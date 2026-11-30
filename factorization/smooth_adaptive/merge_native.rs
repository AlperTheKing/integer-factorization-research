#[derive(Clone, Copy)]
struct Packet {
    score: u64,
    inverse: u64,
    interval: Interval,
}

impl Packet {
    fn one() -> Self {
        Self {
            score: 0,
            inverse: 1,
            interval: Interval::new(),
        }
    }
}

struct Parallel {
    plan: Arc<Plan>,
    odd: Z,
    work: Workspace,
    worker: Option<Worker>,
    right_exp: Box<[u32; COUNT]>,
    right: Packet,
    counts: [u64; 5],
}

impl Parallel {
    fn new() -> Self {
        Self {
            plan: Arc::new(Plan::new(4)),
            odd: Z::new(),
            work: Workspace::new(),
            worker: None,
            right_exp: Box::new([0; COUNT]),
            right: Packet::one(),
            counts: [0; 5],
        }
    }

    fn extract(&mut self, input: *const Mpz, exps: &mut [u32], out: *mut Mpz) -> bool {
        let twos = unsafe { __gmpz_scan1(input, 0) };
        let Ok(e2) = u32::try_from(twos) else {
            return false;
        };
        exps[0] = e2;
        unsafe {
            __gmpz_tdiv_q_2exp(self.odd.m(), input, twos);
        }
        let words = limbs(&self.odd.0);
        if words.len() == 1 {
            let q = word_finish(words[0], &self.plan.primes[1..], &mut exps[1..]);
            unsafe {
                __gmpz_set_ui(out, q);
            }
            self.counts[3] += 1;
            return true;
        }
        if self.worker.is_none() {
            self.worker = Worker::new(Arc::clone(&self.plan), 4);
        }
        let Some(worker) = self.worker.as_ref() else {
            return false;
        };
        self.right_exp.fill(0);
        let job = Job {
            input: self.odd.p() as usize,
            exp: self.right_exp.as_mut_ptr() as usize,
            residual: std::ptr::addr_of_mut!(self.right) as usize,
        };
        if worker.jobs.send(Some(job)).is_err() {
            return false;
        }
        let left = self
            .work
            .gather(&self.plan.sections[1], &self.plan.primes, &self.odd.0, exps);
        // recv must finish before exposing or mutating the shared input and right-hand buffer.
        if worker.done.recv() != Ok(true) {
            return false;
        }
        let Some(left) = left else {
            return false;
        };
        exps[84..].copy_from_slice(&self.right_exp[84..]);
        self.counts[4] += 1;
        let inverse = left.inverse.wrapping_mul(self.right.inverse);
        let lo = words[0].wrapping_mul(inverse);
        let target = (nbits(&self.odd.0) as u64 - 64) * 256;
        if left.score + self.right.score >= target {
            unsafe {
                __gmpz_set_ui(out, lo);
            }
            self.counts[0] += 1;
            return true;
        }
        let high_low = left
            .interval
            .combine(self.right.interval)
            .and_then(|enclosure| enclosure.recover(words, lo));
        if let Some(q) = high_low {
            self.work.rem.from_wide(q);
            self.counts[1] += 1;
        } else {
            self.work
                .divide_factors(&self.plan.sections[0], &self.plan.primes, &self.odd.0, exps);
            self.counts[2] += 1;
        }
        unsafe {
            __gmpz_set(out, self.work.rem.p());
        }
        true
    }
}

impl Drop for Parallel {
    fn drop(&mut self) {
        self.worker.take();
    }
}

type BaseNew = unsafe extern "C" fn(u32) -> *mut c_void;
type BaseExtract = unsafe extern "C" fn(*mut c_void, *const Mpz, *mut u32, *mut Mpz, u32) -> c_int;
type BaseFree = unsafe extern "C" fn(*mut c_void);

struct BaseApi {
    new: BaseNew,
    extract: BaseExtract,
    free: BaseFree,
}
unsafe extern "C" {
    fn dlopen(path: *const std::ffi::c_char, flags: c_int) -> *mut c_void;
    fn dlsym(handle: *mut c_void, name: *const std::ffi::c_char) -> *mut c_void;
}

fn original() -> Option<&'static BaseApi> {
    static API: std::sync::OnceLock<Option<BaseApi>> = std::sync::OnceLock::new();
    API.get_or_init(|| unsafe {
        // RTLD_FIRST forces these three symbols to resolve in the pinned original DSO.
        let handle = dlopen(c"@loader_path/libsa_kernel.dylib".as_ptr(), 2 | 4 | 0x100);
        if handle.is_null() {
            return None;
        }
        let n = dlsym(handle, c"sa_new".as_ptr());
        let e = dlsym(handle, c"sa_extract".as_ptr());
        let f = dlsym(handle, c"sa_free".as_ptr());
        if n.is_null() || e.is_null() || f.is_null() {
            return None;
        }
        Some(BaseApi {
            new: std::mem::transmute::<*mut c_void, BaseNew>(n),
            extract: std::mem::transmute::<*mut c_void, BaseExtract>(e),
            free: std::mem::transmute::<*mut c_void, BaseFree>(f),
        })
    })
    .as_ref()
}

struct Service {
    original: *mut c_void,
    parallel: Option<Parallel>,
}

#[no_mangle]
pub extern "C" fn sa_new(method: u32) -> *mut c_void {
    if method != 4 {
        return std::ptr::null_mut();
    }
    Box::into_raw(Box::new(Service {
        original: std::ptr::null_mut(),
        parallel: None,
    }))
    .cast()
}

#[no_mangle]
pub unsafe extern "C" fn sa_free(context: *mut c_void) {
    if context.is_null() {
        return;
    }
    let s = unsafe { Box::from_raw(context.cast::<Service>()) };
    if !s.original.is_null() {
        if let Some(api) = original() {
            unsafe { (api.free)(s.original) };
        }
    }
    drop(s);
}

#[no_mangle]
pub unsafe extern "C" fn sa_extract(
    context: *mut c_void,
    input: *const Mpz,
    exps: *mut u32,
    residual: *mut Mpz,
    cap: u32,
) -> c_int {
    if context.is_null()
        || input.is_null()
        || exps.is_null()
        || residual.is_null()
        || !matches!(cap, 1 | 2)
        || unsafe { (*input).size } <= 0
    {
        return 0;
    }
    let s = unsafe { &mut *context.cast::<Service>() };
    if cap == 1 {
        let Some(api) = original() else {
            return 0;
        };
        if s.original.is_null() {
            s.original = unsafe { (api.new)(4) };
            if s.original.is_null() {
                return 0;
            }
        }
        return unsafe { (api.extract)(s.original, input, exps, residual, cap) };
    }
    let mut initialized = [0u32; COUNT];
    let ok =
        s.parallel
            .get_or_insert_with(Parallel::new)
            .extract(input, &mut initialized, residual);
    if ok {
        unsafe { std::ptr::copy_nonoverlapping(initialized.as_ptr(), exps, COUNT) };
    }
    i32::from(ok)
}

/// Counts merged low, merged high/low, merged full quotient, word-only inputs and parallel jobs.
#[no_mangle]
pub unsafe extern "C" fn sa_merge_stats(context: *const c_void, out: *mut u64) {
    if context.is_null() || out.is_null() {
        return;
    }
    let s = unsafe { &*context.cast::<Service>() };
    let counts = s.parallel.as_ref().map_or([0; 5], |p| p.counts);
    unsafe { std::ptr::copy_nonoverlapping(counts.as_ptr(), out, counts.len()) };
}
