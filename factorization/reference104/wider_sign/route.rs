//! Fixed input-only policy for the 132–192 bit generated-input benchmark.
use std::env;
use std::ffi::{c_char, c_int, c_void, CStr, CString};
use std::sync::OnceLock;

// GMP values stay opaque. No limb count or native integer truncation.
type Factor = unsafe extern "C" fn(*const c_void, *mut c_void, *mut c_void, u32) -> c_int;
type Score = unsafe extern "C" fn(*const c_void) -> c_int;
extern "C" {
    fn __gmpz_sizeinbase(n: *const c_void, base: c_int) -> usize;
    fn dlopen(path: *const c_char, flags: c_int) -> *mut c_void;
    fn dlsym(handle: *mut c_void, name: *const c_char) -> *mut c_void;
    fn dlerror() -> *const c_char;
}

struct Route {
    tifa: Factor,
    msiqs: Factor,
    score: Score,
}

static ROUTE: OnceLock<Option<Route>> = OnceLock::new();

fn symbol(env_name: &str, default: &str, name: &CStr) -> Option<*mut c_void> {
    let path = env::var_os(env_name).unwrap_or_else(|| default.into());
    let path = CString::new(path.as_os_str().as_encoded_bytes()).ok()?;
    // Darwin RTLD_NOW | RTLD_LOCAL; all handles stay resident for the provider lifetime.
    let handle = unsafe { dlopen(path.as_ptr(), 2 | 4) };
    let entry = if handle.is_null() { std::ptr::null_mut() } else { unsafe { dlsym(handle, name.as_ptr()) } };
    if entry.is_null() {
        let err = unsafe { dlerror() };
        if !err.is_null() {
            eprintln!("wide route {}: {}", path.to_string_lossy(), unsafe { CStr::from_ptr(err) }.to_string_lossy());
        }
        None
    } else {
        Some(entry)
    }
}

fn load() -> Option<Route> {
    let tifa = symbol("WIDE_ROUTE_M3", env!("WIDE_ROUTE_DEFAULT_M3"), c"parallel_factor")?;
    let msiqs = symbol("WIDE_ROUTE_MSIQS", env!("WIDE_ROUTE_DEFAULT_MSIQS"), c"parallel_factor")?;
    let score = symbol("WIDE_ROUTE_SELECTOR", env!("WIDE_ROUTE_DEFAULT_SELECTOR"), c"wide_route_sign")?;
    Some(Route {
        tifa: unsafe { std::mem::transmute::<*mut c_void, Factor>(tifa) },
        msiqs: unsafe { std::mem::transmute::<*mut c_void, Factor>(msiqs) },
        score: unsafe { std::mem::transmute::<*mut c_void, Score>(score) },
    })
}

extern "C" fn initialize() { ROUTE.get_or_init(load); }

// Match the resident reference service: load dependencies when dlopen loads this provider.
#[used]
#[link_section = "__DATA,__mod_init_func"]
static INITIALIZE: extern "C" fn() = initialize;

#[no_mangle]
pub unsafe extern "C" fn parallel_factor(
    n: *const c_void, p: *mut c_void, q: *mut c_void, cap: u32,
) -> c_int {
    let Some(route) = ROUTE.get_or_init(load).as_ref() else { return -1 };
    if n.is_null() || p.is_null() || q.is_null() || !(1..=2).contains(&cap) { return -1; }
    let bits = __gmpz_sizeinbase(n, 2);
    if !(132..=192).contains(&bits) { return -1; }
    if cap == 1 && bits == 192 {
        let k = (route.score)(n);
        if k == 0 { return -1; }
        if k > 0 { return (route.msiqs)(n, p, q, 1); }
    }
    (route.tifa)(n, p, q, cap)
}
