//! Resident, scalar policy for generated 132–192 bit odd products.
use std::env;
use std::ffi::{c_char, c_int, c_void, CStr, CString};
use std::sync::OnceLock;

type Integer = *const c_void;
type Output = *mut c_void;
type Solver = unsafe extern "C" fn(Integer, Output, Output, u32) -> c_int;
type Prelude = unsafe extern "C" fn(Integer, Output, Output, u32, u32, *mut u32) -> c_int;

extern "C" {
    fn __gmpz_sizeinbase(n: Integer, base: c_int) -> usize;
    fn __gmpz_cmp_ui(n: Integer, v: std::ffi::c_ulong) -> c_int;
    fn __gmpz_tstbit(n: Integer, i: std::ffi::c_ulong) -> c_int;
    fn __gmpz_set_ui(n: Output, v: std::ffi::c_ulong);
    fn dlopen(path: *const c_char, flags: c_int) -> *mut c_void;
    fn dlsym(handle: *mut c_void, name: *const c_char) -> *mut c_void;
    fn dlerror() -> *const c_char;
}

struct Router {
    prefix: Option<(Prelude, u32)>,
    tifa: Solver,
    mainline: Solver,
}

static ROUTER: OnceLock<Option<Router>> = OnceLock::new();

fn symbol(variable: &str, default: &str, name: &CStr) -> Option<*mut c_void> {
    let path = env::var_os(variable).unwrap_or_else(|| default.into());
    let path = CString::new(path.as_os_str().as_encoded_bytes()).ok()?;
    // POSIX RTLD_NOW and each target's RTLD_LOCAL. Handles stay resident.
    let flags = if cfg!(target_vendor = "apple") { 2 | 4 } else { 2 };
    let handle = unsafe { dlopen(path.as_ptr(), flags) };
    let entry = if handle.is_null() { std::ptr::null_mut() } else { unsafe { dlsym(handle, name.as_ptr()) } };
    if entry.is_null() {
        let error = unsafe { dlerror() };
        if !error.is_null() {
            eprintln!("{} / {:?}: {}", path.to_string_lossy(), name, unsafe { CStr::from_ptr(error) }.to_string_lossy());
        }
        None
    } else {
        Some(entry)
    }
}

fn load() -> Option<Router> {
    let tifa = symbol("WIDE_HYBRID_TIFA", env!("DEFAULT_TIFA"), c"parallel_factor")?;
    let mainline = symbol("WIDE_HYBRID_MAIN", env!("DEFAULT_MAIN"), c"parallel_factor")?;
    let prefix = match env!("ROUTER_MODE") {
        "none" => None,
        mode => {
            let (variable, default, budget) = match mode {
                "pm1" => ("WIDE_HYBRID_PREFIX", env!("DEFAULT_PREFIX"), 0),
                "one" => ("WIDE_HYBRID_PREFIX", env!("DEFAULT_PREFIX"), 1),
                "full" => ("WIDE_HYBRID_PREFIX", env!("DEFAULT_PREFIX"), u32::MAX),
                "cado_fixed" => ("WIDE_HYBRID_CADO", env!("DEFAULT_CADO"), 0),
                "cado" => ("WIDE_HYBRID_CADO", env!("DEFAULT_CADO"), u32::MAX),
                _ => return None,
            };
            let address = symbol(variable, default, c"prelude_factor")?;
            Some((unsafe { std::mem::transmute::<*mut c_void, Prelude>(address) }, budget))
        }
    };
    Some(Router {
        prefix,
        tifa: unsafe { std::mem::transmute::<*mut c_void, Solver>(tifa) },
        mainline: unsafe { std::mem::transmute::<*mut c_void, Solver>(mainline) },
    })
}

extern "C" fn initialize() { ROUTER.get_or_init(load); }

// The outer service loads all selected dependencies before timing individual inputs.
#[used]
#[cfg_attr(target_vendor = "apple", link_section = "__DATA,__mod_init_func")]
#[cfg_attr(not(target_vendor = "apple"), link_section = ".init_array")]
static INITIALIZE: extern "C" fn() = initialize;

#[no_mangle]
pub unsafe extern "C" fn parallel_factor(n: Integer, p: Output, q: Output, cap: u32) -> c_int {
    if n.is_null() || p.is_null() || q.is_null() || p == q || p.cast_const() == n || q.cast_const() == n
        || !(1..=2).contains(&cap) {
        return -1;
    }
    let Some(router) = ROUTER.get_or_init(load).as_ref() else { return -1 };
    let bits = __gmpz_sizeinbase(n, 2);
    if !(132..=192).contains(&bits) || __gmpz_cmp_ui(n, 1) <= 0 || __gmpz_tstbit(n, 0) == 0 {
        return -1;
    }
    if let Some((prefix, budget)) = router.prefix {
        let mut stage = 0;
        match prefix(n, p, q, cap, budget, &mut stage) {
            1 => return 1,
            0 => {
                __gmpz_set_ui(p, 0);
                __gmpz_set_ui(q, 0);
            }
            _ => return -1,
        }
    }
    let solve = if bits <= 168 { router.tifa } else { router.mainline };
    solve(n, p, q, cap)
}
