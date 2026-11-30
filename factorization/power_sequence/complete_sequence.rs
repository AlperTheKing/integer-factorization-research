// Compiled with the pinned process-lifetime dynamic-library resolver from sequence.rs.
static FULL: OnceLock<Option<Probe>> = OnceLock::new();
static TAIL: OnceLock<Option<Probe>> = OnceLock::new();
static BRENT: OnceLock<Option<Probe>> = OnceLock::new();

fn full() -> Option<Probe> {
    probe_function(&FULL, "SEQUENCE_BROAD_LIB", env!("COMPLETE_FULL"), 1)
}

fn tail() -> Option<Probe> {
    probe_function(&TAIL, "SEQUENCE_TAIL_LIB", env!("COMPLETE_TAIL"), 0)
}

fn brent() -> Option<Probe> {
    probe_function(&BRENT, "SEQUENCE_BRENT_LIB", env!("COMPLETE_BRENT"), 0)
}

#[no_mangle]
pub extern "C" fn pp_hidden_init_mode(mode: u32) -> c_int {
    if mode > 1 || full().is_none() || tail().is_none() || mode == 1 && brent().is_none() { -1 } else { 1 }
}

#[inline(always)]
unsafe fn probe<const TRACE: bool>(out: *mut Mpz, n: *const Mpz, mode: u32, stages: *mut c_int) -> c_int {
    if TRACE { std::ptr::write(stages.cast::<[c_int; 3]>(), [-2; 3]); }
    if out.is_null() || n.is_null() || (*n).size <= 0 || mode > 1 { return -1; }
    let Some(first) = full() else { return -1 };
    let code = first(out, n, 1);
    if TRACE { *stages = code; }
    if code != 0 { return code; }
    let Some(second) = tail() else { return -1 };
    let code = second(out, n, 0);
    if TRACE { *stages.add(1) = code; }
    if code != 0 || mode == 0 { return code; }
    let Some(last) = brent() else { return -1 };
    let code = last(out, n, 0);
    if TRACE { *stages.add(2) = code; }
    code
}

#[no_mangle]
pub unsafe extern "C" fn pp_hidden(out: *mut Mpz, n: *const Mpz, mode: u32) -> c_int {
    probe::<false>(out, n, mode, std::ptr::null_mut())
}

#[no_mangle]
pub unsafe extern "C" fn pp_complete_replay(
    out: *mut Mpz, n: *const Mpz, mode: u32, stages: *mut c_int,
) -> c_int {
    if stages.is_null() { return -1; }
    probe::<true>(out, n, mode, stages)
}
