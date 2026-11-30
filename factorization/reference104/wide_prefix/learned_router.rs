//! Frozen width/worker-specific ECM level order followed by a complete signed sieve.
use std::env;
use std::ffi::{c_char, c_int, c_ulong, c_void, CStr, CString};
use std::fs;
use std::sync::OnceLock;

type Input = *const c_void;
type Output = *mut c_void;
type Sieve = unsafe extern "C" fn(Input, Output, Output, u32) -> c_int;
type Levels = unsafe extern "C" fn(Input, Output, Output, u32, *const u32, u32, *mut u32) -> c_int;

extern "C" {
    fn __gmpz_sizeinbase(n: Input, base: c_int) -> usize;
    fn __gmpz_cmp_ui(n: Input, a: c_ulong) -> c_int;
    fn __gmpz_tstbit(n: Input, bit: c_ulong) -> c_int;
    fn __gmpz_set_ui(n: Output, v: c_ulong);
    fn dlopen(path: *const c_char, flags: c_int) -> *mut c_void;
    fn dlsym(handle: *mut c_void, name: *const c_char) -> *mut c_void;
    fn dlerror() -> *const c_char;
}

const WIDTHS: [usize; 3] = [144, 168, 192];
const COUNTS: [u32; 3] = [5, 7, 9];
type Schedules = [Vec<u32>; 6];

fn cell(bits: usize, workers: u32) -> Option<usize> {
    if !(1..=2).contains(&workers) { return None; }
    let index = WIDTHS.iter().position(|&width| width == bits)?;
    Some(2 * index + workers as usize - 1)
}

fn parse_policy(data: &str) -> Result<Schedules, String> {
    let mut lines = data.lines().filter(|s| !s.trim().is_empty());
    let header: Vec<_> = lines.next().ok_or("missing header")?.split('\t').collect();
    let column = |name: &str| -> Result<usize, String> {
        let mut matches = header.iter().enumerate().filter(|(_, s)| **s == name);
        let first = matches.next().ok_or_else(|| format!("missing column {name}"))?.0;
        if matches.next().is_some() { return Err(format!("duplicate column {name}")); }
        Ok(first)
    };
    let (b, w, order) = (column("bits")?, column("workers")?, column("levels")?);
    let mut schedules = Schedules::default();
    let mut seen = [false; 6];
    for (i, line) in lines.enumerate() {
        let row: Vec<_> = line.split('\t').collect();
        let err = |message| format!("row {}: {message}", i + 2);
        if row.len() != header.len() { return Err(err("field count differs from header")); }
        let bits = row[b].parse().map_err(|_| err("invalid width"))?;
        let cap = row[w].parse().map_err(|_| err("invalid worker cap"))?;
        let slot = cell(bits, cap).ok_or_else(|| err("unsupported width or worker cap"))?;
        if seen[slot] { return Err(err("duplicate width/worker cell")); }
        seen[slot] = true;
        if row[order] == "-" { continue; }
        for item in row[order].split(',') {
            let level: u32 = item.parse().map_err(|_| err("invalid level ID"))?;
            if level >= COUNTS[slot/2] || schedules[slot].contains(&level) {
                return Err(err("out-of-range or duplicate level ID"));
            }
            schedules[slot].push(level);
        }
    }
    if seen.contains(&false) { return Err("missing width/worker cell".into()); }
    Ok(schedules)
}

fn schedules() -> Result<Schedules, String> {
    if env!("LEARNED_MODE") == "natural" {
        return Ok(std::array::from_fn(|i| (0..COUNTS[i/2]).collect()));
    }
    let path = env::var_os("LEARNED_ROUTER_POLICY").unwrap_or_else(|| env!("DEFAULT_POLICY").into());
    let data = fs::read_to_string(&path).map_err(|e| format!("{path:?}: {e}"))?;
    parse_policy(&data).map_err(|e| format!("{path:?}: {e}"))
}

struct Router {
    schedule: Schedules,
    levels: Levels,
    tifa: Sieve,
    mainline: Sieve,
}

fn symbol(variable: &str, default: &str, name: &CStr) -> Option<*mut c_void> {
    let path = env::var_os(variable).unwrap_or_else(|| default.into());
    let path = CString::new(path.as_os_str().as_encoded_bytes()).ok()?;
    let flags = if cfg!(target_vendor = "apple") { 2 | 4 } else { 2 };
    // A service owns the DSO handles for its entire lifetime.
    let handle = unsafe { dlopen(path.as_ptr(), flags) };
    let address = if handle.is_null() { std::ptr::null_mut() } else { unsafe { dlsym(handle, name.as_ptr()) } };
    if address.is_null() {
        let error = unsafe { dlerror() };
        if !error.is_null() { eprintln!("{} {:?}: {}", path.to_string_lossy(), name, unsafe { CStr::from_ptr(error) }.to_string_lossy()); }
        return None;
    }
    Some(address)
}

fn load() -> Option<Router> {
    let schedule = schedules().map_err(|e| eprintln!("ECM level policy: {e}")).ok()?;
    let levels = symbol("LEARNED_ROUTER_LEVELS", env!("DEFAULT_LEVELS"), c"level_schedule")?;
    let tifa = symbol("WIDE_HYBRID_TIFA", env!("DEFAULT_TIFA"), c"parallel_factor")?;
    let mainline = symbol("WIDE_HYBRID_MAIN", env!("DEFAULT_MAIN"), c"parallel_factor")?;
    Some(Router {
        schedule,
        levels: unsafe { std::mem::transmute::<*mut c_void, Levels>(levels) },
        tifa: unsafe { std::mem::transmute::<*mut c_void, Sieve>(tifa) },
        mainline: unsafe { std::mem::transmute::<*mut c_void, Sieve>(mainline) },
    })
}

static ROUTER: OnceLock<Option<Router>> = OnceLock::new();
extern "C" fn initialize() { ROUTER.get_or_init(load); }
#[used]
#[cfg_attr(target_vendor = "apple", link_section = "__DATA,__mod_init_func")]
#[cfg_attr(not(target_vendor = "apple"), link_section = ".init_array")]
static INITIALIZE: extern "C" fn() = initialize;

#[no_mangle]
pub extern "C" fn learned_router_ready() -> c_int { ROUTER.get_or_init(load).is_some() as c_int }

#[no_mangle]
pub unsafe extern "C" fn parallel_factor(n: Input, p: Output, q: Output, cap: u32) -> c_int {
    if n.is_null() || p.is_null() || q.is_null() || p == q || p.cast_const() == n || q.cast_const() == n {
        return -1;
    }
    let Some(router) = ROUTER.get_or_init(load).as_ref() else { return -1 };
    let bits = __gmpz_sizeinbase(n, 2);
    let Some(slot) = cell(bits, cap) else { return -1 };
    if __gmpz_cmp_ui(n, 1) <= 0 || __gmpz_tstbit(n, 0) == 0 { return -1; }
    let selected = &router.schedule[slot];
    if !selected.is_empty() {
        let mut stage = 0;
        match (router.levels)(n, p, q, cap, selected.as_ptr(), selected.len() as u32, &mut stage) {
            1 => return 1,
            0 => { __gmpz_set_ui(p, 0); __gmpz_set_ui(q, 0); }
            _ => return -1,
        }
    }
    let fallback = if bits <= 168 { router.tifa } else { router.mainline };
    fallback(n, p, q, cap)
}
