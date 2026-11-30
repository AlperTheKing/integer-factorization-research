//! First successful proper divisor for the configured order of bounded probes.
static IMAGE: OnceLock<Option<Probe>> = OnceLock::new();
static BRENT: OnceLock<Option<Probe>> = OnceLock::new();
static BROAD_CHEAP: OnceLock<Option<Probe>> = OnceLock::new();
static BROAD_FULL: OnceLock<Option<Probe>> = OnceLock::new();

// The build inserts the frozen common resolver before this module.
fn broad_function(mode: u32) -> Option<Probe> {
    let slot = if mode == 0 { &BROAD_CHEAP } else { &BROAD_FULL };
    probe_function(slot, "SEQUENCE_BROAD_LIB", env!("SEQUENCE_DEFAULT_BROAD"), mode)
}

#[no_mangle]
pub extern "C" fn pp_hidden_init_mode(mode: u32) -> c_int {
    if mode > 2 { return -1; }
    let ready = (mode != 2 || image_function().is_some())
        && broad_function(u32::from(mode != 0)).is_some()
        && brent_function().is_some();
    if ready { 1 } else { -1 }
}

#[inline(always)]
unsafe fn run_broad<const TRACE: bool>(
    out: *mut Mpz, n: *const Mpz, mode: u32, trace: *mut c_int,
) -> c_int {
    if TRACE {
        *trace = -2;
        *trace.add(1) = -2;
        *trace.add(2) = -2;
    }
    if out.is_null() || n.is_null() || (*n).size <= 0 || mode > 2 { return -1; }
    if mode == 2 {
        let Some(image) = image_function() else { return -1 };
        let code = image(out,n,2);
        if TRACE { *trace = code; }
        if code != 0 { return code; }
    }
    let broad_mode = u32::from(mode != 0);
    let Some(broad) = broad_function(broad_mode) else { return -1 };
    let code = broad(out,n,broad_mode);
    if TRACE { *trace.add(1) = code; }
    if code != 0 { return code; }
    let Some(brent) = brent_function() else { return -1 };
    let code = brent(out,n,0);
    if TRACE { *trace.add(2) = code; }
    code
}

#[no_mangle]
pub unsafe extern "C" fn pp_hidden(out: *mut Mpz, n: *const Mpz, mode: u32) -> c_int {
    run_broad::<false>(out,n,mode,std::ptr::null_mut())
}

#[no_mangle]
pub unsafe extern "C" fn pp_broad_replay(out: *mut Mpz, n: *const Mpz, mode: u32, trace: *mut c_int) -> c_int {
    if trace.is_null() { return -1; }
    run_broad::<true>(out,n,mode,trace)
}
