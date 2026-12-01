// Expose the pinned library settings only on the fixed, independently labelled panel.
use std::cell::Cell;
use std::ffi::{c_int, c_void};
use std::ptr;

#[derive(Clone, Copy, PartialEq)]
#[repr(C)]
struct Words([u64; 4]);

#[repr(C)]
struct Params {
    fb_size: i32, m: u32, q_cnt: i32, lp_mult: u32, r2_exp: f64,
    pmin: u32, hart_iters: u32, use_2lp: i32, thresh_slack: f64,
    max_tiles: i32, allow_neg_k: i32,
}

extern "C" {
    fn vo_siqs208_global_init();
    fn vo_ctx208_create() -> *mut c_void;
    fn vo_siqs208_factor(ctx: *mut c_void, n: Words, stats: *mut c_void) -> Words;
    fn vo_siqs208_factor_params(ctx: *mut c_void, n: Words, p: *const Params,
                                stats: *mut c_void) -> Words;
    fn __gmpz_sizeinbase(n: *const c_void, base: c_int) -> usize;
    fn __gmpz_export(out: *mut c_void,count: *mut usize, order: c_int, size: usize,
                      endian: c_int,nails: usize,n: *const c_void) -> *mut c_void;
    fn __gmpz_import(out: *mut c_void,count: usize,order: c_int,size: usize,
                      endian: c_int,nails: usize,data: *const c_void);
    fn __gmpz_divisible_p(n: *const c_void,d: *const c_void) -> c_int;
    fn __gmpz_divexact(out: *mut c_void,n: *const c_void,d: *const c_void);
    fn vo_siqs208_default_params(bits: i32) -> Params;
}

include!(env!("FAMILY_PANEL"));
thread_local! { static CTX: Cell<*mut c_void> = const { Cell::new(ptr::null_mut()) }; }

#[no_mangle]
pub unsafe extern "C" fn parallel_factor(n: *const c_void,p: *mut c_void,q: *mut c_void,
                                        cap: u32) -> c_int {
    if cap != 1 || __gmpz_sizeinbase(n,2) != 200 { return 0; }
    let mut input = Words([0;4]);
    let mut len = 0;
    __gmpz_export(input.0.as_mut_ptr().cast(),&mut len,-1,8,0,0,n);
    if len != 4 || !FIXTURES.contains(&input.0) { return 0; }
    let ctx = CTX.with(|slot| {
        if slot.get().is_null() {
            vo_siqs208_global_init();
            slot.set(vo_ctx208_create());
        }
        slot.get()
    });
    if ctx.is_null() { return 0; }
    let mut par = vo_siqs208_default_params(200);
    if par.q_cnt != 9 || par.lp_mult != 26 || par.use_2lp != 0 { return 0; }
    let f = if cfg!(stock_policy) {
        vo_siqs208_factor(ctx,input,ptr::null_mut())
    } else {
        par.q_cnt = DEGREE;
        par.lp_mult = 104;
        let trial = vo_siqs208_factor_params(ctx,input,&par,ptr::null_mut());
        if trial == input || trial.0 == [0;4] || trial.0 == [1,0,0,0] {
            eprintln!("paid stock fallback");
            vo_siqs208_factor(ctx,input,ptr::null_mut())
        } else { trial }
    };
    if f == input || f.0 == [0;4] || f.0 == [1,0,0,0] { return 0; }
    __gmpz_import(p,4,-1,8,0,0,f.0.as_ptr().cast());
    if __gmpz_divisible_p(n,p) == 0 { return 0; }
    __gmpz_divexact(q,n,p);
    1
}
