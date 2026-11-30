// Compiled below the frozen shared-library loader and GMP ABI in sequence.rs.
type Refine = unsafe extern "C" fn(*mut Mpz, *const Mpz, *const Mpz) -> c_int;

#[link(name = "gmp")]
unsafe extern "C" {
    fn __gmpz_init(x: *mut Mpz);
    fn __gmpz_clear(x: *mut Mpz);
    fn __gmpz_set(x: *mut Mpz, y: *const Mpz);
    fn __gmpz_set_ui(x: *mut Mpz, value: std::ffi::c_ulong);
    fn __gmpz_swap(x: *mut Mpz, y: *mut Mpz);
    fn __gmpz_cmp(x: *const Mpz, y: *const Mpz) -> c_int;
    fn __gmpz_cmp_ui(x: *const Mpz, value: std::ffi::c_ulong) -> c_int;
    fn __gmpz_divisible_p(x: *const Mpz, divisor: *const Mpz) -> c_int;
}

struct Integer(Mpz);

impl Integer {
    fn new() -> Self {
        let mut value = std::mem::MaybeUninit::<Mpz>::uninit();
        unsafe {
            __gmpz_init(value.as_mut_ptr());
            Self(value.assume_init())
        }
    }
}

impl Drop for Integer {
    fn drop(&mut self) {
        unsafe { __gmpz_clear(&mut self.0); }
    }
}

static IMAGE: OnceLock<Option<Probe>> = OnceLock::new();
static BRENT: OnceLock<Option<Probe>> = OnceLock::new();
static REFINER: OnceLock<Option<Refine>> = OnceLock::new();

fn probe_function(
    slot: &'static OnceLock<Option<Probe>>, variable: &str, fallback: &str, mode: u32,
) -> Option<Probe> {
    *slot.get_or_init(|| {
        let path = env::var_os(variable).unwrap_or_else(|| fallback.into());
        let library = Library::open(&path)?;
        let (init, probe) = library.entries()?;
        if unsafe { init(mode) } != 1 { return None; }
        std::mem::forget(library);
        Some(probe)
    })
}

fn image_function() -> Option<Probe> {
    probe_function(&IMAGE, "SEQUENCE_IMAGE_LIB", env!("SEQUENCE_DEFAULT_IMAGE"), 2)
}

fn brent_function() -> Option<Probe> {
    probe_function(&BRENT, "SEQUENCE_BRENT_LIB", env!("SEQUENCE_DEFAULT_BRENT"), 0)
}

fn refine_function() -> Option<Refine> {
    *REFINER.get_or_init(|| {
        let path = env::var_os("SEQUENCE_REFINE_LIB")
            .unwrap_or_else(|| env!("SEQUENCE_DEFAULT_REFINE").into());
        let library = Library::open(&path)?;
        let init = unsafe { dlsym(library.0, c"pp_refine_init".as_ptr()) };
        let probe = unsafe { dlsym(library.0, c"pp_refine".as_ptr()) };
        if init.is_null() || probe.is_null() { return None; }
        let init: unsafe extern "C" fn() -> c_int = unsafe { std::mem::transmute(init) };
        if unsafe { init() } != 1 { return None; }
        let refine = unsafe { std::mem::transmute::<*mut c_void, Refine>(probe) };
        std::mem::forget(library);
        Some(refine)
    })
}

#[no_mangle]
pub extern "C" fn pp_hidden_init_mode(mode: u32) -> c_int {
    let image_ready = match mode {
        0 => image_function().is_some(),
        1 => true,
        _ => return -1,
    };
    if image_ready && brent_function().is_some() && refine_function().is_some() { 1 } else { -1 }
}

unsafe fn distinct_output<const TRACE: bool>(
    out: *mut Mpz, n: *const Mpz, mode: u32, status: *mut c_int, original: *mut Mpz,
) -> c_int {
    if mode == 0 {
        let Some(image) = image_function() else { return -1 };
        let code = image(out, n, 2);
        if TRACE { *status = code; }
        if code != 0 { return code; }
    }
    let Some(brent) = brent_function() else { return -1 };
    let code = brent(out, n, 0);
    if TRACE { *status.add(1) = code; }
    if code != 1 { return code; }
    if TRACE { __gmpz_set(original, out); }

    // The incumbent is already a valid divisor. Keep it untouched on a miss
    // or malformed proposal. The native refiner certifies its quotient power.
    let Some(refine) = refine_function() else { return -1 };
    let mut candidate = Integer::new();
    let mut refined = refine(&mut candidate.0, n, out);
    if refined == 1 {
        if __gmpz_cmp_ui(&candidate.0,1) > 0 && __gmpz_cmp(&candidate.0,n) < 0
            && __gmpz_cmp(&candidate.0,out) != 0 && __gmpz_divisible_p(n,&candidate.0) != 0 {
            __gmpz_swap(out,&mut candidate.0);
        } else {
            refined = -1;
        }
    }
    if TRACE { *status.add(2) = refined; }
    1
}

#[inline(always)]
unsafe fn dispatch<const TRACE: bool>(
    out: *mut Mpz, n: *const Mpz, mode: u32, status: *mut c_int, original: *mut Mpz,
) -> c_int {
    if TRACE {
        *status = -2;
        *status.add(1) = -2;
        *status.add(2) = -2;
        __gmpz_set_ui(original, 0);
    }
    if out.is_null() || n.is_null() || (*n).size <= 0 || mode > 1 { return -1; }
    if std::ptr::eq(out, n) {
        let mut temp = Integer::new();
        let code = distinct_output::<TRACE>(&mut temp.0,n,mode,status,original);
        if code == 1 { __gmpz_swap(out,&mut temp.0); }
        code
    } else {
        distinct_output::<TRACE>(out,n,mode,status,original)
    }
}

#[no_mangle]
pub unsafe extern "C" fn pp_hidden(out: *mut Mpz, n: *const Mpz, mode: u32) -> c_int {
    dispatch::<false>(out,n,mode,std::ptr::null_mut(),std::ptr::null_mut())
}

#[no_mangle]
pub unsafe extern "C" fn pp_refined_replay(
    out: *mut Mpz, n: *const Mpz, mode: u32, status: *mut c_int, original_brent: *mut Mpz,
) -> c_int {
    if status.is_null() || original_brent.is_null() || std::ptr::eq(original_brent,n)
        || original_brent == out { return -1; }
    dispatch::<true>(out,n,mode,status,original_brent)
}
